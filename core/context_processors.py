from datetime import datetime

from .models import SiteConfiguration


def site_content(request):
    return {
        "site_config": SiteConfiguration.load(),
        "current_year": datetime.now().year,
        "insights_page_visible": __import__("core.models", fromlist=["BlogPageContent"]).BlogPageContent.load().is_visible,
    }
