from django import template

import news.views as news_views
from news.models import Category, TagPost

register = template.Library()

@register.inclusion_tag("news/category_list.html")
def show_categories(category_selected=0):
    categories = Category.objects.all()
    return {'categories': categories, 'category_selected': category_selected}

@register.inclusion_tag("news/list_tags.html")
def show_all_tags(category_selected=0):
    tags = TagPost.objects.all()
    return {'tags': tags}
