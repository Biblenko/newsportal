from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.db.models import Q, F, Count

from .decorators import portal_admin_required
from .importers import import_articles_from_rss
from .models import Article, Tag, Comment, Bookmark, SiteAppearance
from .forms import RegisterForm, CommentForm, SiteAppearanceForm, AdminCreateUserForm, ArticleForm, RSSImportForm

from news.models import News, Category, TagPost

# Create your views here.

menu = [
    {
        'title': 'Home',
        'url_name': 'index',
    },
    {
        'title': 'About',
        'url_name': 'about',
    },
    {
        'title': 'Add Post',
        'url_name': '',
    },
    {
        'title': 'Login',
        'url_name': '',
    },
]

# Test
def index(request):
    posts = News.published.all()

    data = {
        'title': 'Main Page',
        'menu': menu,
        'posts': posts,
        'category_select': 0,
    }

    return render(request, "news/index.html", data)

def about(request):
    data = {
        'title': 'About',
        'menu': menu,
    }

    return render(request, "news/about.html", data)

def show_post(request, post_slug):
    post = get_object_or_404(News, slug=post_slug)

    data = {
        'title': post.title,
        'menu': menu,
        'post': post,
        'category_select': 0,
    }

    return render(request, "news/post.html", data)

def show_category(request, category_slug):


    category = get_object_or_404(Category, slug=category_slug)
    posts = News.published.filter(category_id=category.pk)

    data = {
        'title': f'Category {category.name}',
        'menu': menu,
        'posts': posts,
        'category_select': category.pk,
    }

    return render(request, "news/index.html", data)

def show_tag_postlist(request, tag_slug):
    tag = get_object_or_404(TagPost, slug=tag_slug)
    posts = tag.tags.filter(is_published=News.Status.PUBLISHED)

    data = {
        'title': f'Tag {tag.tag}',
        'menu': menu,
        'posts': posts,
        'category_select': None,
    }

    return render(request, "news/index.html", context=data)

def page_not_found(request, exception):
    return HttpResponseNotFound(f"<h1>404 {exception}</h1>")

#Project
def article_list(request):
    articles = Article.objects.select_related('author').prefetch_related('tags').all()

    # Пошук за словами у назві або тексті
    query = request.GET.get('q', '').strip()
    if query:
        words = query.split()
        for word in words:
            articles = articles.filter(Q(title__icontains=word) | Q(content__icontains=word))

    # Фільтрація за тегом
    selected_tag = request.GET.get('tag', '').strip()
    if selected_tag:
        articles = articles.filter(tags__slug=selected_tag)

    # Фільтрація за автором
    selected_author = request.GET.get('author', '').strip()
    if selected_author:
        articles = articles.filter(author__username=selected_author)

    # Сортування: за датою публікації, автором або тегами
    sort_by = request.GET.get('sort', 'date')
    sort_map = {
        'date': '-created_at',
        'date_asc': 'created_at',
        'author': 'author__username',
        'tag': 'tags__name',
    }
    order_field = sort_map.get(sort_by, '-created_at')
    articles = articles.order_by(order_field, '-created_at').distinct()

    tags = Tag.objects.order_by('name')
    authors = User.objects.filter(articles__isnull=False).distinct().order_by('username')

    bookmarked_ids = set()
    if request.user.is_authenticated:
        bookmarked_ids = set(
            Bookmark.objects.filter(user=request.user).values_list('article_id', flat=True)
        )

    context = {
        'articles': articles,
        'tags': tags,
        'authors': authors,
        'query': query,
        'selected_tag': selected_tag,
        'selected_author': selected_author,
        'sort_by': sort_by,
        'bookmarked_ids': bookmarked_ids,
    }
    return render(request, 'news/article_list.html', context)


def article_detail(request, pk):
    article = get_object_or_404(
        Article.objects.select_related('author').prefetch_related('tags', 'comments__author'),
        pk=pk
    )

    # Лічильник переглядів (без зайвого перезапису updated_at)
    Article.objects.filter(pk=article.pk).update(views_count=F('views_count') + 1)
    article.refresh_from_db(fields=['views_count'])

    is_bookmarked = False
    comment_form = None

    if request.user.is_authenticated:
        is_bookmarked = Bookmark.objects.filter(user=request.user, article=article).exists()
        if request.method == 'POST':
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.article = article
                comment.author = request.user
                comment.save()
                messages.success(request, "Коментар додано.")
                return redirect('article_detail', pk=article.pk)
        else:
            comment_form = CommentForm()

    context = {
        'article': article,
        'is_bookmarked': is_bookmarked,
        'comment_form': comment_form,
    }
    return render(request, 'news/article_detail.html', context)


@login_required
def toggle_bookmark(request, pk):
    article = get_object_or_404(Article, pk=pk)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, article=article)
    if not created:
        bookmark.delete()
        messages.info(request, "Статтю видалено зі збережених.")
    else:
        messages.success(request, "Статтю збережено для подальшого читання.")
    return redirect(request.META.get('HTTP_REFERER') or 'article_detail', pk=article.pk)


@login_required
def saved_articles(request):
    bookmarks = Bookmark.objects.filter(user=request.user).select_related('article__author').prefetch_related('article__tags')
    return render(request, 'news/saved_articles.html', {'bookmarks': bookmarks})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('article_list')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, f"Вітаємо, {user.username}! Акаунт створено.")
            return redirect('article_list')
        else:
            messages.error(request, "Не вдалося зареєструватися. Перевірте підказки під полями форми.")
    else:
        form = RegisterForm()

    return render(request, 'news/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('article_list')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            profile = getattr(user, 'profile', None)
            if profile and profile.is_banned:
                if profile.is_permanently_banned:
                    messages.error(request, "Ваш акаунт заблоковано назавжди.")
                else:
                    until_str = profile.banned_until.strftime("%d.%m.%Y %H:%M")
                    messages.error(request, f"Ваш акаунт заблоковано до {until_str}.")
                return render(request, 'news/login.html', {'form': form})

            login(request, user)
            messages.success(request, f"Вітаємо, {user.username}!")
            next_url = request.GET.get('next') or 'article_list'
            return redirect(next_url)
    else:
        form = AuthenticationForm()
    return render(request, 'news/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "Ви вийшли з акаунту.")
    return redirect('article_list')