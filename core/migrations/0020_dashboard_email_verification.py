from django.db import migrations, models


def preserve_existing_staff_access(apps, schema_editor):
    # Existing dashboard profiles predate email verification. Keep their current
    # access; newly created staff profiles must verify their email first.
    Profile = apps.get_model("core", "DashboardUserProfile")
    Profile.objects.all().update(email_verified=True)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0019_dashboard_user_profile"),
    ]

    operations = [
        migrations.AddField(
            model_name="dashboarduserprofile",
            name="email_verified",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(preserve_existing_staff_access, migrations.RunPython.noop),
    ]
