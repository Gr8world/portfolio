from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_blog_page_visibility"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="features",
            field=models.TextField(blank=True, help_text="One feature per line. Shown on the service detail page."),
        ),
        migrations.AddField(
            model_name="service",
            name="benefits",
            field=models.TextField(blank=True, help_text="One customer benefit per line."),
        ),
        migrations.AddField(
            model_name="service",
            name="process_steps",
            field=models.TextField(blank=True, help_text="One delivery step per line."),
        ),
        migrations.AddField(
            model_name="service",
            name="technologies",
            field=models.TextField(blank=True, help_text="Technologies separated by commas."),
        ),
        migrations.AddField(
            model_name="service",
            name="faqs",
            field=models.TextField(blank=True, help_text="One FAQ per line, formatted as Question | Answer."),
        ),
    ]
