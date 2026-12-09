from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0021_aboutpagecontent_show_team"),
    ]

    operations = [
        migrations.AddField(
            model_name="teammember",
            name="show_on_dashboard",
            field=models.BooleanField(
                default=False,
                help_text="Enable this only for people you want to feature in the dashboard leadership section. The role/title is displayed exactly as entered above.",
                verbose_name="Show in dashboard leadership",
            ),
        ),
    ]
