"""engine/design/template_engine.py — templateengine

TemplateEngine — Jinja2 template渲染 + componentsystem + template继承 + 现代化 UI generate
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment, FileSystemLoader, ChoiceLoader, DictLoader, TemplateNotFound

from ..core.utils import ensure_dir, load_yaml, site_path


class TemplateEngine:
    """templateengine"""

    LAYOUTS = {
        "base": '''<!DOCTYPE html>
<html lang="{{ lang | default("en") }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title | default("Site") }}</title>
    {% block head %}
    <link rel="stylesheet" href="/assets/css/main.css">
    {% endblock %}
</head>
<body>
    {% block header %}
    <nav class="nav">
        <div class="nav__container">
            <a href="/" class="nav__brand">{{ site_name | default("Site") }}</a>
        </div>
    </nav>
    {% endblock %}

    <main class="main">
        {% block content %}{% endblock %}
    </main>

    {% block footer %}
    <footer class="footer">
        <p>&copy; {{ year | default("2024") }} {{ site_name | default("Site") }}</p>
    </footer>
    {% endblock %}

    {% block scripts %}
    <script src="/assets/js/main.js"></script>
    {% endblock %}
</body>
</html>''',
        "page": '''{% extends "base" %}
{% block content %}
<div class="page">
    <h1>{{ title }}</h1>
    {{ body }}
</div>
{% endblock %}''',
        "blog": '''{% extends "base" %}
{% block content %}
<article class="blog-post">
    <header class="blog-post__header">
        <h1>{{ title }}</h1>
        <p class="blog-post__meta">{{ date | default("") }}</p>
    </header>
    <div class="blog-post__content">
        {{ content }}
    </div>
</article>
{% endblock %}''',
        "product": '''{% extends "base" %}
{% block content %}
<div class="product-page">
    <div class="product__gallery">
        {% for image in images %}
        <img src="{{ image }}" alt="{{ title }}">
        {% endfor %}
    </div>
    <div class="product__info">
        <h1>{{ title }}</h1>
        <p class="product__price">{{ price }}</p>
        <p class="product__description">{{ description }}</p>
        <ul class="product__features">
            {% for feature in features %}
            <li>{{ feature }}</li>
            {% endfor %}
        </ul>
    </div>
</div>
{% endblock %}''',
    }

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.templates_dir = self.site_dir / "templates"
        self.design_system = self._load_design_system()
        self._env = self._init_jinja2()

    def _init_jinja2(self) -> Environment:
        """初始化 Jinja2 环境"""
        loaders = []

        if self.templates_dir.exists():
            loaders.append(FileSystemLoader(str(self.templates_dir)))

        loaders.append(DictLoader(self.LAYOUTS))

        env = Environment(
            loader=ChoiceLoader(loaders),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )

        env.globals.update({
            "site_name": self.site_name,
            "render_component": self.render_component,
            "year": "2024",
        })

        env.filters.update({
            "truncate": self._filter_truncate,
            "date_format": self._filter_date_format,
            "currency": self._filter_currency,
        })

        return env

    # ----------------------------------------
    # 渲染
    # ----------------------------------------

    def render(self, template_name: str, context: dict) -> str:
        """渲染template"""
        try:
            template = self._env.get_template(template_name)
            return template.render(**context)
        except TemplateNotFound:
            return self._render_fallback(template_name, context)
        except Exception as e:
            return f"<!-- template渲染error: {str(e)} -->"

    def render_string(self, template_str: str, context: dict) -> str:
        """渲染字符串template"""
        try:
            template = self._env.from_string(template_str)
            return template.render(**context)
        except Exception as e:
            return f"<!-- 字符串template渲染error: {str(e)} -->"

    # ----------------------------------------
    # component
    # ----------------------------------------

    def render_component(self, component_name: str, props: dict) -> str:
        """渲染component"""
        components = {
            "hero": self._component_hero,
            "card_grid": self._component_card_grid,
            "cta": self._component_cta,
            "feature_list": self._component_feature_list,
            "testimonial": self._component_testimonial,
            "contact_form": self._component_contact_form,
            "navbar": self._component_navbar,
            "footer": self._component_footer,
            "breadcrumb": self._component_breadcrumb,
            "pagination": self._component_pagination,
            "language_switcher": self._component_language_switcher,
            "cookie_banner": self._component_cookie_banner,
        }

        renderer = components.get(component_name)
        if renderer:
            return renderer(props)
        return f"<!-- 知component: {component_name} -->"

    # ----------------------------------------
    # 内置component
    # ----------------------------------------

    def _component_hero(self, props: dict) -> str:
        title = props.get("title", "")
        subtitle = props.get("subtitle", "")
        cta_text = props.get("cta_text", "Learn More")
        cta_link = props.get("cta_link", "#")
        bg_image = props.get("background_image", "")

        bg_style = f' style="background-image: url({bg_image})"' if bg_image else ""
        return f'''
<section class="hero"{bg_style}>
    <div class="hero__content">
        <h1 class="hero__title animate-fade-in-up">{title}</h1>
        <p class="hero__subtitle animate-fade-in-up delay-1">{subtitle}</p>
        <a href="{cta_link}" class="btn btn--primary animate-fade-in-up delay-2">{cta_text}</a>
    </div>
</section>'''

    def _component_card_grid(self, props: dict) -> str:
        cards = props.get("cards", [])
        columns = props.get("columns", 3)

        cards_html = ""
        for i, card in enumerate(cards):
            cards_html += f'''
        <article class="card animate-fade-in-up" style="animation-delay: {i * 0.1}s">
            <img src="{card.get('image', '')}" alt="{card.get('title', '')}" class="card__image">
            <div class="card__body">
                <h3 class="card__title">{card.get('title', '')}</h3>
                <p class="card__text">{card.get('description', '')}</p>
                <a href="{card.get('link', '#')}" class="card__link">Learn More →</a>
            </div>
        </article>'''

        return f'''
<section class="card-grid card-grid--{columns}">
    <div class="card-grid__container">
        {cards_html}
    </div>
</section>'''

    def _component_cta(self, props: dict) -> str:
        title = props.get("title", "Ready to Get Started?")
        text = props.get("text", "Contact us today for a free consultation")
        button_text = props.get("button_text", "Contact Us")
        button_link = props.get("button_link", "/contact")

        return f'''
<section class="cta animate-fade-in">
    <div class="cta__container">
        <h2 class="cta__title">{title}</h2>
        <p class="cta__text">{text}</p>
        <a href="{button_link}" class="btn btn--primary btn--large">{button_text}</a>
    </div>
</section>'''

    def _component_feature_list(self, props: dict) -> str:
        features = props.get("features", [])

        items_html = ""
        for i, feature in enumerate(features):
            items_html += f'''
        <li class="feature animate-slide-in-right" style="animation-delay: {i * 0.1}s">
            <span class="feature__icon">{feature.get('icon', '✓')}</span>
            <div class="feature__content">
                <h3 class="feature__title">{feature.get('title', '')}</h3>
                <p class="feature__description">{feature.get('description', '')}</p>
            </div>
        </li>'''

        return f'''
<section class="features">
    <ul class="features__list">
        {items_html}
    </ul>
</section>'''

    def _component_testimonial(self, props: dict) -> str:
        quote = props.get("quote", "")
        author = props.get("author", "")
        role = props.get("role", "")
        avatar = props.get("avatar", "")

        return f'''
<section class="testimonial animate-fade-in">
    <blockquote class="testimonial__quote">"{quote}"</blockquote>
    <div class="testimonial__author">
        <img src="{avatar}" alt="{author}" class="testimonial__avatar">
        <div>
            <p class="testimonial__name">{author}</p>
            <p class="testimonial__role">{role}</p>
        </div>
    </div>
</section>'''

    def _component_contact_form(self, props: dict) -> str:
        action = props.get("action", "/api/contact")
        fields = props.get("fields", ["name", "email", "message"])

        fields_html = ""
        for field in fields:
            if field == "message":
                fields_html += f'''
            <div class="form__group">
                <label for="{field}" class="form__label">{field.title()}</label>
                <textarea id="{field}" name="{field}" class="form__input form__textarea" required></textarea>
            </div>'''
            else:
                fields_html += f'''
            <div class="form__group">
                <label for="{field}" class="form__label">{field.title()}</label>
                <input type="{field}" id="{field}" name="{field}" class="form__input" required>
            </div>'''

        return f'''
<form class="form animate-fade-in-up" action="{action}" method="POST">
    {fields_html}
    <button type="submit" class="btn btn--primary">Send Message</button>
</form>'''

    def _component_navbar(self, props: dict) -> str:
        brand = props.get("brand", "")
        links = props.get("links", [])
        current_lang = props.get("current_lang", "en")
        languages = props.get("languages", [])

        links_html = ""
        for link in links:
            active = "nav__link--active" if link.get("active") else ""
            links_html += f'<li class="nav__item"><a href="{link.get("url", "#")}" class="nav__link {active}">{link.get("text", "")}</a></li>'

        lang_switcher = ""
        if languages:
            lang_items = "".join([
                f'<li class="nav__item"><a href="/{lang}/" class="nav__link {"nav__link--active" if lang == current_lang else ""}">{lang}</a></li>'
                for lang in languages
            ])
            lang_switcher = f'''<ul class="nav__menu nav__menu--lang">{lang_items}</ul>'''

        return f'''
<nav class="nav">
    <div class="nav__container">
        <a href="/" class="nav__brand">{brand}</a>
        <button class="nav__toggle" aria-label="Toggle menu">
            <span></span><span></span><span></span>
        </button>
        <ul class="nav__menu">
            {links_html}
        </ul>
        {lang_switcher}
    </div>
</nav>'''

    def _component_footer(self, props: dict) -> str:
        copyright_text = props.get("copyright", "")
        links = props.get("links", [])

        links_html = ""
        for link in links:
            links_html += f'<li><a href="{link.get("url", "#")}">{link.get("text", "")}</a></li>'

        return f'''
<footer class="footer">
    <div class="footer__container">
        <div class="footer__links">
            <ul>{links_html}</ul>
        </div>
        <p class="footer__copyright">{copyright_text}</p>
    </div>
</footer>'''

    def _component_breadcrumb(self, props: dict) -> str:
        items = props.get("items", [])

        items_html = ""
        for i, item in enumerate(items):
            if i < len(items) - 1:
                items_html += f'<li class="breadcrumb__item"><a href="{item.get("url", "#")}">{item.get("name", "")}</a><span class="breadcrumb__separator">/</span></li>'
            else:
                items_html += f'<li class="breadcrumb__item breadcrumb__item--active">{item.get("name", "")}</li>'

        return f'''
<nav class="breadcrumb">
    <ol class="breadcrumb__list">
        {items_html}
    </ol>
</nav>'''

    def _component_pagination(self, props: dict) -> str:
        current = props.get("current", 1)
        total = props.get("total", 1)

        items_html = ""
        for i in range(1, total + 1):
            active = "pagination__item--active" if i == current else ""
            items_html += f'<li class="pagination__item {active}"><a href="?page={i}">{i}</a></li>'

        return f'''
<nav class="pagination">
    <ul class="pagination__list">
        {items_html}
    </ul>
</nav>'''

    def _component_language_switcher(self, props: dict) -> str:
        current_lang = props.get("current_lang", "en")
        languages = props.get("languages", [("en", "English"), ("zh", "Chinese"), ("de", "Deutsch")])
        current_url = props.get("current_url", "")

        options_html = ""
        for lang_code, lang_name in languages:
            if lang_code == current_lang:
                options_html += f'<option value="{lang_code}" selected>{lang_name}</option>'
            else:
                target_url = f"/{lang_code}{current_url}" if current_url else f"/{lang_code}/"
                options_html += f'<option value="{target_url}">{lang_name}</option>'

        return f'''
<div class="language-switcher">
    <select onchange="window.location.href=this.value" class="language-switcher__select">
        {options_html}
    </select>
</div>'''

    def _component_cookie_banner(self, props: dict) -> str:
        regulation = props.get("regulation", "gdpr")
        accept_text = props.get("accept_text", "Accept all")
        reject_text = props.get("reject_text", "Reject all")
        customize_text = props.get("customize_text", "Customize")

        return f'''
<div class="cookie-banner" id="cookieBanner">
    <div class="cookie-banner__content">
        <p>We use cookies to enhance your browsing experience. By continuing, you agree to our use of cookies.</p>
        <div class="cookie-banner__actions">
            <button class="btn btn--secondary" onclick="document.getElementById('cookieBanner').remove()">{reject_text}</button>
            <button class="btn btn--primary" onclick="document.getElementById('cookieBanner').remove()">{accept_text}</button>
        </div>
    </div>
</div>'''

    # ----------------------------------------
    # filter器
    # ----------------------------------------

    def _filter_truncate(self, text: str, length: int = 100) -> str:
        """截断文本"""
        if len(text) <= length:
            return text
        return text[:length] + "..."

    def _filter_date_format(self, date_str: str, format: str = "%Y-%m-%d") -> str:
        """格式化日期"""
        from datetime import datetime
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return dt.strftime(format)
        except:
            return date_str

    def _filter_currency(self, amount: float, currency: str = "USD") -> str:
        """格式化货币"""
        return f"{currency} {amount:,.2f}"

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _load_design_system(self) -> dict:
        path = self.site_dir / "config" / "design-system.yaml"
        return load_yaml(path) or {}

    def _render_fallback(self, template_name: str, context: dict) -> str:
        """回退渲染"""
        return f"<!-- template {template_name} notexists -->\n<h1>{context.get('title', 'Page')}</h1>"

    # ----------------------------------------
    # theme
    # ----------------------------------------

    def generate_theme_css(self, theme: dict) -> str:
        """generatetheme CSS"""
        colors = theme.get("colors", {})
        typography = theme.get("typography", {})

        css_vars = []
        for name, value in colors.items():
            css_vars.append(f"  --color-{name}: {value};")

        if "font_family" in typography:
            css_vars.append(f"  --font-family: {typography['font_family']};")
        if "font_size_base" in typography:
            css_vars.append(f"  --font-size-base: {typography['font_size_base']};")

        return f""":root {{
{chr(10).join(css_vars)}
}}"""

    def get_available_templates(self) -> list:
        """list可template"""
        templates = list(self.LAYOUTS.keys())
        if self.templates_dir.exists():
            for f in self.templates_dir.glob("**/*.html"):
                templates.append(str(f.relative_to(self.templates_dir)))
        return templates

    def add_template(self, name: str, content: str) -> None:
        """addtemplate"""
        self._env.loader.loaders[1].mapping[name] = content

    def reload(self) -> None:
        """re-loadtemplate"""
        self._env = self._init_jinja2()
