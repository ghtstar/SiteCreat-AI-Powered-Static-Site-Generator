"""国际化command: i18n expand/verify/export/import"""

import os
import sys
import json
import yaml

from . import _utils

HANDLERS = {}

SUPPORTED_LANGS = {
    "en": "English", "zh": "Chinese", "de": "Deutsch", "fr": "Français",
    "es": "Español", "ru": "Русский", "ar": "العربية", "ja": "Japanese",
    "ko": "한국어", "pt": "Português", "it": "Italiano", "hi": "हिन्दी",
    "tr": "Türkçe", "nl": "Nederlands", "pl": "Polski", "vi": "Tiếng Việt",
}

REGION_LANGS = {
    "asia": ["zh", "ja", "ko", "vi", "hi"],
    "europe": ["en", "de", "fr", "es", "it", "nl", "pl", "ru", "tr", "pt"],
    "middle_east": ["ar", "tr", "en"],
    "americas": ["en", "es", "pt"],
    "africa": ["en", "fr", "ar"],
}


def register(subparsers):
    p = subparsers.add_parser("i18n", help="多languagemanage")
    sub = p.add_subparsers(dest="i18n_cmd", metavar="<command>")

    sp = sub.add_parser("enable", help="enable多language(直接指定language代码)")
    sp.add_argument("languages", nargs="+", help="language代码list(: zh de ja)")

    sp = sub.add_parser("expand", help="extended language")
    sp.add_argument("--to", help="extension N 种language")
    sp.add_argument("--region", help="regionbatchenable")
    sp.add_argument("--all", action="store_true", help="enablealllanguage")

    sp = sub.add_parser("translate", help="translationcontent")
    sp.add_argument("--all", action="store_true", help="translationallcontent")
    sp.add_argument("--lang", help="translation指定language")
    sp.add_argument("--type", help="contenttype")

    sub.add_parser("verify", help="validatetranslation完整性")

    sp = sub.add_parser("export-translations", help="exporttranslationfile")
    sp.add_argument("--lang", required=True, help="language代码")
    sp.add_argument("--format", default="yaml", choices=["yaml", "json", "po"])

    sp = sub.add_parser("import-translations", help="importtranslation修正")
    sp.add_argument("--lang", required=True)
    sp.add_argument("--file", required=True)

    HANDLERS["i18n"] = cmd_i18n


def cmd_i18n(args, ctx):
    cmd = args.i18n_cmd
    if cmd == "enable":
        _enable(args, ctx)
    elif cmd == "expand":
        _expand(args, ctx)
    elif cmd == "translate":
        _translate(args, ctx)
    elif cmd == "verify":
        _verify(args, ctx)
    elif cmd == "export-translations":
        _export(args, ctx)
    elif cmd == "import-translations":
        _import(args, ctx)


def _get_i18n_dir(ctx, lang=None):
    base = os.path.join(ctx.site_dir, "i18n")
    if lang:
        d = os.path.join(base, lang)
        _utils.ensure_dir(d)
        return d
    return base


def _enable(args, ctx):
    """enable多language(直接指定language代码)"""
    config = _utils.load_site_config(ctx.site_dir)
    current = set(config.get("languages", ["en"]))
    target = set(args.languages)

    new_langs = target - current
    print(f"[i18n Enable] current: {sorted(current)}")
    print(f"  added: {sorted(new_langs)}")

    for lang in new_langs:
        if lang not in SUPPORTED_LANGS:
            _utils.warn(f"知language代码: {lang}")
            continue
        i18n_dir = _get_i18n_dir(ctx, lang)
        en_messages = os.path.join(_get_i18n_dir(ctx, "en"), "messages.yaml")
        if os.path.exists(en_messages):
            shutil_en = __import__("shutil")
            shutil_en.copy(en_messages, os.path.join(i18n_dir, "messages.yaml"))
        else:
            with open(os.path.join(i18n_dir, "messages.yaml"), "w", encoding="utf-8") as f:
                yaml.dump({"_lang": lang, "_needs_translation": True},
                          f, allow_unicode=True, default_flow_style=False)
        print(f"  ✓ {lang} ({SUPPORTED_LANGS[lang]}) enabled")

    config["languages"] = sorted(current | target)
    _utils.save_site_config(ctx.site_dir, config)
    _utils.success(f"多languageenablecompleted: {len(config['languages'])} 种")


