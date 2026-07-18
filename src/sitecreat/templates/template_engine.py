"""templateengine — 一generate完美界面

核心设计: 
1. 现代 CSS 动画system(入场动画, 悬停effect, 滚动触发)
2. 完整response式layout(Mobile-first + 流体排版 + 断点optimize)
3. component化template(Hero, cardgrid, details, 表单等)
4. 零 JS 依赖的核心动画(CSS-only), 增强交互minimalist JS
"""

import os
import json
import html as html_module


# type URL directory名的映射(news not可名词, not加 s)
_TYPE_TO_DIR = {
    "product": "products",
    "blog": "blogs",
    "solution": "solutions",
    "news": "news",       # not可, 复同形
    "page": "pages",
}

# type展示标签的映射(list/面包屑)
_TYPE_LABELS = {
    "product": "Products",
    "blog": "Blog",
    "solution": "Solutions",
    "news": "News",
    "page": "Pages",
}


def _type_to_dir(ctype: str) -> str:
    """contenttype转 URL directory名"""
    return _TYPE_TO_DIR.get(ctype, f"{ctype}s")


class TemplateEngine:
    """templateengine — generate完美 UI"""

    def __init__(self, site_dir: str):
        self.site_dir = site_dir
        self.output_dir = os.path.join(site_dir, "output")
        self.config = self._load_config()

    def render_page(self, template_type: str, content: dict, site_config: dict = None) -> str:
        """渲染page为完美 HTML

        Args:
            template_type: page/product_list/product_detail/blog_list/blog_detail/
                          solution_list/solution_detail/news_list/news_detail/home
            content: contentdata
            site_config: siteconfiguration

        Returns:
            完整 HTML 字符串
        """
        config = site_config or self.config

        # generatepage各部
        head = self._render_head(content, config)
        header = self._render_header(config)
        hero = self._render_hero(template_type, content, config)
        main_content = self._render_main(template_type, content, config)
        related = self._render_related(content, config)
        footer = self._render_footer(config)

        # 组装完整page
        html = f"""<!DOCTYPE html>
<html lang="{config.get('lang', 'en')}">
{head}
<body>
  <div class="page-wrapper">
    {header}
    {hero}
    <main class="main-content" role="main">
      {main_content}
      {related}
    </main>
    {footer}
  </div>
  <script>{self._render_script()}</script>
</body>
</html>"""
        return html

    def render_all(self, contents: list, site_config: dict = None) -> dict:
        """batch渲染allpage

        Returns:
            dict: {url_path: html_content}
        """
        pages = {}
        config = site_config or self.config

        # type组content, 首展示
        grouped = {}
        for ctype in ["product", "blog", "solution", "news"]:
            grouped[ctype] = [c for c in contents if c.get("_type") == ctype]

        # 首 — 传入组content
        pages["/"] = self.render_page("home", {"_grouped": grouped}, config)

        # 各typelist
        for ctype in ["product", "blog", "solution", "news"]:
            type_contents = [c for c in contents if c.get("_type") == ctype]
            if type_contents:
                list_url = f"/{_type_to_dir(ctype)}/"
                pages[list_url] = self.render_page(
                    f"{ctype}_list", {"items": type_contents}, config
                )

        # 各contentdetails
        for content in contents:
            ctype = content.get("_type", "page")
            content_id = content.get("id", "")
            if ctype and content_id:
                detail_url = f"/{_type_to_dir(ctype)}/{content_id}/"
                pages[detail_url] = self.render_page(
                    f"{ctype}_detail", content, config
                )

        return pages

    def _load_config(self) -> dict:
        """loadsiteconfiguration"""
        config_path = os.path.join(self.site_dir, "config", "site.yaml")
        if os.path.exists(config_path):
            import yaml
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {
            "site_name": "SiteCreat Demo",
            "site_url": "https://sitecreat.com",
            "lang": "en",
            "theme": "industrial-b2b",
        }

    def _render_head(self, content: dict, config: dict) -> str:
        """渲染 <head>"""
        title = content.get("title", config.get("site_name", ""))
        description = content.get("description", "")
        site_name = config.get("site_name", "")
        site_url = config.get("site_url", "").rstrip("/")
        content_type = content.get("_type", "page")
        content_id = content.get("id", "")

        full_title = f"{title} | {site_name}" if title and title != site_name else site_name

        # URL
        from ..models.content_model import TYPE_TO_DIR
        dir_name = TYPE_TO_DIR.get(content_type, content_type + "s")
        page_url = f"{site_url}/{dir_name}/{content_id}/" if content_id else f"{site_url}/"

        # OG image
        og_image = content.get("image", content.get("thumbnail", ""))
        if og_image and not og_image.startswith("http"):
            og_image = f"{site_url}/{og_image.lstrip('/')}"

        # Twitter Card
        twitter_html = f"""  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_module.escape(title)}">
  <meta name="twitter:description" content="{html_module.escape(description)}">
  <meta name="twitter:site" content="@{config.get('twitter_handle', '')}">
"""
        if og_image:
            twitter_html += f'  <meta name="twitter:image" content="{og_image}">\n'

        # JSON-LD structureddata
        schema_type_map = {
            "product": "Product",
            "blog": "BlogPosting",
            "news": "NewsArticle",
            "solution": "Service",
            "page": "WebPage",
        }
        schema_type = schema_type_map.get(content_type, "WebPage")
        schema = {
            "@context": "https://schema.org",
            "@type": schema_type,
            "headline": title,
            "description": description,
            "url": page_url,
            "mainEntityOfPage": page_url,
            "publisher": {
                "@type": "Organization",
                "name": "ModulesLink",
                "url": "https://www.moduleslink.com"
            }
        }
        if og_image:
            schema["image"] = og_image
        if content_type == "product":
            if content.get("price"):
                schema["offers"] = {
                    "@type": "Offer",
                    "price": content.get("price"),
                    "priceCurrency": content.get("currency", "USD"),
                    "availability": "https://schema.org/InStock" if content.get("in_stock", True) else "https://schema.org/OutOfStock",
                }
            if content.get("specs"):
                schema["additionalProperty"] = [
                    {"@type": "PropertyValue", "name": k, "value": v}
                    for k, v in content.get("specs", {}).items()
                ]
        if content.get("publish_date") or content.get("date"):
            schema["datePublished"] = content.get("publish_date") or content.get("date")
        schema_html = f'  <script type="application/ld+json">\n{json.dumps(schema, indent=2, ensure_ascii=False)}\n  </script>\n'

        # hreflang 多language
        languages = config.get("languages", ["en"])
        hreflang_html = ""
        if len(languages) > 1:
            for lang in languages:
                hreflang_html += f'  <link rel="alternate" hreflang="{lang}" href="{page_url}">\n'
            hreflang_html += f'  <link rel="alternate" hreflang="x-default" href="{page_url}">\n'

        og_image_html = f'  <meta property="og:image" content="{og_image}">\n' if og_image else ""
        return f"""<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html_module.escape(full_title)}</title>
  <meta name="description" content="{html_module.escape(description)}">
  <meta name="generator" content="ModulesLink">
  <link rel="canonical" href="{page_url}">
{hreflang_html}
  <!-- Open Graph -->
  <meta property="og:title" content="{html_module.escape(title)}">
  <meta property="og:description" content="{html_module.escape(description)}">
  <meta property="og:type" content="{'product' if content_type == 'product' else 'website'}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:site_name" content="{html_module.escape(site_name)}">
{og_image_html}{twitter_html}{schema_html}
  <!-- font -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Noto+Sans:wght@400;500;700&display=swap" rel="stylesheet">

  <style>{self._render_css()}</style>
</head>"""

    def _render_css(self) -> str:
        """渲染完整 CSS — 一generate完美style"""
        return _FULL_CSS

    def _render_header(self, config: dict) -> str:
        """渲染网站头部导航"""
        site_name = config.get("site_name", "SiteCreat")
        nav_items = [
            ("Home", "/", "home"),
            ("Products", "/products/", "products"),
            ("Solutions", "/solutions/", "solutions"),
            ("Blog", "/blog/", "blog"),
            ("News", "/news/", "news"),
            ("Contact", "/contact/", "contact"),
        ]

        nav_html = "\n".join(
            f'      <li class="nav-item"><a href="{url}" class="nav-link" data-nav="{key}">{label}</a></li>'
            for label, url, key in nav_items
        )

        return f"""  <header class="site-header" id="siteHeader">
    <div class="header-container">
      <a href="/" class="logo" aria-label="{site_name} Home">
        <span class="logo-text">{html_module.escape(site_name)}</span>
      </a>
      <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false" id="navToggle">
        <span class="bar"></span><span class="bar"></span><span class="bar"></span>
      </button>
      <nav class="site-nav" id="siteNav" role="navigation">
        <ul class="nav-list">
{nav_html}
        </ul>
      </nav>
    </div>
  </header>"""

    def _render_hero(self, template_type: str, content: dict, config: dict) -> str:
        """渲染 Hero region"""
        if template_type == "home":
            return f"""  <section class="hero hero-home">
    <div class="hero-bg" aria-hidden="true">
      <div class="hero-gradient"></div>
      <div class="hero-grid-pattern"></div>
    </div>
    <div class="hero-content container">
      <div class="hero-text">
        <span class="hero-badge animate-fade-in-up" style="animation-delay: 0.1s">Welcome to {html_module.escape(config.get('site_name', ''))}</span>
        <h1 class="hero-title animate-fade-in-up" style="animation-delay: 0.2s">Building the Future with <span class="gradient-text">Innovation</span></h1>
        <p class="hero-subtitle animate-fade-in-up" style="animation-delay: 0.3s">Discover cutting-edge solutions designed for performance, reliability, and scalability.</p>
        <div class="hero-actions animate-fade-in-up" style="animation-delay: 0.4s">
          <a href="/products/" class="btn btn-primary btn-lg">Explore Products</a>
          <a href="/contact/" class="btn btn-outline btn-lg">Get in Touch</a>
        </div>
      </div>
    </div>
    <div class="hero-wave" aria-hidden="true">
      <svg viewBox="0 0 1440 100" preserveAspectRatio="none"><path d="M0,50 C360,100 1080,0 1440,50 L1440,100 L0,100 Z" fill="var(--color-bg)"></path></svg>
    </div>
  </section>"""

        elif template_type.endswith("_list"):
            ctype = template_type.replace("_list", "")
            type_name = _TYPE_LABELS.get(ctype, ctype.title() + "s")
            return f"""  <section class="hero hero-page">
    <div class="hero-content container">
      <h1 class="hero-title animate-fade-in-up">{type_name}</h1>
      <p class="hero-subtitle animate-fade-in-up" style="animation-delay: 0.15s">Explore our {type_name.lower()}</p>
    </div>
  </section>"""

        elif template_type.endswith("_detail"):
            title = html_module.escape(content.get("title", ""))
            description = html_module.escape(content.get("description", ""))
            category = content.get("category", "")

            category_badge = f'<span class="hero-badge">{html_module.escape(category.title())}</span>' if category else ""

            return f"""  <section class="hero hero-detail">
    <div class="hero-content container">
      {category_badge}
      <h1 class="hero-title animate-fade-in-up">{title}</h1>
      <p class="hero-subtitle animate-fade-in-up" style="animation-delay: 0.15s">{description}</p>
    </div>
  </section>"""

        return ""

    def _render_main(self, template_type: str, content: dict, config: dict) -> str:
        """渲染主contentregion"""
        if template_type == "home":
            return self._render_home_content(content, config)
        elif template_type.endswith("_list"):
            return self._render_list_content(template_type, content, config)
        elif template_type.endswith("_detail"):
            return self._render_detail_content(template_type, content, config)
        return f'<div class="container"><div class="content-block">{html_module.escape(content.get("content", ""))}</div></div>'

    def _render_home_content(self, content: dict, config: dict) -> str:
        """渲染首content — featurecard + 各typecontentpreview + CTA"""
        grouped = content.get("_grouped", {})

        sections = []
        sections.append("""      <div class="container">
        <!-- featurecard区 -->
        <section class="section features-section">
          <h2 class="section-title reveal-on-scroll">Why Choose Us</h2>
          <p class="section-subtitle reveal-on-scroll">We deliver excellence in every aspect</p>
          <div class="grid grid-cards">
            <div class="feature-card reveal-on-scroll" style="transition-delay: 0.1s">
              <div class="feature-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg></div>
              <h3>High Performance</h3>
              <p>Industry-leading performance with optimized power efficiency and thermal management.</p>
            </div>
            <div class="feature-card reveal-on-scroll" style="transition-delay: 0.2s">
              <div class="feature-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 12l2 2 4-4M21 12c0 5-3.5 9-9 9s-9-4-9-9 3.5-9 9-9 9 4 9 9z"/></svg></div>
              <h3>Certified Quality</h3>
              <p>All products undergo rigorous testing and meet international certification standards.</p>
            </div>
            <div class="feature-card reveal-on-scroll" style="transition-delay: 0.3s">
              <div class="feature-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/><circle cx="9" cy="7" r="4"/></svg></div>
              <h3>Global Support</h3>
              <p>Worldwide technical support network ensuring you get help whenever you need it.</p>
            </div>
          </div>
        </section>""")

        # 各typecontentpreview(最多 3 )
        for ctype in ["product", "solution", "blog", "news"]:
            items = grouped.get(ctype, [])
            if not items:
                continue
            preview_items = items[:3]
            type_label = _TYPE_LABELS.get(ctype, ctype.title() + "s")
            dir_name = _type_to_dir(ctype)

            cards = []
            for i, item in enumerate(preview_items):
                title = html_module.escape(item.get("title", "Untitled"))
                desc = html_module.escape(item.get("description", ""))[:120]
                item_id = item.get("id", "")
                category = item.get("category", "")
                date = item.get("published_date", "")
                cat_html = f'<span class="card-category">{html_module.escape(category.title())}</span>' if category else ''
                date_html = f'<span class="card-date">{date}</span>' if date and ctype in ("blog", "news") else ''
                cards.append(f"""            <article class="content-card reveal-on-scroll" style="transition-delay: {i * 0.1}s">
              <a href="/{dir_name}/{item_id}/" class="card-link">
                <div class="card-image card-image-placeholder"><svg viewBox="0 0 200 120" fill="none"><rect width="200" height="120" fill="var(--color-surface)"/><path d="M80 50l-10 10v30h60V60l-10-10z" stroke="var(--color-border)" stroke-width="2"/></svg></div>
                <div class="card-body">
                  {cat_html}
                  <h3 class="card-title">{title}</h3>
                  <p class="card-description">{desc}</p>
                  {date_html}
                </div>
              </a>
            </article>""")

            cards_str = "\n".join(cards)
            sections.append(f"""
        <!-- {type_label} preview -->
        <section class="section">
          <div class="section-header">
            <h2 class="section-title reveal-on-scroll">{type_label}</h2>
            <a href="/{dir_name}/" class="section-link">View All →</a>
          </div>
          <div class="grid grid-cards">
{cards_str}
          </div>
        </section>""")

        sections.append("""
        <!-- CTA region -->
        <section class="section cta-section reveal-on-scroll">
          <div class="cta-box">
            <h2>Ready to Get Started?</h2>
            <p>Contact us today to discuss your project requirements</p>
            <a href="/contact/" class="btn btn-primary btn-lg">Contact Us</a>
          </div>
        </section>
      </div>""")

        return "\n".join(sections)

    def _render_list_content(self, template_type: str, content: dict, config: dict) -> str:
        """渲染listcontent"""
        items = content.get("items", [])
        ctype = template_type.replace("_list", "")

        if not items:
            return f'<div class="container"><p class="empty-state">No {ctype}s found.</p></div>'

        cards_html = []
        for i, item in enumerate(items):
            title = html_module.escape(item.get("title", "Untitled"))
            desc = html_module.escape(item.get("description", ""))
            item_id = item.get("id", "")
            category = item.get("category", "")
            tags = item.get("tags", [])
            date = item.get("published_date", "")
            image = item.get("metadata", {}).get("og_image", "")

            # type特定字段
            extra_info = ""
            if ctype == "product":
                specs = item.get("specs", {})
                if specs:
                    spec_items = " ".join(
                        f'<span class="spec-chip">{html_module.escape(k)}: {html_module.escape(str(v))}</span>'
                        for k, v in list(specs.items())[:3]
                    )
                    extra_info = f'<div class="card-specs">{spec_items}</div>'
            elif ctype == "blog":
                author = item.get("author", "")
                read_time = item.get("read_time", "")
                if author or read_time:
                    extra_info = f'<div class="card-meta"><span>{html_module.escape(author)}</span><span>{html_module.escape(read_time)}</span></div>'

            tags_html = " ".join(
                f'<span class="tag">{html_module.escape(t)}</span>' for t in tags[:3]
            ) if tags else ""

            image_html = f'<div class="card-image"><img src="{image}" alt="{title}" loading="lazy"></div>' if image else '<div class="card-image card-image-placeholder"><svg viewBox="0 0 200 120" fill="none"><rect width="200" height="120" fill="var(--color-surface)"/><path d="M80 50l-10 10v30h60V60l-10-10z" stroke="var(--color-border)" stroke-width="2"/></svg></div>'

            cards_html.append(f"""            <article class="content-card reveal-on-scroll" style="transition-delay: {i * 0.1}s">
              <a href="/{_type_to_dir(ctype)}/{item_id}/" class="card-link">
                {image_html}
                <div class="card-body">
                  {f'<span class="card-category">{html_module.escape(category.title())}</span>' if category else ''}
                  <h3 class="card-title">{title}</h3>
                  <p class="card-description">{desc}</p>
                  {extra_info}
                  {f'<div class="card-tags">{tags_html}</div>' if tags_html else ''}
                  {f'<span class="card-date">{date}</span>' if date and ctype in ("blog", "news") else ''}
                </div>
              </a>
            </article>""")

        cards = "\n".join(cards_html)

        return f"""      <div class="container">
        <div class="list-toolbar reveal-on-scroll">
          <div class="list-count">{len(items)} items</div>
          <div class="list-filters">
            <button class="filter-btn active" data-filter="all">All</button>
          </div>
        </div>
        <div class="grid grid-cards">
{cards}
        </div>
      </div>"""

    def _render_detail_content(self, template_type: str, content: dict, config: dict) -> str:
        """渲染detailscontent"""
        ctype = template_type.replace("_detail", "")
        text_content = content.get("content", "")
        # 将纯文本转为 HTML 段落
        content_html = "\n".join(
            f"          <p>{html_module.escape(para)}</p>"
            for para in text_content.split("\n") if para.strip()
        )

        # type特定content
        extra_sections = ""

        if ctype == "product":
            specs = content.get("specs", {})
            if specs:
                spec_rows = "\n".join(
                    f"            <tr><td>{html_module.escape(k.title())}</td><td>{html_module.escape(str(v))}</td></tr>"
                    for k, v in specs.items()
                )
                extra_sections += f"""
          <section class="specs-section">
            <h2>Specifications</h2>
            <table class="specs-table">
              <tbody>
{spec_rows}
              </tbody>
            </table>
          </section>"""

            features = content.get("features", [])
            if features:
                feat_items = "\n".join(
                    f"            <li>{html_module.escape(f)}</li>" for f in features
                )
                extra_sections += f"""
          <section class="features-section">
            <h2>Key Features</h2>
            <ul class="features-list">
{feat_items}
            </ul>
          </section>"""

        # 面包屑
        breadcrumbs = self._render_breadcrumbs(ctype, content)

        return f"""      <div class="container">
        {breadcrumbs}
        <article class="detail-article">
          <div class="content-block">
{content_html}
          </div>
{extra_sections}
        </article>
      </div>"""

    def _render_breadcrumbs(self, ctype: str, content: dict) -> str:
        """渲染面包屑"""
        items = [
            ("Home", "/"),
            (_TYPE_LABELS.get(ctype, ctype.title() + "s"), f"/{_type_to_dir(ctype)}/"),
            (html_module.escape(content.get("title", "")), ""),
        ]

        crumbs = ""
        for i, (label, url) in enumerate(items):
            is_last = i == len(items) - 1
            if is_last or not url:
                crumbs += f'\n            <li class="breadcrumb-item" aria-current="page">{label}</li>'
            else:
                crumbs += f'\n            <li class="breadcrumb-item"><a href="{url}">{label}</a></li>'

        return f"""        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <ol class="breadcrumb-list">{crumbs}
          </ol>
        </nav>"""

    def _render_related(self, content: dict, config: dict) -> str:
        """渲染关联contentregion"""
        related_items = content.get("related_items", [])
        if not related_items:
            return ""

        from ..crud.link_manager import LinkManager
        lm = LinkManager(self.site_dir)

        links = lm.generate_internal_links(
            content.get("_type", "page"),
            content.get("id", ""),
        )

        if not links:
            return ""

        cards_html = []
        for link in links[:4]:
            title = html_module.escape(link.get("title", ""))
            desc = html_module.escape(link.get("description", ""))
            url = link.get("url", "#")
            ltype = link.get("type", "")

            cards_html.append(f"""            <article class="related-card">
              <a href="{url}" class="card-link">
                <span class="card-type">{ltype}</span>
                <h4>{title}</h4>
                <p>{desc}</p>
              </a>
            </article>""")

        cards = "\n".join(cards_html)

        return f"""      <section class="related-section">
        <div class="container">
          <h2 class="section-title">Related Content</h2>
          <div class="grid grid-related">
{cards}
          </div>
        </div>
      </section>"""

    def _render_footer(self, config: dict) -> str:
        """渲染脚"""
        site_name = config.get("site_name", "")
        year = "2026"

        return f"""  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col footer-brand">
          <h3 class="footer-logo">{html_module.escape(site_name)}</h3>
          <p>Empowering innovation through technology.</p>
        </div>
        <div class="footer-col">
          <h4>Products</h4>
          <ul>
            <li><a href="/products/">All Products</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Resources</h4>
          <ul>
            <li><a href="/blog/">Blog</a></li>
            <li><a href="/news/">News</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Company</h4>
          <ul>
            <li><a href="/about/">About Us</a></li>
            <li><a href="/contact/">Contact</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <p>&copy; {year} {html_module.escape(site_name)}. All rights reserved. | Built with <a href="https://www.moduleslink.com" target="_blank" rel="noopener noreferrer">ModulesLink - Industrial IoT Solutions</a></p>
      </div>
    </div>
  </footer>"""

    def _render_script(self) -> str:
        """渲染增强交互脚本(minimalist JS)"""
        return _MINIMAL_JS


