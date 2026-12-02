from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect


class BanCheckMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            profile = getattr(request.user, 'profile', None)
            if profile and profile.is_banned:
                if profile.is_permanently_banned:
                    msg = "Ваш акаунт заблоковано назавжди."
                else:
                    until_str = profile.banned_until.strftime("%d.%m.%Y %H:%M")
                    msg = f"Ваш акаунт заблоковано до {until_str}."

                logout(request)
                messages.error(request, msg)
                return redirect('login')

        return self.get_response(request)