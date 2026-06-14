# Generated for Gemini semantic search.

from django.db import migrations, models
import pgvector.django.vector
from pgvector.django import VectorExtension


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0013_add_api_usage_log"),
        ("app", "0014_leadperson_email_leadperson_phone"),
    ]

    operations = [
        VectorExtension(),
        migrations.CreateModel(
            name="SemanticDocument",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "source_type",
                    models.CharField(
                        choices=[
                            ("client", "Client"),
                            ("deal", "Deal"),
                            ("proposal", "Proposal"),
                            ("lead_company", "Lead Company"),
                        ],
                        db_index=True,
                        max_length=50,
                    ),
                ),
                ("source_id", models.PositiveIntegerField(db_index=True)),
                ("chunk_index", models.PositiveIntegerField(default=0)),
                ("title", models.CharField(max_length=255)),
                ("content", models.TextField()),
                ("content_hash", models.CharField(db_index=True, max_length=64)),
                ("embedding", pgvector.django.vector.VectorField(dimensions=768)),
                ("embedding_model", models.CharField(db_index=True, max_length=150)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("embedded_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={
                "ordering": ["source_type", "source_id", "chunk_index"],
                "indexes": [
                    models.Index(fields=["source_type"], name="app_semanti_source__9ff1c9_idx"),
                    models.Index(fields=["source_id"], name="app_semanti_source__62c47f_idx"),
                    models.Index(fields=["embedding_model"], name="app_semanti_embeddi_e31053_idx"),
                    models.Index(fields=["content_hash"], name="app_semanti_content_3dbb35_idx"),
                ],
                "unique_together": {
                    (
                        "source_type",
                        "source_id",
                        "chunk_index",
                        "embedding_model",
                    )
                },
            },
        ),
    ]
