from django.contrib import admin

from news.models import News, Category, TagPost


# Register your models here.


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    #fields = ['title', 'slug', 'content', 'category', 'tags']
    list_display = ['id', 'title', 'time_created', 'is_published']
    list_display_links = ['id', 'title']
    ordering = ['-time_created','title']

    actions = ['set_published', 'set_draft']
    search_fields = ['title']

    def set_published(self, request, queryset):
        count = queryset.update(is_published=News.Status.PUBLISHED)
        self.message_user(request, f"Published {count} news successfully")

    def set_draft(self, request, queryset):
        count = queryset.update(is_published=News.Status.DRAFT)
        self.message_user(request, f"Draft {count} news successfully")

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']
    list_display_links = ['id', 'name']

@admin.register(TagPost)
class TagAdmin(admin.ModelAdmin):
    list_display = ['id', 'tag']
    list_display_links = ['id', 'tag']