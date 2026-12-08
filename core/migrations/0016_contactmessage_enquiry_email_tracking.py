# Generated for contact enquiry lifecycle and notification tracking.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0015_legalpage_banner_image"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField("contactmessage", "status", models.CharField(choices=[("new", "New"), ("read", "Read"), ("in_progress", "In Progress"), ("replied", "Replied"), ("closed", "Closed")], db_index=True, default="new", max_length=20)),
        migrations.AddField("contactmessage", "read_at", models.DateTimeField(blank=True, null=True)),
        migrations.AddField("contactmessage", "read_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="read_contact_messages", to=settings.AUTH_USER_MODEL)),
        migrations.AddField("contactmessage", "email_status", models.CharField(choices=[("pending", "Pending"), ("sending", "Sending"), ("sent", "Sent"), ("failed", "Failed")], db_index=True, default="pending", max_length=12)),
        migrations.AddField("contactmessage", "email_error", models.TextField(blank=True)),
        migrations.AddField("contactmessage", "email_attempts", models.PositiveIntegerField(default=0)),
        migrations.AddField("contactmessage", "last_email_attempt_at", models.DateTimeField(blank=True, null=True)),
        migrations.AddField("contactmessage", "email_sent_at", models.DateTimeField(blank=True, null=True)),
        migrations.AddField("contactmessage", "reply_method", models.CharField(blank=True, choices=[("email", "Email"), ("phone", "Phone"), ("whatsapp", "WhatsApp")], max_length=12)),
        migrations.AddField("contactmessage", "reply_message", models.TextField(blank=True)),
        migrations.AddField("contactmessage", "reply_notes", models.TextField(blank=True)),
        migrations.AddField("contactmessage", "replied_at", models.DateTimeField(blank=True, null=True)),
        migrations.AddField("contactmessage", "replied_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="replied_contact_messages", to=settings.AUTH_USER_MODEL)),
    ]
