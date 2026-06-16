import argparse
import json
import math
import os
import queue
import statistics
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib import error, request


def parse_json_option(value, option_name):
    if not value:
        return None
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"{option_name} must be valid JSON: {exc}") from exc


def percentile(values, percentile_value):
    if not values:
        return None
    sorted_values = sorted(values)
    rank = (len(sorted_values) - 1) * (percentile_value / 100)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return sorted_values[int(rank)]
    weight = rank - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def make_request(url, method, headers, json_body, timeout):
    data = None
    request_headers = dict(headers)
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")

    req = request.Request(url=url, method=method.upper(), headers=request_headers, data=data)
    start = time.perf_counter()
    try:
        with request.urlopen(req, timeout=timeout) as response:
            response.read()
            latency = time.perf_counter() - start
            return {
                "ok": 200 <= response.status < 400,
                "status_code": response.status,
                "latency_seconds": latency,
                "error": None,
            }
    except error.HTTPError as exc:
        exc.read()
        latency = time.perf_counter() - start
        return {
            "ok": False,
            "status_code": exc.code,
            "latency_seconds": latency,
            "error": f"HTTPError: {exc.code}",
        }
    except Exception as exc:
        latency = time.perf_counter() - start
        return {
            "ok": False,
            "status_code": None,
            "latency_seconds": latency,
            "error": exc.__class__.__name__,
        }


def sample_docker_stats(container_name, stop_event, samples, warning_queue, interval):
    command = [
        "docker",
        "stats",
        container_name,
        "--no-stream",
        "--format",
        "{{json .}}",
    ]
    while not stop_event.is_set():
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=max(10, interval + 5),
                check=False,
            )
            if completed.returncode != 0:
                stderr = completed.stderr.strip() or "docker stats failed"
                warning_queue.put(f"{container_name}: {stderr}")
                return
            output = completed.stdout.strip()
            if output:
                sample = json.loads(output)
                sample["container_name"] = container_name
                sample["sampled_at"] = datetime.now(timezone.utc).isoformat()
                samples.append(sample)
        except Exception as exc:
            warning_queue.put(f"{container_name}: docker stats unavailable: {exc.__class__.__name__}")
            return
        stop_event.wait(interval)


def normalize_container_names(container_args, containers_arg):
    names = []
    for container_name in container_args or []:
        if container_name and container_name not in names:
            names.append(container_name)
    if containers_arg:
        for container_name in containers_arg.split(","):
            cleaned = container_name.strip()
            if cleaned and cleaned not in names:
                names.append(cleaned)
    return names


def split_memory_usage(memory_usage):
    if not memory_usage or " / " not in memory_usage:
        return memory_usage, None
    used, limit = memory_usage.split(" / ", 1)
    return used, limit


def summarize_docker_samples(samples_by_container):
    summaries = {}
    for container_name, samples in samples_by_container.items():
        if not samples:
            summaries[container_name] = {
                "sample_count": 0,
                "last_cpu_percent": None,
                "last_memory_usage": None,
                "last_memory_limit": None,
            }
            continue

        last_sample = samples[-1]
        memory_usage, memory_limit = split_memory_usage(last_sample.get("MemUsage"))
        summaries[container_name] = {
            "sample_count": len(samples),
            "last_cpu_percent": last_sample.get("CPUPerc"),
            "last_memory_usage": memory_usage,
            "last_memory_limit": memory_limit,
        }
    return summaries