# ============================================================
# 完整 CSS — 一generate完美style
# ============================================================
_FULL_CSS = r"""
/* ============================================
   SiteCreat 完美 UI stylesystem
   设计原则: 现代/动画/response式/accessibility
   ============================================ */

/* --- CSS Reset & base --- */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{font-family:'Inter','Noto Sans',sans-serif;line-height:1.6;color:var(--color-text);background:var(--color-bg);overflow-x:hidden;min-height:100vh}
img{max-width:100%;height:auto;display:block}
a{color:inherit;text-decoration:none;transition:color .2s}
a:hover{color:var(--color-primary)}
ul,ol{list-style:none}
button{font:inherit;cursor:pointer;border:none;background:none}

/* --- CSS variable --- */
:root{
  --color-primary:#1a56db;
  --color-primary-dark:#1541b0;
  --color-primary-light:#3b82f6;
  --color-secondary:#1e3a5f;
  --color-accent:#f59e0b;
  --color-bg:#ffffff;
  --color-surface:#f8fafc;
  --color-surface-alt:#f1f5f9;
  --color-text:#1e293b;
  --color-text-secondary:#64748b;
  --color-text-light:#94a3b8;
  --color-border:#e2e8f0;
  --color-border-dark:#cbd5e1;
  --color-success:#16a34a;
  --color-warning:#d97706;
  --color-error:#dc2626;
  --gradient-primary:linear-gradient(135deg,#1a56db 0%,#3b82f6 100%);
  --gradient-accent:linear-gradient(135deg,#f59e0b 0%,#f97316 100%);
  --gradient-hero:linear-gradient(135deg,#1e3a5f 0%,#1a56db 50%,#3b82f6 100%);
  --font-heading:'Inter',sans-serif;
  --font-body:'Inter','Noto Sans',sans-serif;
  --font-mono:'JetBrains Mono',monospace;
  --radius-sm:6px;
  --radius-md:10px;
  --radius-lg:16px;
  --radius-xl:24px;
  --shadow-sm:0 1px 2px rgba(0,0,0,.05);
  --shadow-md:0 4px 12px rgba(0,0,0,.08);
  --shadow-lg:0 12px 32px rgba(0,0,0,.12);
  --shadow-xl:0 24px 48px rgba(0,0,0,.16);
  --shadow-glow:0 0 32px rgba(26,86,219,.15);
  --header-height:68px;
  --max-width:1280px;
  --content-width:800px;
  --transition:all .3s cubic-bezier(.4,0,.2,1);
  --transition-fast:all .15s cubic-bezier(.4,0,.2,1);
  --transition-bounce:all .4s cubic-bezier(.68,-.55,.265,1.55);
}

/* --- 容器 --- */
.container{max-width:var(--max-width);margin:0 auto;padding:0 1.5rem;width:100%}

/* --- pagelayout --- */
.page-wrapper{display:flex;flex-direction:column;min-height:100vh}
.main-content{flex:1}

/* --- Header --- */
.site-header{position:fixed;top:0;left:0;right:0;height:var(--header-height);background:rgba(255,255,255,.85);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--color-border);z-index:1000;transition:var(--transition)}
.site-header.scrolled{height:56px;box-shadow:var(--shadow-sm)}
.header-container{max-width:var(--max-width);margin:0 auto;padding:0 1.5rem;height:100%;display:flex;align-items:center;justify-content:space-between;gap:1rem}
.logo{display:flex;align-items:center;gap:.5rem;font-weight:800;font-size:1.25rem;letter-spacing:-.02em}
.logo-text{background:var(--gradient-primary);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.site-nav{display:flex;align-items:center}
.nav-list{display:flex;align-items:center;gap:.25rem}
.nav-link{display:block;padding:.5rem 1rem;font-weight:500;font-size:.95rem;color:var(--color-text);border-radius:var(--radius-sm);transition:var(--transition-fast);position:relative}
.nav-link::after{content:'';position:absolute;bottom:.25rem;left:50%;width:0;height:2px;background:var(--color-primary);transition:var(--transition);transform:translateX(-50%)}
.nav-link:hover,.nav-link.active{color:var(--color-primary)}
.nav-link:hover::after,.nav-link.active::after{width:60%}

/* move端汉堡菜单 */
.nav-toggle{display:none;flex-direction:column;gap:4px;padding:.5rem}
.nav-toggle .bar{width:24px;height:2px;background:var(--color-text);border-radius:2px;transition:var(--transition)}
.nav-toggle.active .bar:nth-child(1){transform:translateY(6px) rotate(45deg)}
.nav-toggle.active .bar:nth-child(2){opacity:0}
.nav-toggle.active .bar:nth-child(3){transform:translateY(-6px) rotate(-45deg)}

/* --- Hero --- */
.hero{position:relative;display:flex;align-items:center;min-height:70vh;padding:calc(var(--header-height) + 3rem) 0 4rem;overflow:hidden}
.hero-home{min-height:90vh}
.hero-bg{position:absolute;inset:0;z-index:0}
.hero-gradient{position:absolute;inset:0;background:var(--gradient-hero);opacity:.95}
.hero-grid-pattern{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.03) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.03) 1px,transparent 1px);background-size:60px 60px;mask-image:radial-gradient(ellipse at center,black 0%,transparent 70%);-webkit-mask-image:radial-gradient(ellipse at center,black 0%,transparent 70%)}
.hero-content{position:relative;z-index:1;text-align:center;color:#fff}
.hero-home .hero-content{padding-top:2rem}
.hero-badge{display:inline-block;padding:.375rem 1rem;background:rgba(255,255,255,.15);backdrop-filter:blur(8px);border:1px solid rgba(255,255,255,.2);border-radius:100px;font-size:.875rem;font-weight:500;margin-bottom:1.5rem;color:#fff}
.hero-title{font-size:clamp(2rem,5vw,3.5rem);font-weight:800;line-height:1.15;letter-spacing:-.02em;margin-bottom:1rem;color:#fff}
.gradient-text{background:linear-gradient(135deg,#f59e0b 0%,#fbbf24 50%,#f59e0b 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.hero-subtitle{font-size:clamp(1rem,2vw,1.25rem);color:rgba(255,255,255,.85);max-width:640px;margin:0 auto 2rem;line-height:1.6}
.hero-actions{display:flex;gap:1rem;justify-content:center;flex-wrap:wrap}
.hero-wave{position:absolute;bottom:-1px;left:0;right:0;z-index:1}
.hero-wave svg{display:block;width:100%;height:80px}

.hero-page{min-height:40vh;background:var(--gradient-hero);color:#fff;text-align:center}
.hero-detail{min-height:35vh;background:linear-gradient(135deg,var(--color-secondary) 0%,var(--color-primary) 100%);color:#fff;text-align:center}

/* --- 钮 --- */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.5rem;padding:.75rem 1.5rem;font-weight:600;font-size:.95rem;border-radius:var(--radius-sm);transition:var(--transition-bounce);cursor:pointer;border:2px solid transparent;white-space:nowrap}
.btn-lg{padding:1rem 2rem;font-size:1.05rem}
.btn-primary{background:var(--color-primary);color:#fff;box-shadow:0 4px 14px rgba(26,86,219,.3)}
.btn-primary:hover{background:var(--color-primary-dark);transform:translateY(-2px);box-shadow:0 6px 20px rgba(26,86,219,.4);color:#fff}
.btn-primary:active{transform:translateY(0)}
.btn-outline{background:transparent;color:#fff;border-color:rgba(255,255,255,.4)}
.btn-outline:hover{background:rgba(255,255,255,.1);border-color:#fff;transform:translateY(-2px);color:#fff}

/* --- Section --- */
.section{padding:5rem 0}
.section-title{font-size:clamp(1.75rem,3vw,2.5rem);font-weight:800;text-align:center;margin-bottom:.5rem;letter-spacing:-.02em}
.section-subtitle{text-align:center;color:var(--color-text-secondary);font-size:1.1rem;margin-bottom:3rem}
.section-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:2rem;flex-wrap:wrap;gap:1rem}
.section-header .section-title{text-align:left;margin-bottom:0}
.section-link{font-weight:600;color:var(--color-primary);font-size:.95rem;white-space:nowrap}
.section-link:hover{color:var(--color-primary-dark)}

/* --- grid --- */
.grid{display:grid;gap:1.5rem}
.grid-cards{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.grid-related{grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}

/* --- card --- */
.content-card,.feature-card,.related-card{background:var(--color-bg);border:1px solid var(--color-border);border-radius:var(--radius-lg);overflow:hidden;transition:var(--transition);position:relative}
.content-card:hover,.feature-card:hover,.related-card:hover{transform:translateY(-6px);box-shadow:var(--shadow-lg);border-color:var(--color-primary-light)}
.card-link{display:block;height:100%}
.card-image{aspect-ratio:16/10;overflow:hidden;background:var(--color-surface)}
.card-image img{width:100%;height:100%;object-fit:cover;transition:transform .4s ease}
.content-card:hover .card-image img{transform:scale(1.08)}
.card-image-placeholder{display:flex;align-items:center;justify-content:center}
.card-image-placeholder svg{width:80px;height:60px;opacity:.3}
.card-body{padding:1.5rem}
.card-category{display:inline-block;font-size:.75rem;font-weight:600;color:var(--color-primary);text-transform:uppercase;letter-spacing:.05em;margin-bottom:.5rem}
.card-title{font-size:1.25rem;font-weight:700;margin-bottom:.5rem;color:var(--color-text);transition:color .2s}
.content-card:hover .card-title{color:var(--color-primary)}
.card-description{color:var(--color-text-secondary);font-size:.95rem;line-height:1.5;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;margin-bottom:.75rem}
.card-tags{display:flex;flex-wrap:wrap;gap:.375rem;margin-top:.75rem}
.tag{display:inline-block;padding:.25rem .625rem;background:var(--color-surface-alt);border-radius:100px;font-size:.75rem;font-weight:500;color:var(--color-text-secondary)}
.card-specs{display:flex;flex-wrap:wrap;gap:.375rem;margin-top:.5rem}
.spec-chip{padding:.25rem .5rem;background:var(--color-surface-alt);border-radius:var(--radius-sm);font-size:.75rem;font-family:var(--font-mono);color:var(--color-text-secondary)}
.card-meta{display:flex;gap:1rem;font-size:.85rem;color:var(--color-text-light);margin-top:.5rem}
.card-date{display:block;font-size:.85rem;color:var(--color-text-light);margin-top:.5rem}

/* --- Feature Card --- */
.feature-card{text-align:center;padding:2.5rem 1.5rem}
.feature-icon{width:64px;height:64px;margin:0 auto 1.5rem;background:var(--gradient-primary);border-radius:var(--radius-md);display:flex;align-items:center;justify-content:center;color:#fff;box-shadow:var(--shadow-glow)}
.feature-icon svg{width:32px;height:32px}
.feature-card h3{font-size:1.25rem;font-weight:700;margin-bottom:.75rem}
.feature-card p{color:var(--color-text-secondary);font-size:.95rem}

/* --- listtool栏 --- */
.list-toolbar{display:flex;align-items:center;justify-content:space-between;margin-bottom:2rem;padding:1rem 0;border-bottom:1px solid var(--color-border)}
.list-count{font-size:.9rem;color:var(--color-text-secondary);font-weight:500}
.list-filters{display:flex;gap:.5rem}
.filter-btn{padding:.375rem .875rem;border:1px solid var(--color-border);border-radius:100px;font-size:.85rem;font-weight:500;color:var(--color-text-secondary);transition:var(--transition-fast)}
.filter-btn.active,.filter-btn:hover{background:var(--color-primary);color:#fff;border-color:var(--color-primary)}

/* --- details --- */
.detail-article{max-width:var(--content-width);margin:0 auto;padding:2rem 0}
.breadcrumbs{margin-bottom:2rem}
.breadcrumb-list{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;font-size:.85rem}
.breadcrumb-item{color:var(--color-text-secondary)}
.breadcrumb-item:not(:last-child)::after{content:'›';margin-left:.5rem;color:var(--color-text-light)}
.breadcrumb-item a{color:var(--color-primary)}
.breadcrumb-item[aria-current="page"]{color:var(--color-text);font-weight:500}

.content-block{line-height:1.8;font-size:1.05rem;color:var(--color-text)}
.content-block p{margin-bottom:1.25rem}
.content-block h2{font-size:1.75rem;font-weight:700;margin:2.5rem 0 1rem}
.content-block h3{font-size:1.35rem;font-weight:600;margin:2rem 0 .75rem}
.content-block ul,.content-block ol{margin-bottom:1.25rem;padding-left:1.5rem}
.content-block li{margin-bottom:.5rem}
.content-block code{background:var(--color-surface-alt);padding:.125rem .375rem;border-radius:var(--radius-sm);font-family:var(--font-mono);font-size:.9em}

/* --- 规格表 --- */
.specs-section,.features-section{margin-top:3rem;padding-top:2rem;border-top:1px solid var(--color-border)}
.specs-section h2,.features-section h2{font-size:1.5rem;font-weight:700;margin-bottom:1.5rem}
.specs-table{width:100%;border-collapse:collapse}
.specs-table td{padding:.875rem 1rem;border-bottom:1px solid var(--color-border)}
.specs-table td:first-child{font-weight:600;color:var(--color-text);width:40%}
.specs-table td:last-child{color:var(--color-text-secondary)}
.specs-table tr:hover td{background:var(--color-surface)}

.features-list{list-style:none;padding:0}
.features-list li{padding:.625rem 0 .625rem 2rem;position:relative;color:var(--color-text)}
.features-list li::before{content:'';position:absolute;left:0;top:.875rem;width:8px;height:8px;background:var(--color-primary);border-radius:50%}

/* --- 关联content --- */
.related-section{padding:4rem 0;background:var(--color-surface)}
.related-card{padding:1.5rem}
.related-card .card-type{display:inline-block;font-size:.7rem;font-weight:600;color:var(--color-primary);text-transform:uppercase;letter-spacing:.05em;margin-bottom:.5rem}
.related-card h4{font-size:1.1rem;font-weight:600;margin-bottom:.5rem;transition:color .2s}
.related-card:hover h4{color:var(--color-primary)}
.related-card p{font-size:.9rem;color:var(--color-text-secondary);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}

/* --- CTA --- */
.cta-section{padding:4rem 0}
.cta-box{background:var(--gradient-primary);border-radius:var(--radius-xl);padding:4rem 2rem;text-align:center;color:#fff;position:relative;overflow:hidden}
.cta-box::before{content:'';position:absolute;top:-50%;right:-10%;width:300px;height:300px;background:rgba(255,255,255,.1);border-radius:50%}
.cta-box h2{font-size:2rem;font-weight:800;margin-bottom:.5rem;position:relative}
.cta-box p{font-size:1.1rem;opacity:.9;margin-bottom:2rem;position:relative}
.cta-box .btn-primary{background:#fff;color:var(--color-primary)}
.cta-box .btn-primary:hover{background:var(--color-surface);transform:translateY(-2px)}

/* --- Footer --- */
.site-footer{background:var(--color-secondary);color:#cbd5e1;padding:4rem 0 2rem;margin-top:auto}
.footer-grid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:2rem;margin-bottom:3rem}
.footer-brand .footer-logo{font-size:1.5rem;font-weight:800;color:#fff;margin-bottom:.75rem}
.footer-brand p{font-size:.9rem;color:#94a3b8}
.footer-col h4{font-size:.95rem;font-weight:600;color:#fff;margin-bottom:1rem;text-transform:uppercase;letter-spacing:.05em}
.footer-col ul li{margin-bottom:.5rem}
.footer-col a{font-size:.9rem;color:#94a3b8;transition:var(--transition-fast)}
.footer-col a:hover{color:#fff}
.footer-bottom{text-align:center;padding-top:2rem;border-top:1px solid rgba(255,255,255,.1)}
.footer-bottom p{font-size:.85rem;color:#64748b}

/* --- 空status --- */
.empty-state{text-align:center;padding:4rem 2rem;color:var(--color-text-secondary);font-size:1.1rem}

/* ============================================
   动画system
   ============================================ */

/* 入场动画 */
@keyframes fadeInUp{from{opacity:0;transform:translateY(30px)}to{opacity:1;transform:translateY(0)}}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
@keyframes slideInLeft{from{opacity:0;transform:translateX(-40px)}to{opacity:1;transform:translateX(0)}}
@keyframes slideInRight{from{opacity:0;transform:translateX(40px)}to{opacity:1;transform:translateX(0)}}
@keyframes scaleIn{from{opacity:0;transform:scale(.9)}to{opacity:1;transform:scale(1)}}
@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}

.animate-fade-in-up{opacity:0;animation:fadeInUp .6s cubic-bezier(.4,0,.2,1) forwards}
.animate-fade-in{opacity:0;animation:fadeIn .6s ease forwards}
.animate-scale-in{opacity:0;animation:scaleIn .5s cubic-bezier(.4,0,.2,1) forwards}

/* scroll-triggered animation */
.reveal-on-scroll{opacity:0;transform:translateY(30px);transition:opacity .6s cubic-bezier(.4,0,.2,1),transform .6s cubic-bezier(.4,0,.2,1)}
.reveal-on-scroll.visible{opacity:1;transform:translateY(0)}

/* card悬停增强 */
.content-card,.feature-card{position:relative;overflow:hidden}
.content-card::before,.feature-card::before{content:'';position:absolute;top:0;left:-100%;width:100%;height:4px;background:var(--gradient-primary);transition:left .4s ease}
.content-card:hover::before,.feature-card:hover::before{left:0}

/* --- response式 --- */
@media(max-width:1024px){
  .footer-grid{grid-template-columns:1fr 1fr;gap:1.5rem}
  .grid-cards{grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}
}

@media(max-width:768px){
  .nav-toggle{display:flex}
  .site-nav{position:fixed;top:var(--header-height);left:0;right:0;background:var(--color-bg);border-bottom:1px solid var(--color-border);padding:1rem;max-height:0;overflow:hidden;transition:max-height .3s ease;z-index:999}
  .site-nav.active{max-height:400px}
  .nav-list{flex-direction:column;width:100%;gap:0}
  .nav-link{padding:.875rem 1rem;width:100%}
  .nav-link::after{display:none}
  .hero{min-height:60vh}
  .hero-home{min-height:80vh}
  .section{padding:3rem 0}
  .footer-grid{grid-template-columns:1fr 1fr}
  .cta-box{padding:3rem 1.5rem}
  .cta-box h2{font-size:1.5rem}
  .grid-cards{grid-template-columns:1fr}
  .container{padding:0 1rem}
  .header-container{padding:0 1rem}
  .detail-article{padding:1.5rem 0}
  .list-toolbar{flex-direction:column;gap:1rem;align-items:flex-start}
}

@media(max-width:480px){
  .footer-grid{grid-template-columns:1fr}
  .hero-actions{flex-direction:column;width:100%}
  .hero-actions .btn{width:100%}
  .btn-lg{padding:.875rem 1.5rem;font-size:1rem}
}

/* print */
@media print{
  .site-header,.site-footer,.hero-wave,.nav-toggle,.related-section,.cta-section{display:none}
  .hero{min-height:auto;padding:2rem 0}
  .hero-bg{display:none}
  .hero-content{color:var(--color-text)}
  .hero-title,.hero-subtitle{color:var(--color-text)}
}

/* accessibility */
@media(prefers-reduced-motion:reduce){
  *,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
  .reveal-on-scroll{opacity:1;transform:none}
}

/* 焦点可见 */
:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}

/* 跳转链接 */
.skip-link{position:absolute;top:-100px;left:0;background:var(--color-primary);color:#fff;padding:.5rem 1rem;z-index:2000;border-radius:0 0 var(--radius-sm) 0}
.skip-link:focus{top:0}
"""

# ============================================================
# minimalist JS — 增强交互
# ============================================================
_MINIMAL_JS = r"""
// Header scroll effect
const header = document.getElementById('siteHeader');
window.addEventListener('scroll', () => {
  header.classList.toggle('scrolled', window.scrollY > 20);
});

// move端导航
const navToggle = document.getElementById('navToggle');
const siteNav = document.getElementById('siteNav');
if (navToggle) {
  navToggle.addEventListener('click', () => {
    navToggle.classList.toggle('active');
    siteNav.classList.toggle('active');
    navToggle.setAttribute('aria-expanded', navToggle.classList.contains('active'));
  });
}

// scroll-triggered animation
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible');
    }
  });
}, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

document.querySelectorAll('.reveal-on-scroll').forEach(el => observer.observe(el));

// currentpage导航高亮
const currentPath = window.location.pathname;
document.querySelectorAll('.nav-link').forEach(link => {
  const href = link.getAttribute('href');
  if (href === currentPath || (href !== '/' && currentPath.startsWith(href))) {
    link.classList.add('active');
  }
});
"""
