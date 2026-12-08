from django.db import migrations, models


def create_table_if_missing(apps, schema_editor):
    """Create the table only when it is absent; preserve an existing table."""
    model = apps.get_model("core", "ContactFormValidationSettings")
    table_name = model._meta.db_table
    connection = schema_editor.connection

    with connection.cursor() as cursor:
        existing_tables = set(connection.introspection.table_names(cursor))
        if table_name in existing_tables:
            existing_columns = {
                column.name
                for column in connection.introspection.get_table_description(
                    cursor, table_name
                )
            }
            required_columns = {
                field.column for field in model._meta.local_fields
            }
            missing_columns = required_columns - existing_columns
            if missing_columns:
                raise RuntimeError(
                    f"Existing table {table_name!r} is missing columns: "
                    f"{', '.join(sorted(missing_columns))}. "
                    "No database objects were deleted or overwritten."
                )
            return

    schema_editor.create_model(model)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0017_align_existing_content_fields"),
    ]

    operations = [
        # Add the model to the migration state first, without touching the DB.
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="ContactFormValidationSettings",
                    fields=[
                        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                        ("name_required", models.BooleanField(default=True)),
                        ("name_min_length", models.PositiveSmallIntegerField(default=2)),
                        ("name_max_length", models.PositiveSmallIntegerField(default=200)),
                        ("email_required", models.BooleanField(default=True)),
                        ("phone_required", models.BooleanField(default=False)),
                        ("subject_required", models.BooleanField(default=False)),
                        ("subject_max_length", models.PositiveSmallIntegerField(default=300)),
                        ("message_required", models.BooleanField(default=True)),
                        ("message_min_length", models.PositiveSmallIntegerField(default=10)),
                        ("message_max_length", models.PositiveIntegerField(default=10000)),
                    ],
                    options={
                        "verbose_name": "Contact Form Validation Settings",
                        "verbose_name_plural": "Contact Form Validation Settings",
                    },
                ),
            ],
        ),
        # This operation now receives a state registry that includes the model.
        migrations.RunPython(
            create_table_if_missing,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