def summarize(results, started_at, finished_at, args, container_names, docker_samples, docker_warnings):
    latencies = [item["latency_seconds"] for item in results]
    successes = [item for item in results if item["ok"]]
    failures = [item for item in results if not item["ok"]]
    elapsed = max(0.000001, finished_at - started_at)

    status_counts = {}
    error_counts = {}
    for item in results:
        status_key = str(item["status_code"]) if item["status_code"] is not None else "no_status"
        status_counts[status_key] = status_counts.get(status_key, 0) + 1
        if item["error"]:
            error_counts[item["error"]] = error_counts.get(item["error"], 0) + 1

    return {
        "metadata": {
            "report_id": str(uuid.uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "url": args.url,
            "method": args.method.upper(),
            "requested_total": args.requests,
            "concurrency": args.concurrency,
            "timeout_seconds": args.timeout,
            "containers": container_names,
        },
        "summary": {
            "total_requests": len(results),
            "successful_requests": len(successes),
            "failed_requests": len(failures),
            "status_code_counts": status_counts,
            "error_counts": error_counts,
            "requests_per_second": len(results) / elapsed,
            "duration_seconds": elapsed,
            "latency_seconds": {
                "min": min(latencies) if latencies else None,
                "average": statistics.fmean(latencies) if latencies else None,
                "p50": percentile(latencies, 50),
                "p95": percentile(latencies, 95),
                "p99": percentile(latencies, 99),
                "max": max(latencies) if latencies else None,
            },
        },
        "docker_stats": {
            "summary": summarize_docker_samples(docker_samples),
            "samples": docker_samples,
            "warnings": docker_warnings,
        },
    }


def print_summary(report):
    summary = report["summary"]
    latency = summary["latency_seconds"]

    print("")
    print("Load test summary")
    print("=================")
    print(f"URL: {report['metadata']['url']}")
    print(f"Method: {report['metadata']['method']}")
    print(f"Total requests: {summary['total_requests']}")
    print(f"Successful: {summary['successful_requests']}")
    print(f"Failed: {summary['failed_requests']}")
    print(f"Requests/sec: {summary['requests_per_second']:.2f}")
    print(f"Duration sec: {summary['duration_seconds']:.2f}")
    print(f"Status counts: {summary['status_code_counts']}")
    print(f"Error counts: {summary['error_counts']}")
    print("Latency seconds:")
    print(f"  min: {latency['min']:.4f}" if latency["min"] is not None else "  min: n/a")
    print(f"  avg: {latency['average']:.4f}" if latency["average"] is not None else "  avg: n/a")
    print(f"  p50: {latency['p50']:.4f}" if latency["p50"] is not None else "  p50: n/a")
    print(f"  p95: {latency['p95']:.4f}" if latency["p95"] is not None else "  p95: n/a")
    print(f"  p99: {latency['p99']:.4f}" if latency["p99"] is not None else "  p99: n/a")
    print(f"  max: {latency['max']:.4f}" if latency["max"] is not None else "  max: n/a")

    docker_stats = report["docker_stats"]
    if docker_stats["summary"]:
        print("Docker stats:")
        for container_name, container_summary in docker_stats["summary"].items():
            print(
                "  "
                f"{container_name}: samples={container_summary['sample_count']}, "
                f"cpu={container_summary['last_cpu_percent'] or 'n/a'}, "
                f"memory={container_summary['last_memory_usage'] or 'n/a'} / "
                f"{container_summary['last_memory_limit'] or 'n/a'}"
            )
    for warning in docker_stats["warnings"]:
        print(f"Warning: {warning}")


def main():
    parser = argparse.ArgumentParser(description="Run a local HTTP load test.")
    parser.add_argument("--url", required=True, help="Target URL.")
    parser.add_argument("--requests", type=int, default=100, help="Total request count.")
    parser.add_argument("--concurrency", type=int, default=10, help="Parallel worker count.")
    parser.add_argument("--method", default="GET", help="HTTP method. Default: GET.")
    parser.add_argument("--json-body", type=lambda value: parse_json_option(value, "--json-body"), help="JSON request body.")
    parser.add_argument("--headers", type=lambda value: parse_json_option(value, "--headers"), default={}, help="JSON object of headers.")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout seconds.")
    parser.add_argument(
        "--container",
        action="append",
        default=[],
        help="Optional Docker container name for docker stats sampling. Can be repeated.",
    )
    parser.add_argument(
        "--containers",
        help="Optional comma-separated Docker container names for docker stats sampling.",
    )
    parser.add_argument("--stats-interval", type=float, default=1.0, help="Docker stats sample interval seconds.")
    parser.add_argument("--report-dir", default=os.path.join("reports", "performance"), help="Report output directory.")
    args = parser.parse_args()

    if args.requests < 1:
        raise SystemExit("--requests must be at least 1")
    if args.concurrency < 1:
        raise SystemExit("--concurrency must be at least 1")
    if not isinstance(args.headers, dict):
        raise SystemExit("--headers must be a JSON object")

    container_names = normalize_container_names(args.container, args.containers)
    docker_samples = {container_name: [] for container_name in container_names}
    docker_warning_queue = queue.Queue()
    docker_stop = threading.Event()
    docker_threads = []
    for container_name in container_names:
        docker_thread = threading.Thread(
            target=sample_docker_stats,
            args=(
                container_name,
                docker_stop,
                docker_samples[container_name],
                docker_warning_queue,
                args.stats_interval,
            ),
            daemon=True,
        )
        docker_thread.start()
        docker_threads.append(docker_thread)

    started_at = time.perf_counter()
    results = []
    try:
        with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
            futures = [
                executor.submit(make_request, args.url, args.method, args.headers, args.json_body, args.timeout)
                for _ in range(args.requests)
            ]
            for future in as_completed(futures):
                results.append(future.result())
    finally:
        docker_stop.set()
        for docker_thread in docker_threads:
            docker_thread.join(timeout=3)
    finished_at = time.perf_counter()

    docker_warnings = []
    while not docker_warning_queue.empty():
        docker_warnings.append(docker_warning_queue.get())

    report = summarize(results, started_at, finished_at, args, container_names, docker_samples, docker_warnings)
    os.makedirs(args.report_dir, exist_ok=True)
    report_path = os.path.join(
        args.report_dir,
        f"load-test-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json",
    )
    with open(report_path, "w", encoding="utf-8") as report_file:
        json.dump(report, report_file, indent=2)

    print_summary(report)
    print(f"Report saved: {report_path}")


if __name__ == "__main__":
    main()
