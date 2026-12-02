from django import forms
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm
from .models import Article, Comment, Tag, SiteAppearance


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')


class ArticleForm(forms.ModelForm):
    new_tags = forms.CharField(
        required=False,
        label="Нові теги (через кому)",
        widget=forms.TextInput(attrs={'placeholder': 'наприклад: дороги, транспорт, благоустрій'})
    )

    class Meta:
        model = Article
        fields = ['title', 'content', 'tags', 'source_url']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 8}),
            'tags': forms.CheckboxSelectMultiple(),
        }

    def save(self, commit=True):
        article = super().save(commit=commit)
        raw_tags = self.cleaned_data.get('new_tags', '')
        if raw_tags:
            tag_names = [t.strip() for t in raw_tags.split(',') if t.strip()]
            for name in tag_names:
                from django.utils.text import slugify
                slug = slugify(name, allow_unicode=True)[:60] or f"tag-{name[:20]}"
                tag, _ = Tag.objects.get_or_create(name=name[:50], defaults={'slug': slug})
                if commit:
                    article.tags.add(tag)
        return article


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Напишіть ваш коментар...'})
        }
        labels = {'text': 'Коментар'}


class RSSImportForm(forms.Form):
    feed_url = forms.URLField(
        label="URL RSS/Atom стрічки",
        widget=forms.URLInput(attrs={'placeholder': 'https://example.com/rss.xml'})
    )
    limit = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=10,
        label="Максимум новин за один раз"
    )


class AdminCreateUserForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Пароль")
    is_portal_admin = forms.BooleanField(required=False, label="Додати до групи адміністраторів порталу")

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            if self.cleaned_data.get('is_portal_admin'):
                group, _ = Group.objects.get_or_create(name='Portal Admins')
                user.groups.add(group)
        return user


class SiteAppearanceForm(forms.ModelForm):
    class Meta:
        model = SiteAppearance
        fields = ['background_color', 'text_color', 'font_size']
        widgets = {
            'background_color': forms.TextInput(attrs={'type': 'color'}),
            'text_color': forms.TextInput(attrs={'type': 'color'}),
            'font_size': forms.NumberInput(attrs={'min': 12, 'max': 28}),
        }