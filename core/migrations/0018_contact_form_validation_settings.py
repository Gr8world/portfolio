from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0017_align_existing_content_fields"),
    ]

    operations = [
        migrations.CreateModel(
            name="ContactFormValidationSettings",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name_required", models.BooleanField(default=True)),
                ("name_min_length", models.PositiveSmallIntegerField(default=2)),
                ("name_max_length", models.PositiveSmallIntegerField(default=200)),
                ("email_required", models.BooleanField(default=True)),
                ("phone_required", models.BooleanField(default=False)),
                ("subject_required", models.BooleanField(default=False)),
                ("subject_max_length", models.PositiveSmallIntegerField(default=300)),
                ("message_required", models.BooleanField(default=True)),
                ("message_min_length", models.PositiveSmallIntegerField(default=10)),
                ("message_max_length", models.PositiveIntegerField(default=10000)),
            ],
            options={
                "verbose_name": "Contact Form Validation Settings",
                "verbose_name_plural": "Contact Form Validation Settings",
            },
        ),
    ]
