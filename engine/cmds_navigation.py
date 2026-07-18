"""engine/cmds_navigation.py — navigation command group (Smart Navigation)

Smart navigation logic: language switching, product relations, user journey, 404 recommendations
"""

from __future__ import annotations

import click

from .cmds_base import emit, make_group, require_site
from .navigation.smart_router import SmartRouter


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "navigation", "Smart Navigation Management")

    @group.command(name="404-generate", help="Generate 404 pages")
    @click.option("--lang", multiple=True, help="Target languages (can specify multiple)")
    @click.pass_obj
    def generate_404(ctx, lang):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        languages = list(lang) if lang else None
        result = sr.save_404_pages(languages)
        emit(ctx, result)

    @group.command(name="404-preview", help="Preview 404 page")
    @click.option("--url", default="/404", help="Simulated 404 URL")
    @click.option("--lang", default="en", help="Language code")
    @click.pass_obj
    def preview_404(ctx, url, lang):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        html = sr.generate_404_page(url, lang)
        emit(ctx, {"url": url, "lang": lang, "html_preview": html[:500] + "..." if len(html) > 500 else html})

    @group.command(name="suggest", help="Get page suggestions")
    @click.option("--url", required=True, help="Current URL")
    @click.option("--limit", default=5, type=int, help="Number of suggestions")
    @click.pass_obj
    def suggest(ctx, url, limit):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        suggestions = sr.get_similar_pages(url, limit)
        emit(ctx, {"url": url, "suggestions": suggestions, "total": len(suggestions)})

    @group.command(name="lang-switch", help="Language switch URL")
    @click.option("--url", required=True, help="Current URL")
    @click.option("--target-lang", "target_lang", required=True, help="Target language")
    @click.pass_obj
    def lang_switch(ctx, url, target_lang):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        new_url = sr.switch_language(url, target_lang)
        emit(ctx, {"current_url": url, "target_lang": target_lang, "new_url": new_url})

    @group.command(name="related-products", help="Get related products")
    @click.option("--slug", required=True, help="Product slug")
    @click.option("--limit", default=3, type=int, help="Number of related items")
    @click.pass_obj
    def related_products(ctx, slug, limit):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        related = sr.get_related_products(slug, limit)
        emit(ctx, {"product": slug, "related": related, "total": len(related)})

    @group.command(name="user-journey", help="Get user journey")
    @click.option("--page", default="/", help="Current page")
    @click.pass_obj
    def user_journey(ctx, page):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        journey = sr.get_user_journey(page)
        emit(ctx, {"current_page": page, "journey": journey})

    @group.command(name="list", help="List all routes")
    @click.pass_obj
    def list_routes(ctx):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        routes = sr.list_routes()
        emit(ctx, {"routes": routes, "total": len(routes)})

    @group.command(name="redirect", help="Form redirect")
    @click.option("--form-type", "form_type", required=True, type=click.Choice(["contact", "inquiry", "subscribe"]))
    @click.option("--success/--failure", default=True, help="Submit success/failure")
    @click.pass_obj
    def redirect(ctx, form_type, success):
        require_site(ctx)
        sr = SmartRouter(ctx.site)
        redirect_url = sr.redirect_form(form_type, success)
        emit(ctx, {"form_type": form_type, "success": success, "redirect_url": redirect_url})