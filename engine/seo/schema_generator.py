"""engine/seo/schema_generator.py — structureddatagenerate器

SchemaGenerator — JSON-LD structureddata(Organization/Product/Article/BreadcrumbList/FAQ)
"""

from __future__ import annotations

from typing import Any


class SchemaGenerator:
    """structureddatagenerate器"""

    # ----------------------------------------
    # Organization
    # ----------------------------------------

    def organization(
        self,
        name: str,
        url: str,
        logo: str | None = None,
        same_as: list[str] | None = None,
        contact_point: dict | None = None,
    ) -> dict:
        """generate Organization schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": name,
            "url": url,
        }
        if logo:
            schema["logo"] = logo
        if same_as:
            schema["sameAs"] = same_as
        if contact_point:
            schema["contactPoint"] = {
                "@type": "ContactPoint",
                **contact_point,
            }
        return schema

    # ----------------------------------------
    # Product
    # ----------------------------------------

    def product(
        self,
        name: str,
        description: str,
        sku: str | None = None,
        brand: str | None = None,
        image: str | None = None,
        offers: dict | None = None,
        rating: dict | None = None,
    ) -> dict:
        """generate Product schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": name,
            "description": description,
        }
        if sku:
            schema["sku"] = sku
        if brand:
            schema["brand"] = {"@type": "Brand", "name": brand}
        if image:
            schema["image"] = image
        if offers:
            schema["offers"] = {
                "@type": "Offer",
                "priceCurrency": offers.get("currency", "USD"),
                "price": offers.get("price", 0),
                "availability": offers.get("availability", "https://schema.org/InStock"),
            }
        if rating:
            schema["aggregateRating"] = {
                "@type": "AggregateRating",
                "ratingValue": rating.get("value", 5),
                "reviewCount": rating.get("count", 1),
            }
        return schema

    # ----------------------------------------
    # Article
    # ----------------------------------------

    def article(
        self,
        headline: str,
        description: str,
        author: str,
        date_published: str,
        image: str | None = None,
        publisher: str | None = None,
    ) -> dict:
        """generate Article schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": headline,
            "description": description,
            "author": {"@type": "Person", "name": author},
            "datePublished": date_published,
        }
        if image:
            schema["image"] = image
        if publisher:
            schema["publisher"] = {
                "@type": "Organization",
                "name": publisher,
            }
        return schema

    # ----------------------------------------
    # BreadcrumbList
    # ----------------------------------------

    def breadcrumb_list(self, items: list[dict]) -> dict:
        """generate BreadcrumbList schema"""
        list_items = []
        for i, item in enumerate(items, 1):
            list_items.append({
                "@type": "ListItem",
                "position": i,
                "name": item.get("name", ""),
                "item": item.get("url", ""),
            })
        return {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": list_items,
        }

    # ----------------------------------------
    # FAQ
    # ----------------------------------------

    def faq_page(self, faqs: list[dict]) -> dict:
        """generate FAQPage schema"""
        entities = []
        for faq in faqs:
            entities.append({
                "@type": "Question",
                "name": faq.get("question", ""),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": faq.get("answer", ""),
                },
            })
        return {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": entities,
        }

    # ----------------------------------------
    # WebSite
    # ----------------------------------------

    def website(
        self,
        name: str,
        url: str,
        potential_action: dict | None = None,
    ) -> dict:
        """generate WebSite schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": name,
            "url": url,
        }
        if potential_action:
            schema["potentialAction"] = {
                "@type": "SearchAction",
                "target": potential_action.get("target", ""),
                "query-input": potential_action.get("query_input", "required name=search_term_string"),
            }
        return schema

    # ----------------------------------------
    # LocalBusiness
    # ----------------------------------------

    def local_business(
        self,
        name: str,
        address: dict,
        geo: dict | None = None,
        telephone: str | None = None,
        opening_hours: list[str] | None = None,
    ) -> dict:
        """generate LocalBusiness schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": name,
            "address": {
                "@type": "PostalAddress",
                **address,
            },
        }
        if geo:
            schema["geo"] = {
                "@type": "GeoCoordinates",
                **geo,
            }
        if telephone:
            schema["telephone"] = telephone
        if opening_hours:
            schema["openingHours"] = opening_hours
        return schema

    # ----------------------------------------
    # 序列化
    # ----------------------------------------

    def to_json_ld(self, schema: dict) -> str:
        """转换为 JSON-LD 字符串"""
        import json
        return json.dumps(schema, ensure_ascii=False, indent=2)

    def to_html_tag(self, schema: dict) -> str:
        """转换为 HTML script 标签"""
        import json
        return f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'

    # ----------------------------------------
    # batchgenerate
    # ----------------------------------------

    def generate_for_page(self, page_type: str, data: dict) -> list:
        """为pagegenerateall适的 schema"""
        schemas = []

        if page_type == "product":
            schemas.append(self.product(**data))
            # add breadcrumb
            if "breadcrumbs" in data:
                schemas.append(self.breadcrumb_list(data["breadcrumbs"]))
        elif page_type == "article":
            schemas.append(self.article(**data))
        elif page_type == "home":
            schemas.append(self.website(**data))
            if "organization" in data:
                schemas.append(self.organization(**data["organization"]))
        elif page_type == "faq":
            schemas.append(self.faq_page(data.get("faqs", [])))

        return schemas
