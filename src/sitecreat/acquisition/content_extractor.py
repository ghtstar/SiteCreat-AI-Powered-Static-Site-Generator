"""网contentextract器

从 HTML extract title, description, 正文, 图片, 链接等structuredcontent. 
auto剥离导航, 脚, 侧边栏等非核心contentregion. 
"""

import re
from html.parser import HTMLParser
from typing import Optional
from urllib.parse import urljoin, urlparse


class ContentExtractor:
    """HTML contentextract器"""

    # 非核心contentregion标签(class/id include这些keywords的element会被剥离)
    NOISE_PATTERNS = re.compile(
        r"(?:nav|header|footer|sidebar|menu|breadcrumb|cookie|banner|"
        r"social|share|comment|related|advertisement|ads|popup|modal|"
        r"search|language|switcher|skip-link|assistive)",
        re.IGNORECASE,
    )

    # 核心contentregion标签
    CONTENT_PATTERNS = re.compile(
        r"(?:main|content|article|post|entry|body|detail|page-content|"
        r"product-detail|blog-post|news-content)",
        re.IGNORECASE,
    )

    def extract(self, html: str, source_url: str = "") -> dict:
        """从 HTML extractstructuredcontent

        Args:
            html: HTML source码
            source_url: page URL(于parse相对链接)

        Returns:
            dict: {
                title, description, content,
                images, links, meta
            }
        """
        result = {
            "title": "",
            "description": "",
            "content": "",
            "images": [],
            "links": [],
            "meta": {},
        }

        if not html or not html.strip():
            return result

        # extract title
        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if title_match:
            result["title"] = self._clean_text(title_match.group(1))

        # extract meta description
        desc_match = re.search(
            r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\'](.*?)["\']',
            html, re.IGNORECASE,
        )
        if desc_match:
            result["description"] = self._clean_text(desc_match.group(1))
        else:
            # try反向attributeorder
            desc_match = re.search(
                r'<meta[^>]+content=["\'](.*?)["\'][^>]+(?:name|property)=["\'](?:description|og:description)["\']',
                html, re.IGNORECASE,
            )
            if desc_match:
                result["description"] = self._clean_text(desc_match.group(1))

        # extract meta keywords
        kw_match = re.search(
            r'<meta[^>]+name=["\']keywords["\'][^>]+content=["\'](.*?)["\']',
            html, re.IGNORECASE,
        )
        if kw_match:
            result["meta"]["keywords"] = [k.strip() for k in kw_match.group(1).split(",") if k.strip()]

        # extract Schema.org type
        schema_types = re.findall(
            r'"@type"\s*:\s*"(.*?)"',
            html,
        )
        if schema_types:
            result["meta"]["schema_types"] = schema_types

        # extract og:image
        og_image_match = re.search(
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](.*?)["\']',
            html, re.IGNORECASE,
        )
        if og_image_match:
            result["meta"]["og_image"] = og_image_match.group(1)

        # extract正文content
        result["content"] = self._extract_main_content(html)

        # extract图片
        result["images"] = self._extract_images(html, source_url)

        # extract链接
        result["links"] = self._extract_links(html, source_url)

        return result

    def _extract_main_content(self, html: str) -> str:
        """extract正文content, 剥离导航, 脚等噪音"""
        # remove script 和 style
        cleaned = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r"<style[^>]*>.*?</style>", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r"<noscript[^>]*>.*?</noscript>", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r"<!--.*?-->", "", cleaned, flags=re.DOTALL)

        # tryextract核心contentregion
        # priority级: <main> > <article> > [role=main] > .content/#content > <body>
        content_blocks = []

        # try <main> 标签
        main_match = re.search(r"<main[^>]*>(.*?)</main>", cleaned, re.IGNORECASE | re.DOTALL)
        if main_match:
            content_blocks.append(main_match.group(1))

        # try <article> 标签
        if not content_blocks:
            article_matches = re.findall(r"<article[^>]*>(.*?)</article>", cleaned, re.IGNORECASE | re.DOTALL)
            content_blocks.extend(article_matches)

        # try id/class include content 的 div
        if not content_blocks:
            content_divs = re.findall(
                r'<div[^>]*(?:id|class)=["\'][^"\']*(?:content|main|article|post|entry)[^"\']*["\'][^>]*>(.*?)</div>',
                cleaned, re.IGNORECASE | re.DOTALL,
            )
            # 取最长的content块
            if content_divs:
                content_divs.sort(key=len, reverse=True)
                content_blocks.append(content_divs[0])

        # 回退 <body>
        if not content_blocks:
            body_match = re.search(r"<body[^>]*>(.*?)</body>", cleaned, re.IGNORECASE | re.DOTALL)
            if body_match:
                content_blocks.append(body_match.group(1))

        # mergecontent块
        full_content = "\n".join(content_blocks) if content_blocks else cleaned

        # remove噪音element(nav, header, footer 等)
        for tag in ["nav", "header", "footer", "aside", "form"]:
            full_content = re.sub(f"<{tag}[^>]*>.*?</{tag}>", "", full_content, flags=re.IGNORECASE | re.DOTALL)

        # remove class/id include噪音keywords的 div
        full_content = re.sub(
            r'<div[^>]*(?:class|id)=["\'][^"\']*(?:nav|header|footer|sidebar|menu|breadcrumb|cookie|banner|social|share|comment|related|advertisement|ads)[^"\']*["\'][^>]*>.*?</div>',
            "", full_content, flags=re.IGNORECASE | re.DOTALL,
        )

        # extract文本
        text = self._html_to_text(full_content)
        return text.strip()

    def _html_to_text(self, html: str) -> str:
        """将 HTML 转换为纯文本, keep段落结构"""
        # 段落标签转换为换行
        text = re.sub(r"<(p|div|br|h[1-6]|li|tr)[^>]*>", "\n", html, re.IGNORECASE)
        text = re.sub(r"</(p|div|h[1-6]|li|tr)>", "\n", text, re.IGNORECASE)

        # removeall HTML 标签
        text = re.sub(r"<[^>]+>", "", text)

        # 解码 HTML 实体
        entities = {
            "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">",
            "&quot;": '"', "&#39;": "'", "&apos;": "'",
            "&copy;": "©", "&reg;": "®", "&trade;": "™",
            "&hellip;": "...", "&mdash;": "—", "&ndash;": "–",
        }
        for entity, char in entities.items():
            text = text.replace(entity, char)

        # 字实体
        text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), text)
        text = re.sub(r"&#x([0-9a-fA-F]+);", lambda m: chr(int(m.group(1), 16)), text)

        # clean多余空白
        lines = [line.strip() for line in text.split("\n")]
        lines = [line for line in lines if line]
        return "\n".join(lines)

    def _extract_images(self, html: str, source_url: str) -> list:
        """extractall图片"""
        images = []
        img_pattern = re.compile(
            r'<img[^>]+src=["\'](.*?)["\'][^>]*(?:alt=["\'](.*?)["\'])?',
            re.IGNORECASE,
        )
        # alsoprocess alt  src 前面的情况
        img_pattern2 = re.compile(
            r'<img[^>]+alt=["\'](.*?)["\'][^>]*src=["\'](.*?)["\']',
            re.IGNORECASE,
        )

        seen = set()

        for match in img_pattern.finditer(html):
            src = match.group(1)
            alt = match.group(2) or ""
            if src and src not in seen and not src.startswith("data:"):
                full_url = urljoin(source_url, src) if source_url else src
                images.append({"src": full_url, "alt": alt})
                seen.add(src)

        for match in img_pattern2.finditer(html):
            alt = match.group(1) or ""
            src = match.group(2)
            if src and src not in seen and not src.startswith("data:"):
                full_url = urljoin(source_url, src) if source_url else src
                images.append({"src": full_url, "alt": alt})
                seen.add(src)

        return images

    def _extract_links(self, html: str, source_url: str) -> list:
        """extractall链接"""
        links = []
        link_pattern = re.compile(
            r'<a[^>]+href=["\'](.*?)["\'][^>]*(?:title=["\'](.*?)["\'])?[^>]*>(.*?)</a>',
            re.IGNORECASE | re.DOTALL,
        )

        seen = set()
        for match in link_pattern.finditer(html):
            href = match.group(1)
            title = match.group(2) or ""
            text = self._clean_text(match.group(3))

            if href and href not in seen and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                full_url = urljoin(source_url, href) if source_url else href
                parsed = urlparse(full_url)
                is_internal = parsed.netloc == urlparse(source_url).netloc if source_url else True

                links.append({
                    "url": full_url,
                    "text": text,
                    "title": title,
                    "internal": is_internal,
                })
                seen.add(href)

        return links

    def _clean_text(self, text: str) -> str:
        """clean文本"""
        if not text:
            return ""
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
