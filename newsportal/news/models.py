from django.db import models
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
# Create your models here.

# Це мої особисті старі моделі які я створював для навчання
class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_published=News.Status.PUBLISHED)


class News(models.Model):
    # fields
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    title = models.CharField(max_length=255)
    content = models.TextField(blank=True)
    time_created = models.DateTimeField(auto_now_add=True)
    time_updated = models.DateTimeField(auto_now=True)

    class Status(models.IntegerChoices):
        DRAFT =  0, 'Черновий'
        PUBLISHED = 1, 'Опублікований'

    is_published = models.BooleanField(choices=Status.choices, default=Status.DRAFT)

    category = models.ForeignKey('Category', on_delete=models.PROTECT)
    tags = models.ManyToManyField('TagPost', blank=True, related_name='tags')

    # managers
    objects = models.Manager()
    published = PublishedManager()

    # methods
    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-time_created']
        indexes = [
            models.Index(fields=['-time_created'])
        ]

    def get_absolute_url(self):
        return reverse('post', kwargs={'post_slug': self.slug})


class Category(models.Model):
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category', kwargs={'category_slug': self.slug})


class TagPost(models.Model):
    tag = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)

    def __str__(self):
        return self.tag

    def get_absolute_url(self):
        return reverse('tag', kwargs={'tag_slug': self.slug})


# Нові моделі для проекту
class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    banned_until = models.DateTimeField(null=True, blank=True, verbose_name="Забанений до")
    is_permanently_banned = models.BooleanField(default=False, verbose_name="Бан назавжди")

    @property
    def is_banned(self):
        if self.is_permanently_banned:
            return True
        if self.banned_until and self.banned_until > timezone.now():
            return True
        return False

    def ban(self, duration_type):
        now = timezone.now()
        if duration_type == 'day':
            self.banned_until = now + timedelta(days=1)
            self.is_permanently_banned = False
        elif duration_type == 'week':
            self.banned_until = now + timedelta(weeks=1)
            self.is_permanently_banned = False
        elif duration_type == 'month':
            self.banned_until = now + timedelta(days=30)
            self.is_permanently_banned = False
        elif duration_type == 'forever':
            self.is_permanently_banned = True
            self.banned_until = None
        elif duration_type == 'unban':
            self.is_permanently_banned = False
            self.banned_until = None
        self.save()

    def __str__(self):
        return f"Профіль {self.user.username}"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="Назва тегу")
    slug = models.SlugField(max_length=60, unique=True)

    def __str__(self):
        return self.name


class Article(models.Model):
    title = models.CharField(max_length=255, verbose_name="Заголовок")
    content = models.TextField(verbose_name="Текст статті")
    image = models.ImageField(
        upload_to='articles/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="Зображення"
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='articles', verbose_name="Автор")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата публікації")
    tags = models.ManyToManyField(Tag, blank=True, related_name='articles', verbose_name="Теги")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Кількість переглядів")
    source_url = models.URLField(blank=True, null=True, verbose_name="Джерело (якщо імпортовано)")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Comment(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='comments', verbose_name="Стаття")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Автор коментаря")
    text = models.TextField(verbose_name="Текст коментаря")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Коментар від {self.author.username} до {self.article.title}"


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks', verbose_name="Користувач")
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='bookmarked_by', verbose_name="Стаття")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'article')

    def __str__(self):
        return f"{self.user.username} зберіг {self.article.title}"


class SiteAppearance(models.Model):
    background_color = models.CharField(max_length=20, default="#0f172a", verbose_name="Колір фону")
    text_color = models.CharField(max_length=20, default="#f8fafc", verbose_name="Колір шрифту")
    font_size = models.PositiveIntegerField(default=16, verbose_name="Розмір шрифту (px)")

    def save(self, *args, **kwargs):
        # Це для того щоб в базі завжди буде лише один запис налаштувань
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Налаштування зовнішнього вигляду порталу"