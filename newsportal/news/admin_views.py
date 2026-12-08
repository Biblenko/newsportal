from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.db.models import Count
from .models import Article, Comment, SiteAppearance
from .forms import ArticleForm, RSSImportForm, AdminCreateUserForm, SiteAppearanceForm
from .decorators import portal_admin_required
from .importers import import_articles_from_rss


@portal_admin_required
def admin_dashboard(request):
    articles_count = Article.objects.count()
    users_count = User.objects.count()
    comments_count = Comment.objects.count()

    top_by_views = Article.objects.order_by('-views_count')[:10]
    top_by_comments = Article.objects.annotate(
        comments_total=Count('comments')
    ).order_by('-comments_total', '-views_count')[:10]
    top_by_bookmarks = Article.objects.annotate(
        bookmarks_total=Count('bookmarked_by')
    ).order_by('-bookmarks_total', '-views_count')[:10]

    context = {
        'articles_count': articles_count,
        'users_count': users_count,
        'comments_count': comments_count,
        'top_by_views': top_by_views,
        'top_by_comments': top_by_comments,
        'top_by_bookmarks': top_by_bookmarks,
    }
    return render(request, 'news/admin/dashboard.html', context)


@portal_admin_required
def admin_articles(request):
    articles = Article.objects.select_related('author').prefetch_related('tags').all()
    comments = Comment.objects.select_related('author', 'article').order_by('-created_at')[:50]
    import_form = RSSImportForm()

    if request.method == 'POST' and 'import_rss' in request.POST:
        import_form = RSSImportForm(request.POST)
        if import_form.is_valid():
            added, errors = import_articles_from_rss(
                feed_url=import_form.cleaned_data['feed_url'],
                author=request.user,
                limit=import_form.cleaned_data['limit']
            )
            if added:
                messages.success(request, f"Завантажено нових матеріалів: {added}.")
            else:
                messages.info(request, "Нових матеріалів не знайдено або вони вже існують.")
            for err in errors:
                messages.error(request, err)
            return redirect('admin_articles')

    return render(request, 'news/admin/articles.html', {
        'articles': articles,
        'comments': comments,
        'import_form': import_form,
    })


@portal_admin_required
def admin_article_create(request):
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            form.save_m2m()
            messages.success(request, "Матеріал опубліковано.")
            return redirect('admin_articles')
    else:
        form = ArticleForm()
    return render(request, 'news/admin/article_form.html', {'form': form, 'title': 'Новий матеріал'})


@portal_admin_required
def admin_article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            form.save()
            messages.success(request, "Матеріал оновлено.")
            return redirect('admin_articles')
    else:
        form = ArticleForm(instance=article)
    return render(request, 'news/admin/article_form.html', {'form': form, 'title': 'Редагування матеріалу'})


@portal_admin_required
def admin_article_delete(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == 'POST':
        article.delete()
        messages.success(request, "Матеріал видалено.")
    return redirect('admin_articles')


@portal_admin_required
def admin_comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if request.method == 'POST':
        comment.delete()
        messages.success(request, "Коментар видалено.")
    return redirect(request.META.get('HTTP_REFERER') or 'admin_articles')


@portal_admin_required
def admin_users(request):
    users = User.objects.select_related('profile').prefetch_related('groups').order_by('username')
    create_form = AdminCreateUserForm()

    if request.method == 'POST' and 'create_user' in request.POST:
        create_form = AdminCreateUserForm(request.POST)
        if create_form.is_valid():
            create_form.save()
            messages.success(request, "Користувача створено.")
            return redirect('admin_users')

    return render(request, 'news/admin/users.html', {
        'users': users,
        'create_form': create_form,
    })


@portal_admin_required
def admin_user_ban(request, user_id, duration):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, "Ви не можете заблокувати власний акаунт.")
        return redirect('admin_users')

    if request.method == 'POST':
        profile = getattr(target_user, 'profile', None)
        if profile is None:
            from .models import UserProfile
            profile = UserProfile.objects.create(user=target_user)

        profile.ban(duration)
        labels = {
            'day': 'на 1 день',
            'week': 'на 1 тиждень',
            'month': 'на 1 місяць',
            'forever': 'назавжди',
            'unban': 'розблоковано',
        }
        messages.success(request, f"Користувача {target_user.username}: {labels.get(duration, duration)}.")
    return redirect('admin_users')


@portal_admin_required
def admin_user_delete(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, "Ви не можете видалити власний акаунт.")
        return redirect('admin_users')

    if request.method == 'POST':
        target_user.delete()
        messages.success(request, "Користувача видалено.")
    return redirect('admin_users')


@portal_admin_required
def admin_toggle_admin_role(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        group, _ = Group.objects.get_or_create(name='Portal Admins')
        if group in target_user.groups.all():
            target_user.groups.remove(group)
            messages.info(request, f"Користувача {target_user.username} видалено з групи адміністраторів.")
        else:
            target_user.groups.add(group)
            messages.success(request, f"Користувача {target_user.username} додано до групи адміністраторів.")
    return redirect('admin_users')


@portal_admin_required
def admin_appearance(request):
    appearance = SiteAppearance.load()
    if request.method == 'POST':
        form = SiteAppearanceForm(request.POST, instance=appearance)
        if form.is_valid():
            form.save()
            messages.success(request, "Налаштування оформлення порталу збережено.")
            return redirect('admin_appearance')
    else:
        form = SiteAppearanceForm(instance=appearance)
    return render(request, 'news/admin/appearance.html', {'form': form})