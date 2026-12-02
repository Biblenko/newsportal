from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def portal_admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Увійдіть у систему для доступу до панелі адміністратора.")
            return redirect('login')

        is_admin = (
            request.user.is_superuser or
            request.user.groups.filter(name='Portal Admins').exists()
        )
        if not is_admin:
            messages.error(request, "Недостатньо прав. Цей розділ доступний лише адміністраторам порталу.")
            return redirect('article_list')

        return view_func(request, *args, **kwargs)
    return _wrapped_view