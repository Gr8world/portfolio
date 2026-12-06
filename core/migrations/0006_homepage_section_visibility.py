from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0005_blog_careers_why_and_media"),
    ]

    operations = [
        migrations.AddField(model_name="homepagecontent", name="show_hero", field=models.BooleanField(default=True, verbose_name="Show hero section")),
        migrations.AddField(model_name="homepagecontent", name="show_services", field=models.BooleanField(default=True, verbose_name="Show services section")),
        migrations.AddField(model_name="homepagecontent", name="show_about", field=models.BooleanField(default=True, verbose_name="Show about section")),
        migrations.AddField(model_name="homepagecontent", name="show_portfolio", field=models.BooleanField(default=True, verbose_name="Show portfolio section")),
        migrations.AddField(model_name="homepagecontent", name="show_testimonials", field=models.BooleanField(default=True, verbose_name="Show testimonials section")),
        migrations.AddField(model_name="homepagecontent", name="show_pricing", field=models.BooleanField(default=True, verbose_name="Show pricing section")),
        migrations.AddField(model_name="homepagecontent", name="show_contact", field=models.BooleanField(default=True, verbose_name="Show contact section")),
        migrations.AddField(model_name="homepagecontent", name="show_latest_insights", field=models.BooleanField(default=True, verbose_name="Show latest insights section")),
    ]
