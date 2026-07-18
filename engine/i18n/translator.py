"""engine/i18n/translator.py — translationmanage

Translator — 多languagetranslation + glossary + 上下文translation + translation记忆库
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, ensure_dir, load_yaml, site_path


class Translator:
    """translationmanage器"""

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.i18n_dir = ensure_dir(self.site_dir / "i18n")
        self.glossary = self._load_glossary()
        self.memory = self._load_memory()

    # ----------------------------------------
    # translation
    # ----------------------------------------

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: str | None = None,
        use_ai: bool = True,
    ) -> dict:
        """translation文本"""
        # checktranslation记忆
        mem_key = f"{source_lang}:{target_lang}:{hash(text)}"
        if mem_key in self.memory:
            return {
                "source": text,
                "target": self.memory[mem_key],
                "source_lang": source_lang,
                "target_lang": target_lang,
                "method": "memory",
            }

        # applyglossary
        processed = self._apply_glossary(text, target_lang)

        # translation(placeholder)
        if use_ai:
            translated = f"[{target_lang}] {processed}"
        else:
            translated = f"[{target_lang.upper()}-MOCK] {processed}"

        # save记忆库
        self.memory[mem_key] = translated
        self._save_memory()

        return {
            "source": text,
            "target": translated,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "method": "ai" if use_ai else "mock",
            "context": context,
        }

    def translate_batch(
        self,
        texts: list[str],
        source_lang: str,
        target_langs: list[str],
    ) -> dict:
        """batchtranslation"""
        results = {}
        for target_lang in target_langs:
            results[target_lang] = []
            for text in texts:
                result = self.translate(text, source_lang, target_lang)
                results[target_lang].append(result)
        return {
            "source_lang": source_lang,
            "target_langs": target_langs,
            "count": len(texts),
            "translations": results,
        }

    def translate_file(
        self,
        file_path: str,
        source_lang: str,
        target_langs: list[str],
    ) -> dict:
        """translationfile"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        content = path.read_text(encoding="utf-8")
        data = load_yaml(path) or {}

        translated = {}
        for lang in target_langs:
            translated_data = {}
            for key, value in data.items():
                if isinstance(value, str):
                    result = self.translate(value, source_lang, lang)
                    translated_data[key] = result["target"]
                else:
                    translated_data[key] = value
            translated[lang] = translated_data

            # savetranslationfile
            out_path = self.i18n_dir / f"{path.stem}.{lang}.yaml"
            dump_yaml(translated_data, out_path)

        return {"file": file_path, "translated": list(translated.keys())}

    # ----------------------------------------
    # glossary
    # ----------------------------------------

    def add_term(self, term: str, translations: dict[str, str]) -> dict:
        """add术语"""
        self.glossary[term] = translations
        self._save_glossary()
        return {"term": term, "translations": translations}

    def list_terms(self) -> dict:
        return self.glossary

    def export_terms(self, lang: str) -> dict:
        """export指定language的术语"""
        return {term: trans.get(lang, "") for term, trans in self.glossary.items()}

    # ----------------------------------------
    # translation记忆库
    # ----------------------------------------

    def search_memory(self, query: str) -> list:
        """searchtranslation记忆"""
        results = []
        for key, value in self.memory.items():
            src, tgt, h = key.split(":", 2)
            if query.lower() in value.lower():
                results.append({"source_lang": src, "target_lang": tgt, "value": value})
        return results

    def clear_memory(self) -> dict:
        """清空translation记忆"""
        count = len(self.memory)
        self.memory = {}
        self._save_memory()
        return {"cleared": count}

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _apply_glossary(self, text: str, target_lang: str) -> str:
        """applyglossary"""
        result = text
        for term, translations in self.glossary.items():
            if target_lang in translations:
                result = result.replace(term, translations[target_lang])
        return result

    def _load_glossary(self) -> dict:
        path = self.i18n_dir / "glossary.yaml"
        return load_yaml(path) or {}

    def _save_glossary(self) -> None:
        dump_yaml(self.glossary, self.i18n_dir / "glossary.yaml")

    def _load_memory(self) -> dict:
        path = self.i18n_dir / "memory.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {}

    def _save_memory(self) -> None:
        path = self.i18n_dir / "memory.json"
        path.write_text(json.dumps(self.memory, ensure_ascii=False, indent=2), encoding="utf-8")
