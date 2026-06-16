# Generated for Meeting Intelligence uploaded recording processing.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0015_semanticdocument_vector_extension"),
    ]

    operations = [
        migrations.AddField(
            model_name="meeting",
            name="recording_file",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="meeting_recordings/",
            ),
        ),
        migrations.AddField(
            model_name="meeting",
            name="recording_original_name",
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name="meeting",
            name="processing_status",
            field=models.CharField(
                choices=[
                    ("uploaded", "Uploaded"),
                    ("processing", "Processing"),
                    ("completed", "Completed"),
                    ("failed", "Failed"),
                ],
                default="uploaded",
                max_length=50,
            ),
        ),
        migrations.AddField(
            model_name="meeting",
            name="processing_error",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="meeting",
            name="processed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="meetingainote",
            name="note_type",
            field=models.CharField(
                choices=[
                    ("live_note", "Live Note"),
                    ("talking_point", "Talking Point"),
                    ("objection", "Objection"),
                    ("next_step", "Next Step"),
                    ("risk", "Risk"),
                    ("key_discussion_points", "Key Discussion Points"),
                    ("risks", "Risks"),
                    ("opportunities", "Opportunities"),
                    ("pain_points", "Pain Points"),
                    ("objections", "Objections"),
                    ("buying_signals", "Buying Signals"),
                    ("next_steps", "Next Steps"),
                    ("deal_update_suggestion", "Deal Update Suggestion"),
                    ("client_health_signal", "Client Health Signal"),
                ],
                default="live_note",
                max_length=50,
            ),
        ),
        migrations.AlterField(
            model_name="semanticdocument",
            name="source_type",
            field=models.CharField(
                choices=[
                    ("client", "Client"),
                    ("deal", "Deal"),
                    ("proposal", "Proposal"),
                    ("lead_company", "Lead Company"),
                    ("meeting", "Meeting"),
                ],
                db_index=True,
                max_length=50,
            ),
        ),
    ]
