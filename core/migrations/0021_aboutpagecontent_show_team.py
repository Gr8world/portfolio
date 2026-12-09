from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0020_dashboard_email_verification"),
    ]

    operations = [
        migrations.AddField(
            model_name="aboutpagecontent",
            name="show_team",
            field=models.BooleanField(
                default=True,
                help_text="Show or hide the Team Members section on the public About page and dashboard founder overview.",
            ),
        ),
    ]
