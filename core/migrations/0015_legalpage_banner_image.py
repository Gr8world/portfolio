from django.db import migrations, models
import django.core.validators
import core.models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0014_legal_pages"),
    ]

    operations = [
        migrations.AddField(
            model_name="legalpage",
            name="banner_image",
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to="legal-pages/",
                validators=[django.core.validators.FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), core.models.validate_legal_banner_size],
                help_text="Optional wide banner image (JPG, PNG or WebP; maximum 5 MB).",
            ),
        ),
        migrations.AddField(
            model_name="legalpage",
            name="banner_image_alt",
            field=models.CharField(blank=True, max_length=180, help_text="Describe the banner image for accessibility. Leave blank if decorative."),
        ),
    ]
