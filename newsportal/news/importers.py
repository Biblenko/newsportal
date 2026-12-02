import urllib.request
import xml.etree.ElementTree as ET
from django.utils.html import strip_tags
from django.utils.text import slugify
from .models import Article, Tag


def import_articles_from_rss(feed_url, author, limit=10):
    """
    Завантажує новини з RSS/Atom стрічки та створює статті.
    Повертає кортеж: (кількість_доданих, список_помилок).
    """
    created_count = 0
    errors = []

    try:
        req = urllib.request.Request(
            feed_url,
            headers={'User-Agent': 'Mozilla/5.0 CityNewsPortal/1.0'}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            xml_data = response.read()

        root = ET.fromstring(xml_data)
        items = root.findall('.//item')
        if not items:
            # Спроба знайти елементи Atom
            items = root.findall('.//{http://www.w3.org/2005/Atom}entry')

        for item in items[:limit]:
            title_el = item.find('title')
            if title_el is None:
                title_el = item.find('{http://www.w3.org/2005/Atom}title')

            desc_el = item.find('description')
            if desc_el is None:
                desc_el = item.find('{http://www.w3.org/2005/Atom}summary')
            if desc_el is None:
                desc_el = item.find('{http://www.w3.org/2005/Atom}content')

            link_el = item.find('link')
            link_url = None
            if link_el is not None:
                link_url = link_el.text.strip() if link_el.text else link_el.attrib.get('href')

            title = strip_tags(title_el.text).strip() if (title_el is not None and title_el.text) else ''
            raw_content = desc_el.text if (desc_el is not None and desc_el.text) else ''
            content = strip_tags(raw_content).strip()

            if not title or not content:
                continue

            # Уникаємо дублікатів за заголовком або посиланням-джерелом
            if link_url and Article.objects.filter(source_url=link_url).exists():
                continue
            if Article.objects.filter(title=title).exists():
                continue

            article = Article.objects.create(
                title=title[:255],
                content=content,
                author=author,
                source_url=link_url[:200] if link_url else None
            )

            # Теги з <category> (якщо є)
            for cat in item.findall('category'):
                tag_name = (cat.text or '').strip()
                if tag_name:
                    tag_slug = slugify(tag_name, allow_unicode=True)[:60] or f"tag-{article.pk}"
                    tag, _ = Tag.objects.get_or_create(
                        name=tag_name[:50],
                        defaults={'slug': tag_slug}
                    )
                    article.tags.add(tag)

            created_count += 1

    except Exception as exc:
        errors.append(f"Помилка завантаження стрічки: {exc}")

    return created_count, errors