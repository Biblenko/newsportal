def site_settings(request):
    from django.contrib.auth.models import Group
    from .models import SiteAppearance

    appearance = SiteAppearance.load()
    is_portal_admin = False
    if request.user.is_authenticated:
        is_portal_admin = (
            request.user.is_superuser or
            request.user.groups.filter(name='Portal Admins').exists()
        )
    return {
        'site_appearance': appearance,
        'is_portal_admin': is_portal_admin,
    }