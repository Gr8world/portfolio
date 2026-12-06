from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("core", "0004_alter_siteconfiguration_map_embed_url_and_more")]

    operations = [
        migrations.AddField(model_name="service", name="image", field=models.ImageField(blank=True, null=True, upload_to="services/")),
        migrations.AddField(model_name="service", name="detail", field=models.TextField(blank=True, help_text="Optional detailed service content.")),
        migrations.AlterField(model_name="service", name="icon", field=models.CharField(blank=True, help_text="Icon class (e.g., 'fas fa-code')", max_length=100)),
        migrations.AddField(model_name="companyhighlight", name="image", field=models.ImageField(blank=True, null=True, upload_to="company-highlights/")),
        migrations.AlterField(model_name="companyhighlight", name="icon", field=models.CharField(blank=True, help_text="Optional icon class (e.g., 'fas fa-rocket')", max_length=100)),
        migrations.AddField(model_name="homepagecontent", name="why_title", field=models.CharField(default="Why Choose ARBEOX?", max_length=120)),
        migrations.AddField(model_name="homepagecontent", name="why_description", field=models.TextField(default="A technology partner focused on practical, reliable digital solutions.")),
        migrations.AddField(model_name="homepagecontent", name="why_image", field=models.ImageField(blank=True, null=True, upload_to="homepage/")),
        migrations.AddField(model_name="homepagecontent", name="why_is_visible", field=models.BooleanField(default=True)),
        migrations.CreateModel(name="BlogPost", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=220)), ("slug", models.SlugField(blank=True, max_length=240, unique=True)),
            ("excerpt", models.TextField(blank=True)), ("content", models.TextField(help_text="Blog article content; plain text and line breaks are supported.")),
            ("featured_image", models.ImageField(blank=True, null=True, upload_to="blogs/")), ("author", models.CharField(default="ARBEOX", max_length=120)),
            ("category", models.CharField(blank=True, max_length=100)), ("tags", models.CharField(blank=True, help_text="Comma-separated tags", max_length=300)),
            ("seo_title", models.CharField(blank=True, max_length=220)), ("seo_description", models.CharField(blank=True, max_length=300)),
            ("status", models.CharField(choices=[("draft", "Draft"), ("published", "Published")], default="draft", max_length=12)),
            ("is_featured", models.BooleanField(default=False)), ("published_at", models.DateTimeField(blank=True, null=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)),
        ], options={"ordering": ["-published_at", "-created_at"]}),
        migrations.CreateModel(name="CareerOpening", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=180)), ("slug", models.SlugField(blank=True, max_length=200, unique=True)),
            ("department", models.CharField(blank=True, max_length=120)), ("location", models.CharField(default="Remote / India", max_length=120)),
            ("employment_type", models.CharField(choices=[("Full-time", "Full-time"), ("Part-time", "Part-time"), ("Internship", "Internship"), ("Contract", "Contract")], default="Full-time", max_length=20)),
            ("experience", models.CharField(blank=True, max_length=100)), ("salary_range", models.CharField(blank=True, max_length=100)),
            ("description", models.TextField()), ("requirements", models.TextField(blank=True, help_text="One requirement per line")),
            ("is_active", models.BooleanField(default=True)), ("is_featured", models.BooleanField(default=False)),
            ("closing_date", models.DateField(blank=True, null=True)), ("created_at", models.DateTimeField(auto_now_add=True)),
        ], options={"ordering": ["-is_featured", "-created_at"]}),
        migrations.CreateModel(name="CareerApplication", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("full_name", models.CharField(max_length=160)), ("email", models.EmailField(max_length=254)),
            ("phone", models.CharField(blank=True, max_length=30)), ("cover_letter", models.TextField(blank=True)),
            ("resume", models.FileField(upload_to="career-resumes/")), ("is_reviewed", models.BooleanField(default=False)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("opening", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="applications", to="core.careeropening")),
        ], options={"ordering": ["-created_at"]}),
    ]
