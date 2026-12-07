from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0012_merge_career_service_content"),
    ]

    operations = [
        migrations.AddField("service", "hero_badge", models.CharField(blank=True, default="Our Services", max_length=100)),
        migrations.AddField("service", "about_heading", models.CharField(default="About this service", max_length=160)),
        migrations.AddField("service", "show_about", models.BooleanField(default=True)),
        migrations.AddField("service", "features_eyebrow", models.CharField(default="What we offer", max_length=100)),
        migrations.AddField("service", "features_heading", models.CharField(default="What's included", max_length=160)),
        migrations.AddField("service", "show_features", models.BooleanField(default=True)),
        migrations.AddField("service", "benefits_eyebrow", models.CharField(default="Why ARBEOX", max_length=100)),
        migrations.AddField("service", "benefits_heading", models.CharField(default="Built around your business goals", max_length=160)),
        migrations.AddField("service", "show_benefits", models.BooleanField(default=True)),
        migrations.AddField("service", "process_eyebrow", models.CharField(default="How we work", max_length=100)),
        migrations.AddField("service", "process_heading", models.CharField(default="Our delivery process", max_length=160)),
        migrations.AddField("service", "show_process", models.BooleanField(default=True)),
        migrations.AddField("service", "technologies_eyebrow", models.CharField(default="Our tech stack", max_length=100)),
        migrations.AddField("service", "technologies_heading", models.CharField(default="Technologies we work with", max_length=160)),
        migrations.AddField("service", "show_technologies", models.BooleanField(default=True)),
        migrations.AddField("service", "faq_eyebrow", models.CharField(default="FAQs", max_length=100)),
        migrations.AddField("service", "faq_heading", models.CharField(default="Frequently asked questions", max_length=160)),
        migrations.AddField("service", "show_faqs", models.BooleanField(default=True)),
        migrations.AddField("service", "cta_eyebrow", models.CharField(default="Let's build together", max_length=100)),
        migrations.AddField("service", "cta_heading", models.CharField(default="Ready to discuss your project?", max_length=200)),
        migrations.AddField("service", "cta_description", models.TextField(default="Tell us what you're planning. We'll help you map out the right solution for your business.")),
        migrations.AddField("service", "cta_button_text", models.CharField(default="Get a Quote", max_length=80)),
        migrations.AddField("service", "cta_button_url", models.CharField(default="/contact/", help_text="Internal path or full URL.", max_length=500)),
        migrations.AddField("service", "show_cta", models.BooleanField(default=True)),
    ]
