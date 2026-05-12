from .models import SiteSettings


def site_branding(request):
    return {"site_settings": SiteSettings.get()}
