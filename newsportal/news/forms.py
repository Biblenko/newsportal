from django import forms
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm
from .models import Article, Comment, Tag, SiteAppearance


class RegisterForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        label="Логин",
        widget=forms.TextInput(attrs={'placeholder': 'Придумайте логин (например, ivan_kyiv)'})
    )
    email = forms.EmailField(
        required=False,
        label="Email (необов'язково)",
        widget=forms.EmailInput(attrs={'placeholder': 'name@example.com'})
    )
    password1 = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={'placeholder': 'Мінімум 6 символів'})
    )
    password2 = forms.CharField(
        label="Повторіть пароль",
        widget=forms.PasswordInput(attrs={'placeholder': 'Введіть пароль ще раз'})
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if not username:
            raise forms.ValidationError("Введіть логін.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Користувач із таким логіном уже існує.")
        return username

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1') or ''
        if len(password1) < 6:
            raise forms.ValidationError("Пароль має містити щонайменше 6 символів.")
        return password1

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', "Паролі не збігаються.")
        return cleaned_data

    def save(self):
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data.get('email') or '',
            password=self.cleaned_data['password1'],
        )
        return user

class ArticleForm(forms.ModelForm):
    new_tags = forms.CharField(
        required=False,
        label="Нові теги (через кому)",
        widget=forms.TextInput(attrs={'placeholder': 'наприклад: дороги, транспорт, благоустрій'})
    )

    class Meta:
        model = Article
        fields = ['title', 'image', 'content', 'tags', 'source_url']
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