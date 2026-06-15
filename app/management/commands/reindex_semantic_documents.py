from django.core.management.base import BaseCommand, CommandError

from app.apis.semantic_search.constants import SUPPORTED_SOURCE_TYPES
from app.apis.semantic_search.services import reindex_all_supported_sources, reindex_source


class Command(BaseCommand):
    help = "Reindex semantic search documents with Gemini embeddings."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source-type",
            choices=[*SUPPORTED_SOURCE_TYPES, "all"],
            default="all",
        )
        parser.add_argument("--source-id", type=int)
        parser.add_argument("--limit", type=int)

    def handle(self, *args, **options):
        source_type = options["source_type"]
        source_id = options.get("source_id")
        limit = options.get("limit")

        if source_type == "all" and source_id:
            raise CommandError("--source-id cannot be used with --source-type all.")

        if source_id:
            result = reindex_source(source_type, source_id)
            self.stdout.write(
                self.style.SUCCESS(
                    f"{result['status']}: {source_type} {source_id}"
                )
            )
            return

        counts = reindex_all_supported_sources(
            limit=limit,
            source_type=source_type,
        )

        self.stdout.write(f"Indexed: {counts['indexed']}")
        self.stdout.write(f"Skipped: {counts['skipped']}")
        self.stdout.write(f"Failed: {counts['failed']}")

        for error in counts["errors"]:
            self.stdout.write(
                self.style.WARNING(
                    f"{error['source_type']} {error['source_id']}: {error['error']}"
                )
            )

        if counts["failed"]:
            raise CommandError("Semantic reindex completed with failures.")

        self.stdout.write(self.style.SUCCESS("Semantic reindex completed."))