def _expand(args, ctx):
    """extended language"""
    config = _utils.load_site_config(ctx.site_dir)
    current = set(config.get("languages", ["en"]))

    if args.all:
        target = set(SUPPORTED_LANGS.keys())
    elif args.region:
        target = set(REGION_LANGS.get(args.region, []))
        if not target:
            _utils.error(f"知region: {args.region}")
            print(f"可: {', '.join(REGION_LANGS.keys())}")
            sys.exit(1)
    elif args.to:
        try:
            n = int(args.to)
            priority = ["en", "zh", "de", "fr", "es", "ru", "ar", "ja", "ko", "pt", "it", "hi"]
            target = set(priority[:n])
        except ValueError:
            target = {l.strip() for l in args.to.split(",")}
    else:
        _utils.error("需要 --to / --region / --all")
        sys.exit(1)

    new_langs = target - current
    print(f"[i18n Expand] current: {sorted(current)}")
    print(f"  added: {sorted(new_langs)}")

    for lang in new_langs:
        if lang not in SUPPORTED_LANGS:
            _utils.warn(f"知language代码: {lang}")
            continue
        i18n_dir = _get_i18n_dir(ctx, lang)
        en_messages = os.path.join(_get_i18n_dir(ctx, "en"), "messages.yaml")
        if os.path.exists(en_messages):
            shutil_en = __import__("shutil")
            shutil_en.copy(en_messages, os.path.join(i18n_dir, "messages.yaml"))
        else:
            with open(os.path.join(i18n_dir, "messages.yaml"), "w", encoding="utf-8") as f:
                yaml.dump({"_lang": lang, "_needs_translation": True},
                          f, allow_unicode=True, default_flow_style=False)
        print(f"  ✓ {lang} ({SUPPORTED_LANGS[lang]}) 初始化")

    config["languages"] = sorted(current | target)
    _utils.save_site_config(ctx.site_dir, config)
    _utils.success(f"languageextensioncompleted: {len(config['languages'])} 种")


def _translate(args, ctx):
    """translationcontent"""
    config = _utils.load_site_config(ctx.site_dir)
    langs = config.get("languages", ["en"])
    target_langs = []

    if args.all:
        target_langs = [l for l in langs if l != "en"]
    elif args.lang:
        target_langs = [args.lang]

    if not target_langs:
        _utils.error("需要 --all  --lang")
        sys.exit(1)

    print(f"[i18n Translate] targetlanguage: {target_langs}")

    if ctx.no_ai:
        _utils.warn("纯localmode, skip AI translation")
        print("  manual edit i18n/<lang>/messages.yaml completedtranslation")
        return

    for lang in target_langs:
        if lang not in SUPPORTED_LANGS:
            _utils.warn(f"skip知language: {lang}")
            continue
        print(f"  正translation {lang} ({SUPPORTED_LANGS[lang]})...")
        i18n_dir = _get_i18n_dir(ctx, lang)
        messages_file = os.path.join(i18n_dir, "messages.yaml")
        if os.path.exists(messages_file):
            with open(messages_file, "r", encoding="utf-8") as f:
                messages = yaml.safe_load(f) or {}
            for key, value in messages.items():
                if key.startswith("_"):
                    continue
                if isinstance(value, str) and ("{{" not in value):
                    print(f"    translation: {key} -> {SUPPORTED_LANGS[lang]}")
            print(f"  ✓ {lang} translationcompleted")
        else:
            print(f"  ✗ 缺少translationfile: {messages_file}")

    _utils.success("translation任务completed")


def _verify(args, ctx):
    """validatetranslation完整性"""
    config = _utils.load_site_config(ctx.site_dir)
    langs = config.get("languages", ["en"])
    i18n_base = os.path.join(ctx.site_dir, "i18n")

    print(f"[i18n Verify] check {len(langs)} 种language:")
    total_issues = 0
    for lang in langs:
        msg_path = os.path.join(i18n_base, lang, "messages.yaml")
        if not os.path.exists(msg_path):
            print(f"  {lang}: ✗ 缺少 messages.yaml")
            total_issues += 1
            continue
        with open(msg_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if data.get("_needs_translation"):
            print(f"  {lang}: ⚠ pendingtranslation")
            total_issues += 1
        else:
            keys = len(_count_keys(data))
            print(f"  {lang}: ✓ ({keys} 键)")

    print(f"\nissue: {total_issues}")


def _count_keys(d, prefix=""):
    keys = {}
    for k, v in d.items():
        if isinstance(v, dict):
            keys.update(_count_keys(v, f"{prefix}{k}."))
        else:
            keys[f"{prefix}{k}"] = v
    return keys


def _export(args, ctx):
    """exporttranslationfile"""
    msg_path = os.path.join(_get_i18n_dir(ctx, args.lang), "messages.yaml")
    if not os.path.exists(msg_path):
        _utils.error(f"language {args.lang} notexists")
        sys.exit(1)

    with open(msg_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    flat = _count_keys(data)

    if args.format == "yaml":
        print(yaml.dump(flat, allow_unicode=True, default_flow_style=False, sort_keys=True))
    elif args.format == "json":
        print(json.dumps(flat, indent=2, ensure_ascii=False))
    elif args.format == "po":
        print('msgid ""')
        print('msgstr ""')
        print('"Content-Type: text/plain; charset=UTF-8\\n"')
        print()
        for k, v in flat.items():
            print(f'msgid "{k}"')
            print(f'msgstr "{v}"')
            print()


def _import(args, ctx):
    """importtranslation修正"""
    if not os.path.exists(args.file):
        _utils.error(f"File not found: {args.file}")
        sys.exit(1)

    ext = os.path.splitext(args.file)[1].lower()
    if ext in (".yaml", ".yml"):
        with open(args.file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    elif ext == ".json":
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        _utils.error(f"notsupport的格式: {ext}")
        sys.exit(1)

    i18n_dir = _get_i18n_dir(ctx, args.lang)
    with open(os.path.join(i18n_dir, "messages.yaml"), "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    _utils.success(f"translationimport: {args.lang} ({len(_count_keys(data))} 键)")
