from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_blog_page_visibility"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name="careerpagecontent",
                    name="application_intro_title",
                    field=models.CharField(
                        default="Interested in joining our team?",
                        max_length=120,
                    ),
                ),
                migrations.AddField(
                    model_name="careerpagecontent",
                    name="application_intro_description",
                    field=models.TextField(
                        default="Send us your profile and we'll keep you in mind for future opportunities.",
                    ),
                ),
            ],
        ),
    ]
