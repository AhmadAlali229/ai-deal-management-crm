from django.conf import settings
from google import genai
from google.genai import types


class EmbeddingConfigurationError(RuntimeError):
    pass


def get_embedding_settings():
    provider = getattr(settings, "EMBEDDING_PROVIDER", "gemini")
    model_name = getattr(settings, "EMBEDDING_MODEL", "gemini-embedding-001")
    dimensions = getattr(settings, "EMBEDDING_DIMENSIONS", 768)

    if provider != "gemini":
        raise EmbeddingConfigurationError("Only Gemini embeddings are configured for this project.")

    if not settings.GEMINI_API_KEY:
        raise EmbeddingConfigurationError("GEMINI_API_KEY is not configured.")

    return model_name, dimensions


def extract_embedding_usage(response):
    usage = getattr(response, "usage_metadata", None) or getattr(response, "usage", None)

    if not usage:
        return {}

    return {
        "input_tokens": getattr(usage, "prompt_token_count", None)
        or getattr(usage, "prompt_tokens", 0)
        or 0,
        "total_tokens": getattr(usage, "total_token_count", None)
        or getattr(usage, "total_tokens", 0)
        or 0,
    }


def generate_embedding(text, task_type="RETRIEVAL_DOCUMENT"):
    model_name, dimensions = get_embedding_settings()
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    config_kwargs = {"output_dimensionality": dimensions}

    if model_name == "gemini-embedding-001":
        config_kwargs["task_type"] = task_type

    response = client.models.embed_content(
        model=model_name,
        contents=text,
        config=types.EmbedContentConfig(**config_kwargs),
    )

    embeddings = getattr(response, "embeddings", None) or []

    if not embeddings:
        raise RuntimeError("Gemini embedding response did not include embeddings.")

    embedding = list(embeddings[0].values)

    if len(embedding) != dimensions:
        raise RuntimeError(
            f"Gemini returned {len(embedding)} dimensions, expected {dimensions}."
        )

    return embedding, extract_embedding_usage(response)
