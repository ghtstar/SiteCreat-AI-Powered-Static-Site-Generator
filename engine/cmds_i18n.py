"""engine/cmds_i18n.py — i18n command group (Internationalization Management)

Plan commands 466-481 (16 subcommands)
Actual integration: LanguageRegistry / Translator / CulturalAdapter / HreflangGenerator / RTLHandler / FontManager
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, ensure_dir, load_yaml, site_path
from .i18n.cultural_adapter import CulturalAdapter
from .i18n.font_manager import FontManager
from .i18n.language_registry import LanguageRegistry
from .i18n.rtl_handler import RTLHandler
from .i18n.translator import Translator
from .seo.hreflang_generator import HreflangGenerator


# ----------------------------------------
# Path helpers
# ----------------------------------------

def _i18n_dir(ctx) -> Path:
    d = site_path(ctx.site) / "i18n"
    ensure_dir(d)
    return d


def _config_path(ctx) -> Path:
    return _i18n_dir(ctx) / "config.yaml"


def _load_config(ctx) -> dict:
    return load_yaml(_config_path(ctx)) or {"enabled": [], "source_lang": "zh", "base_url": "https://www.moduleslink.com"}


def _save_config(ctx, cfg: dict) -> None:
    dump_yaml(cfg, _config_path(ctx))


def _translations_dir(ctx, lang: str) -> Path:
    d = _i18n_dir(ctx) / "translations" / lang
    ensure_dir(d)
    return d


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "i18n", "Internationalization Management")

    # ----------------------------------------
# list - List all languages and status
# ----------------------------------------
    @group.command(name="list", help="List all languages and status")
    @click.option("--enabled", is_flag=True, help="List enabled languages only")
    @click.pass_obj
    def list_(ctx, enabled):
        require_site(ctx)
        cfg = _load_config(ctx)
        registry = LanguageRegistry()
        enabled_langs = set(cfg.get("enabled", []))
        languages = []
        for code, info in registry.list_languages().items():
            is_enabled = code in enabled_langs
            if enabled and not is_enabled:
                continue
            languages.append({
                "code": code,
                "name": info["name"],
                "native": info["native"],
                "direction": info["direction"],
                "locale": info["locale"],
                "currency": info["currency"],
                "enabled": is_enabled,
            })
        emit(ctx, {
            "total": len(languages),
            "enabled_count": len(enabled_langs),
            "source_lang": cfg.get("source_lang", "zh"),
            "languages": languages,
        })

    # ----------------------------------------
# enable - Enable languages
# ----------------------------------------
    @group.command(name="enable", help="Enable languages")
    @click.argument("langs", nargs=-1, required=True)
    @click.pass_obj
    def enable(ctx, langs):
        require_site(ctx)
        registry = LanguageRegistry()
        cfg = _load_config(ctx)
        enabled_list = list(cfg.get("enabled", []))
        added = []
        invalid = []
        for lang in langs:
            if not registry.validate_code(lang):
                invalid.append(lang)
                continue
            if lang not in enabled_list:
                enabled_list.append(lang)
                added.append(lang)
            # Create translation directory
            _translations_dir(ctx, lang)
        cfg["enabled"] = enabled_list
        cfg["updated_at"] = datetime.now().isoformat(timespec="seconds")
        _save_config(ctx, cfg)
        emit(ctx, {
            "status": "enabled",
            "added": added,
            "already_enabled": [l for l in langs if l in enabled_list and l not in added],
            "invalid": invalid,
            "enabled_total": len(enabled_list),
        })

    # ----------------------------------------
# disable - Disable languages
# ----------------------------------------
    @group.command(name="disable", help="Disable languages")
    @click.argument("langs", nargs=-1, required=True)
    @click.pass_obj
    def disable(ctx, langs):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_list = list(cfg.get("enabled", []))
        removed = []
        for lang in langs:
            if lang in enabled_list:
                enabled_list.remove(lang)
                removed.append(lang)
        cfg["enabled"] = enabled_list
        cfg["updated_at"] = datetime.now().isoformat(timespec="seconds")
        _save_config(ctx, cfg)
        emit(ctx, {
            "status": "disabled",
            "removed": removed,
            "not_enabled": [l for l in langs if l not in removed],
            "enabled_total": len(enabled_list),
        })

    # ----------------------------------------
# expand - Expand languages
# ----------------------------------------
    @group.command(name="expand", help="Expand languages (by priority/region/all)")
    @click.option("--to", "to_n", type=int, help="Extend to N languages")
    @click.option("--region", default=None, help="Batch enable by region")
    @click.option("--all", "all_", is_flag=True, help="Enable all registered languages")
    @click.pass_obj
    def expand(ctx, to_n, region, all_):
        require_site(ctx)
        registry = LanguageRegistry()
        cfg = _load_config(ctx)
        enabled_list = list(cfg.get("enabled", []))

        # Priority order
        priority = ["en", "zh", "ja", "ko", "de", "fr", "es", "ar", "ru", "pt", "it"]
        if region:
            candidates = registry.list_by_region(region)
        elif all_:
            candidates = list(registry.LANGUAGES.keys())
        elif to_n:
            candidates = priority[:to_n]
        else:
            candidates = priority

        added = []
        for lang in candidates:
            if lang not in enabled_list and registry.validate_code(lang):
                enabled_list.append(lang)
                _translations_dir(ctx, lang)
                added.append(lang)

        cfg["enabled"] = enabled_list
        cfg["updated_at"] = datetime.now().isoformat(timespec="seconds")
        _save_config(ctx, cfg)
        emit(ctx, {
            "status": "expanded",
            "added": added,
            "strategy": "all" if all_ else ("region" if region else ("to" if to_n else "priority")),
            "region": region,
            "enabled_total": len(enabled_list),
        })

    # ----------------------------------------
# translate - Translate content
# ----------------------------------------
    @group.command(name="translate", help="Translate content")
    @click.option("--lang", default=None, help="Translate specific language")
    @click.option("--all", "all_", is_flag=True, help="Translate all enabled languages")
    @click.option("--glossary", is_flag=True, help="Glossary operations")
    @click.option("--update", is_flag=True, help="Update glossary")
    @click.pass_obj
    def translate(ctx, lang, all_, glossary, update):
        require_site(ctx)
        cfg = _load_config(ctx)
        source_lang = cfg.get("source_lang", "zh")
        enabled_langs = cfg.get("enabled", [])
        translator = Translator(ctx.site)

        # Glossary mode
        if glossary:
            if update:
                # Scan potential terms from content
                from .content.content_manager import ContentManager
                cm = ContentManager(ctx.site)
                terms_found = {}
                for ct in ("product", "blog", "solution"):
                    r = cm.list(ct, page_size=200)
                    for item in r["items"]:
                        title = item.get("title", "")
                        if title and len(title) < 30:
                            terms_found[title] = {"en": f"[EN]{title}"}
                for term, trans in terms_found.items():
                    translator.add_term(term, trans)
                emit(ctx, {
                    "status": "glossary_updated",
                    "terms_added": len(terms_found),
                    "total_terms": len(translator.list_terms()),
                })
            else:
                # List glossary
                terms = translator.list_terms()
                emit(ctx, {"status": "glossary_list", "total": len(terms), "terms": terms})
            return

        # Target languages for translation
        if all_:
            target_langs = [l for l in enabled_langs if l != source_lang]
        elif lang:
            target_langs = [lang]
        else:
            emit(ctx, {"error": "Please specify --lang or --all"})
            return

        # Load content and translate
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        total_translated = 0
        per_lang = {}
        for target_lang in target_langs:
            lang_count = 0
            translations = {}
            for ct in ("product", "blog", "solution", "news", "page"):
                r = cm.list(ct, page_size=500)
                for item in r["items"]:
                    title = item.get("title", "")
                    desc = item.get("description", "")
                    if title:
                        tr = translator.translate(title, source_lang, target_lang)
                        translations[f"{ct}.{item.get('id', '')}.title"] = tr["target"]
                        lang_count += 1
                    if desc:
                        tr = translator.translate(desc, source_lang, target_lang)
                        translations[f"{ct}.{item.get('id', '')}.description"] = tr["target"]
                        lang_count += 1
            # Save translations
            dump_yaml(translations, _translations_dir(ctx, target_lang) / "content.yaml")
            per_lang[target_lang] = lang_count
            total_translated += lang_count

        emit(ctx, {
            "status": "translated",
            "source_lang": source_lang,
            "target_langs": target_langs,
            "total_segments": total_translated,
            "per_lang": per_lang,
        })

    # ----------------------------------------
# quality - Translation quality check
# ----------------------------------------
    @group.command(name="quality", help="Translation quality check")
    @click.option("--lang", default=None)
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def quality(ctx, lang, all_):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_langs = cfg.get("enabled", [])
        target_langs = enabled_langs if all_ else ([lang] if lang else enabled_langs)
        registry = LanguageRegistry()
        results = {}
        for tl in target_langs:
            trans_path = _translations_dir(ctx, tl) / "content.yaml"
            issues = []
            stats = {"segments": 0, "empty": 0, "placeholder": 0, "avg_length": 0}
            if trans_path.exists():
                data = load_yaml(trans_path) or {}
                lengths = []
                for key, val in data.items():
                    stats["segments"] += 1
                    if not val:
                        stats["empty"] += 1
                        issues.append({"key": key, "issue": "empty"})
                    elif val.startswith("[") and "]" in val:
                        stats["placeholder"] += 1
                        issues.append({"key": key, "issue": "placeholder"})
                    else:
                        lengths.append(len(val))
                stats["avg_length"] = round(sum(lengths) / len(lengths), 1) if lengths else 0
            else:
                issues.append({"issue": "no_translation_file"})
            # RTL validation
            if registry.is_rtl(tl):
                stats["direction"] = "rtl"
            results[tl] = {
                "stats": stats,
                "issues_count": len(issues),
                "issues_preview": issues[:5],
                "quality_score": max(0, 100 - len(issues) * 5 - stats["empty"] * 2),
            }
        emit(ctx, {"results": results, "checked_langs": target_langs})

    # ----------------------------------------
# cultural - Cultural appropriateness check
# ----------------------------------------
    @group.command(name="cultural", help="Cultural appropriateness check")
    @click.option("--check", is_flag=True, help="Perform check")
    @click.option("--lang", default=None)
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def cultural(ctx, check, lang, all_):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_langs = cfg.get("enabled", [])
        target_langs = enabled_langs if all_ else ([lang] if lang else enabled_langs)
        adapter = CulturalAdapter()
        results = {}
        for tl in target_langs:
            region_map = {"zh": "china", "ja": "east_asia", "ko": "east_asia", "ar": "middle_east", "hi": "india", "en": "west"}
            region = region_map.get(tl, "west")
            # Check color safety
            color_checks = {}
            for color in ["red", "white", "green", "yellow", "black", "blue"]:
                color_checks[color] = adapter.check_color_safety(color, region)
            # Check holidays
            holiday = adapter.get_active_holiday(region)
            results[tl] = {
                "region": region,
                "direction": "rtl" if adapter.registry.is_rtl(tl) else "ltr",
                "safe_colors": [c for c, v in color_checks.items() if v["safe"]],
                "unsafe_colors": [c for c, v in color_checks.items() if not v["safe"]],
                "color_details": color_checks,
                "active_holiday": holiday,
                "currency": adapter.registry.get_currency(tl),
                "date_format": adapter.FORMATS["date"].get(tl, "%Y-%m-%d"),
            }
        emit(ctx, {"status": "checked" if check else "listed", "results": results})

    # ----------------------------------------
# seo - Multilingual SEO
# ----------------------------------------
    @group.command(name="seo", help="Multilingual SEO")
    @click.option("--update", is_flag=True, help="Update hreflang/sitemap")
    @click.pass_obj
    def seo(ctx, update):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_langs = cfg.get("enabled", [])
        source_lang = cfg.get("source_lang", "zh")
        base_url = cfg.get("base_url", "https://www.moduleslink.com").rstrip("/")
        gen = HreflangGenerator()

        # Collect all URLs
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        url_lang_map = {}
        urls_per_lang = {}
        for ct in ("product", "blog", "page", "solution", "news"):
            r = cm.list(ct, page_size=10000)
            for item in r["items"]:
                slug = item.get("slug", "")
                path = f"/{slug}" if ct == "product" else f"/{ct}/{slug}"
                # One URL per language
                lang_url = {}
                for lang in enabled_langs or [source_lang]:
                    if lang == source_lang:
                        lang_url[lang] = path
                    else:
                        lang_url[lang] = f"/{lang}{path}"
                url_lang_map[path] = lang_url

        # Generate hreflang tags
        hreflang_data = []
        for path, lang_url in url_lang_map.items():
            tags = gen.generate(path, lang_url, include_x_default=True, base_url=base_url)
            hreflang_data.append({"path": path, "tags": tags, "html": gen.generate_html(tags)})

        if update:
            # Write hreflang file
            out_path = site_path(ctx.site) / "output" / "hreflang.yaml"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            dump_yaml(hreflang_data, out_path)
            # Generate multilingual sitemap
            sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
            sitemap_xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
            sitemap_xml += '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            for entry in hreflang_data:
                sitemap_xml += f"  <url>\n    <loc>{base_url}{entry['path']}</loc>\n"
                for tag in entry["tags"]:
                    sitemap_xml += f'    <xhtml:link rel="alternate" hreflang="{tag["hreflang"]}" href="{tag["href"]}"/>\n'
                sitemap_xml += "  </url>\n"
            sitemap_xml += "</urlset>\n"
            sitemap_path = site_path(ctx.site) / "output" / "sitemap-i18n.xml"
            sitemap_path.write_text(sitemap_xml, encoding="utf-8")

        emit(ctx, {
            "status": "updated" if update else "preview",
            "total_urls": len(hreflang_data),
            "langs": enabled_langs or [source_lang],
            "output_path": str(site_path(ctx.site) / "output" / "hreflang.yaml") if update else None,
            "sitemap_path": str(site_path(ctx.site) / "output" / "sitemap-i18n.xml") if update else None,
            "sample": hreflang_data[:3],
        })

    # ----------------------------------------
# report - Multilingual status report
# ----------------------------------------
    @group.command(name="report", help="Multilingual status report")
    @click.pass_obj
    def report(ctx):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_langs = cfg.get("enabled", [])
        source_lang = cfg.get("source_lang", "zh")
        registry = LanguageRegistry()
        rtl = RTLHandler()
        font_mgr = FontManager()

        report_data = {
            "site": ctx.site,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "source_lang": source_lang,
            "total_enabled": len(enabled_langs),
            "base_url": cfg.get("base_url", "https://www.moduleslink.com"),
            "languages": [],
        }
        for lang in enabled_langs:
            info = registry.get_language(lang)
            trans_path = _translations_dir(ctx, lang) / "content.yaml"
            trans_count = 0
            if trans_path.exists():
                data = load_yaml(trans_path) or {}
                trans_count = len(data)
            report_data["languages"].append({
                "code": lang,
                "name": info["name"],
                "direction": info["direction"],
                "rtl": rtl.is_rtl(lang),
                "font_stack": font_mgr.get_font_stack(lang),
                "translations": trans_count,
                "currency": info.get("currency"),
                "locale": info.get("locale"),
            })
        # Save report
        report_path = _i18n_dir(ctx) / "report.yaml"
        dump_yaml(report_data, report_path)
        emit(ctx, report_data)

    # ----------------------------------------
# verify - Verify translation completeness
# ----------------------------------------
    @group.command(name="verify", help="Verify translation completeness")
    @click.pass_obj
    def verify(ctx):
        require_site(ctx)
        cfg = _load_config(ctx)
        enabled_langs = cfg.get("enabled", [])
        source_lang = cfg.get("source_lang", "zh")

        # Get source content count
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        source_count = 0
        for ct in ("product", "blog", "solution", "news", "page"):
            r = cm.list(ct, page_size=10000)
            source_count += len(r["items"])

        results = []
        for lang in enabled_langs:
            if lang == source_lang:
                continue
            trans_path = _translations_dir(ctx, lang) / "content.yaml"
            trans_count = 0
            missing = source_count - trans_count
            if trans_path.exists():
                data = load_yaml(trans_path) or {}
                trans_count = len(data) // 2  # title + description
                missing = max(0, source_count - trans_count)
            results.append({
                "lang": lang,
                "source_segments": source_count,
                "translated": trans_count,
                "missing": missing,
                "completeness_percent": round(trans_count / source_count * 100, 1) if source_count else 0,
                "status": "complete" if missing == 0 else ("partial" if trans_count > 0 else "missing"),
            })
        emit(ctx, {
            "source_lang": source_lang,
            "source_segments": source_count,
            "results": results,
            "all_complete": all(r["status"] == "complete" for r in results) if results else False,
        })

    # ----------------------------------------
# export-translations - Export translation files
# ----------------------------------------
    @group.command(name="export-translations", help="Export translation files")
    @click.option("--lang", required=True)
    @click.option("--format", "fmt", type=click.Choice(["yaml", "json", "po"]), default="yaml")
    @click.pass_obj
    def export_translations(ctx, lang, fmt):
        require_site(ctx)
        trans_path = _translations_dir(ctx, lang) / "content.yaml"
        data = load_yaml(trans_path) or {}
        export_dir = _i18n_dir(ctx) / "exports"
        ensure_dir(export_dir)
        if fmt == "yaml":
            out = export_dir / f"{lang}.yaml"
            dump_yaml(data, out)
        elif fmt == "json":
            out = export_dir / f"{lang}.json"
            out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        elif fmt == "po":
            out = export_dir / f"{lang}.po"
            lines = ['msgid ""', 'msgstr ""', '"Content-Type: text/plain; charset=UTF-8\\n"', '"Language: %s\\n"' % lang, ""]
            for key, val in data.items():
                lines.append(f'msgid "{key}"')
                lines.append(f'msgstr "{val}"')
                lines.append("")
            out.write_text("\n".join(lines), encoding="utf-8")
        emit(ctx, {
            "status": "exported",
            "lang": lang,
            "format": fmt,
            "path": str(out),
            "entries": len(data),
        })

    # ----------------------------------------
# import-translations - Import translation corrections
# ----------------------------------------
    @group.command(name="import-translations", help="Import translation corrections")
    @click.option("--lang", required=True)
    @click.option("--file", "file", required=True, type=click.Path(exists=True))
    @click.pass_obj
    def import_translations(ctx, lang, file):
        require_site(ctx)
        src_path = Path(file)
        if src_path.suffix in (".yaml", ".yml"):
            new_data = load_yaml(src_path) or {}
        elif src_path.suffix == ".json":
            new_data = json.loads(src_path.read_text(encoding="utf-8"))
        else:
            emit(ctx, {"error": "Only yaml/json supported"})
            return
        trans_path = _translations_dir(ctx, lang) / "content.yaml"
        existing = load_yaml(trans_path) or {}
        # Merge: new translations overwrite old ones
        merged = {**existing, **new_data}
        dump_yaml(merged, trans_path)
        emit(ctx, {
            "status": "imported",
            "lang": lang,
            "source_file": str(src_path),
            "imported": len(new_data),
            "total": len(merged),
            "overwritten": len(set(new_data.keys()) & set(existing.keys())),
        })
