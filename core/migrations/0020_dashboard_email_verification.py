from django.db import migrations, models


def ensure_email_verified_column(apps, schema_editor):
    """
    The column may already exist on databases where an earlier deploy applied
    the schema change without recording this migration. Add it only when absent.
    When the column is missing, the database default preserves legacy access.
    If it already exists, preserve every stored verification value unchanged.
    """
    Profile = apps.get_model("core", "DashboardUserProfile")
    connection = schema_editor.connection
    table_name = Profile._meta.db_table

    with connection.cursor() as cursor:
        columns = {
            column.name
            for column in connection.introspection.get_table_description(
                cursor, table_name
            )
        }

    if "email_verified" not in columns:
        field = models.BooleanField(default=True)
        field.set_attributes_from_name("email_verified")
        field.model = Profile
        schema_editor.add_field(Profile, field)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0019_dashboard_user_profile"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    ensure_email_verified_column,
                    migrations.RunPython.noop,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name="dashboarduserprofile",
                    name="email_verified",
                    field=models.BooleanField(default=False),
                ),
            ],
        ),
    ]
