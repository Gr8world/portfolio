from datetime import datetime

from .models import BlogPageContent, LegalPage, SiteConfiguration


def site_content(request):
    return {
        "site_config": SiteConfiguration.load(),
        "current_year": datetime.now().year,
        "insights_page_visible": BlogPageContent.load().is_visible,
        "footer_legal_pages": LegalPage.objects.filter(is_published=True, show_in_footer=True).order_by("display_order", "title"),
    }
