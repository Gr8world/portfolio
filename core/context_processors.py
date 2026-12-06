from datetime import datetime

from .models import BlogPageContent, SiteConfiguration


def site_content(request):
    return {
        "site_config": SiteConfiguration.load(),
        "current_year": datetime.now().year,
        "insights_page_visible": BlogPageContent.load().is_visible,
    }
