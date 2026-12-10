from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0022_teammember_show_on_dashboard"),
    ]

    operations = [
        migrations.AddField(
            model_name="dashboarduserprofile",
            name="role",
            field=models.CharField(
                choices=[
                    ("content_manager", "Content Manager"),
                    ("hr_manager", "HR Manager"),
                    ("enquiry_manager", "Enquiry Manager"),
                    ("viewer", "Viewer (read only)"),
                ],
                default="viewer",
                max_length=24,
            ),
        ),
    ]
