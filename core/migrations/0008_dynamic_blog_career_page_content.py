# Generated for editable blog, careers, and homepage insights copy.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0007_homepage_hero_background_image"),
    ]

    operations = [
        migrations.AddField(
            model_name="homepagecontent",
            name="insights_eyebrow",
            field=models.CharField(default="From our journal", max_length=80),
        ),
        migrations.AddField(
            model_name="homepagecontent",
            name="insights_title",
            field=models.CharField(default="Latest Insights", max_length=120),
        ),
        migrations.AddField(
            model_name="homepagecontent",
            name="insights_description",
            field=models.TextField(default="Ideas, updates and practical technology insights from ARBEOX."),
        ),
        migrations.AddField(
            model_name="homepagecontent",
            name="insights_link_text",
            field=models.CharField(default="View all articles", max_length=60),
        ),
        migrations.AddField(
            model_name="homepagecontent",
            name="insights_empty_text",
            field=models.CharField(default="New ARBEOX articles will appear here soon.", max_length=180),
        ),
        migrations.CreateModel(
            name="BlogPageContent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("hero_badge", models.CharField(default="ARBEOX Insights", max_length=100)),
                ("hero_title", models.CharField(default="Ideas, technology & perspectives", max_length=160)),
                ("hero_description", models.TextField(default="Explore our latest articles, guides and company updates.")),
                ("empty_title", models.CharField(default="Insights are coming soon", max_length=120)),
                ("empty_description", models.CharField(default="Please check back for our latest updates.", max_length=180)),
                ("read_article_text", models.CharField(default="Read article", max_length=60)),
            ],
            options={
                "verbose_name": "Blog Page Content",
                "verbose_name_plural": "Blog Page Content",
            },
        ),
        migrations.CreateModel(
            name="CareerPageContent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("hero_badge", models.CharField(default="Careers at ARBEOX", max_length=100)),
                ("hero_title", models.CharField(default="Build what's next with us", max_length=160)),
                ("hero_description", models.TextField(default="Explore opportunities to learn, create and grow with our team.")),
                ("empty_title", models.CharField(default="No open positions right now", max_length=140)),
                ("empty_description", models.TextField(default="You can still send us your profile for future opportunities.")),
                ("apply_button_text", models.CharField(default="Apply for this role", max_length=60)),
                ("application_title", models.CharField(default="Submit your application", max_length=120)),
                ("application_description", models.CharField(default="Upload your resume (PDF, DOC or DOCX, up to 5 MB).", max_length=200)),
                ("submit_button_text", models.CharField(default="Submit application", max_length=60)),
                ("success_message", models.CharField(default="Your application has been submitted successfully.", max_length=200)),
                ("required_error", models.CharField(default="Name, email and resume are required.", max_length=200)),
                ("resume_error", models.CharField(default="Resume must be PDF, DOC or DOCX and no larger than 5 MB.", max_length=220)),
            ],
            options={
                "verbose_name": "Career Page Content",
                "verbose_name_plural": "Career Page Content",
            },
        ),
    ]
