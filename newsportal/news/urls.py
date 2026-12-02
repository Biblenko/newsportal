from django.urls import path, re_path, register_converter

from news import converters, views, admin_views

register_converter(converters.FourDigitYearConverter, 'yyyy')

urlpatterns = [
    # Tecтова, моя
    # path('', views.index, name='index'),
    # path('about/', views.about, name='about'),
    # path('post/<slug:post_slug>/', views.show_post, name='post'),
    # path('category/<slug:category_slug>/', views.show_category, name='category'),
    # path('tag/<slug:tag_slug>/', views.show_tag_postlist, name='tag'),
    # path('archive/<yyyy:year>/', views.archive, name='archive'),

    # Публічна частина
    path('', views.article_list, name='article_list'),
    path('article/<int:pk>/', views.article_detail, name='article_detail'),
    path('article/<int:pk>/bookmark/', views.toggle_bookmark, name='toggle_bookmark'),
    path('saved/', views.saved_articles, name='saved_articles'),

    # Автентифікація
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Кастомна панель адміністратора порталу
    path('portal-admin/', admin_views.admin_dashboard, name='admin_dashboard'),
    path('portal-admin/articles/', admin_views.admin_articles, name='admin_articles'),
    path('portal-admin/articles/create/', admin_views.admin_article_create, name='admin_article_create'),
    path('portal-admin/articles/<int:pk>/edit/', admin_views.admin_article_edit, name='admin_article_edit'),
    path('portal-admin/articles/<int:pk>/delete/', admin_views.admin_article_delete, name='admin_article_delete'),
    path('portal-admin/comments/<int:pk>/delete/', admin_views.admin_comment_delete, name='admin_comment_delete'),

    path('portal-admin/users/', admin_views.admin_users, name='admin_users'),
    path('portal-admin/users/<int:user_id>/ban/<str:duration>/', admin_views.admin_user_ban, name='admin_user_ban'),
    path('portal-admin/users/<int:user_id>/delete/', admin_views.admin_user_delete, name='admin_user_delete'),
    path('portal-admin/users/<int:user_id>/toggle-admin/', admin_views.admin_toggle_admin_role, name='admin_toggle_admin_role'),

    path('portal-admin/appearance/', admin_views.admin_appearance, name='admin_appearance'),
]

