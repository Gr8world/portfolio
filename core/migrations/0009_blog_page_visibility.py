from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0008_dynamic_blog_career_page_content"),
    ]

    operations = [
        migrations.AddField(
            model_name="blogpagecontent",
            name="is_visible",
            field=models.BooleanField(
                default=True,
                help_text="When disabled, the Insights page and its navigation link are hidden.",
                verbose_name="Show Insights page",
            ),
        ),
    ]
