from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0006_homepage_section_visibility"),
    ]

    operations = [
        migrations.AddField(
            model_name="homepagecontent",
            name="hero_background_image",
            field=models.ImageField(
                blank=True,
                help_text="Upload the homepage hero background. Stored in Cloudinary when CLOUDINARY_URL is configured.",
                null=True,
                upload_to="homepage/hero/",
                verbose_name="Hero background image",
            ),
        ),
    ]
