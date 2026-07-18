"""engine/content/smart_deployer.py — AI-Powered Content Deployment Engine

Solution V1.5: SmartDeployer
- 7 input sources: URL/text/Markdown/documentation/image/competitor/video
- --perfect 7-step workflow: Collect→Understand→Plan→Generate→Optimize→Validate→Deploy
- Multi-language auto-translation
- Auto-deploy to site
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_json, dump_yaml, ensure_dir, load_yaml, sha256_str, site_path
from .content_manager import ContentManager


class SmartDeployer:
    """AI-Powered Content Deployment Engine"""

    # Input source types
    SOURCE_TYPES = ["url", "text", "md", "doc", "image", "competitor", "video", "mixed"]

    # --perfect 7-step workflow
    PERFECT_STEPS = [
        "collect",   # 1. Collect raw content
        "understand",   # 2. AI understands content structure and intent
        "plan",   # 3. Plan content layout and fields
        "generate",   # 4. Generate standardized content
        "optimize",   # 5. SEO/readability/compliance optimization
        "validate",   # 6. Content quality validation
        "deploy",   # 7. Deploy to site
    ]

    def __init__(
        self,
        site_name: str,
        debug: bool = False,
        no_ai: bool = False,
        dry_run: bool = False,
    ):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.debug = debug
        self.no_ai = no_ai
        self.dry_run = dry_run
        self.cm = ContentManager(site_name)
        self.deploy_log = ensure_dir(self.site_dir / ".sitecreat" / "smart_deploy")

    # ----------------------------------------
    # Deploy entry point
    # ----------------------------------------

    def deploy(
        self,
        source: str | None = None,
        source_type: str = "text",
        content_type: str = "product",
        perfect: bool = False,
        auto_deploy: bool = False,
        auto_translate: bool = False,
        target_languages: list[str] | None = None,
    ) -> dict:
        """Smart deployment from multiple sources"""
        result = {
            "source": source,
            "source_type": source_type,
            "content_type": content_type,
            "perfect": perfect,
            "auto_deploy": auto_deploy,
            "auto_translate": auto_translate,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "steps": [],
        }

        if perfect:
            # 7-step perfect workflow
            for step_name in self.PERFECT_STEPS:
                step_result = self._run_step(step_name, source, source_type, content_type)
                result["steps"].append({"step": step_name, "status": step_result["status"], "data": step_result})
                if step_result["status"] == "error":
                    result["status"] = "failed"
                    return result
            result["status"] = "perfect_completed"
        else:
            # Simplified process
            collected = self._collect(source, source_type)
            generated = self._generate(collected, content_type)
            if auto_deploy and not self.dry_run:
                created = self.cm.create(content_type, generated)
                result["item_id"] = created.get("id")
            elif not self.dry_run:
                created = self.cm.create(content_type, generated)
                result["item_id"] = created.get("id")
            result["status"] = "completed"

        # Auto-translation
        if auto_translate and target_languages:
            result["translations"] = self._auto_translate(
                result.get("item_id", ""), content_type, target_languages
            )

        # Record log
        self._log_deploy(result)
        return result

    # ----------------------------------------
    # Input source collection
    # ----------------------------------------

    def _collect(self, source: str | None, source_type: str) -> dict:
        """Collect input source"""
        if self.debug or self.no_ai:
            return {
                "source": source,
                "type": source_type,
                "content": f"[debug placeholder] Content from {source_type}",
                "title": f"Content generated from {source_type}",
            }

        if source_type == "url":
            return self._collect_from_url(source)
        if source_type == "text":
            return self._collect_from_text(source)
        if source_type == "md":
            return self._collect_from_markdown(source)
        if source_type == "doc":
            return self._collect_from_doc(source)
        if source_type == "image":
            return self._collect_from_image(source)
        if source_type == "competitor":
            return self._collect_from_competitor(source)
        if source_type == "video":
            return self._collect_from_video(source)
        if source_type == "mixed":
            return self._collect_from_mixed(source)
        return {"source": source, "type": source_type, "content": ""}

    def _collect_from_url(self, url: str | None) -> dict:
        return {
            "source": url,
            "type": "url",
            "title": f"Content collected from URL",
            "content": f"[placeholder] Content collected from {url}",
        }

    def _collect_from_text(self, text: str | None) -> dict:
        # Extract title: first 50 chars of first line
        title = text.split("\n")[0][:50] if text else "Text content"
        return {"source": "text", "type": "text", "title": title, "content": text or ""}

    def _collect_from_markdown(self, file_path: str | None) -> dict:
        if file_path and Path(file_path).exists():
            content = Path(file_path).read_text(encoding="utf-8")
            title = content.split("\n")[0].lstrip("# ").strip()
        else:
            content = ""
            title = "Markdown content"
        return {"source": file_path, "type": "md", "title": title, "content": content}

    def _collect_from_doc(self, file_path: str | None) -> dict:
        return {
            "source": file_path,
            "type": "doc",
            "title": "Documentation content",
            "content": f"[placeholder] Content extracted from documentation {file_path}",
        }

    def _collect_from_image(self, file_path: str | None) -> dict:
        return {
            "source": file_path,
            "type": "image",
            "title": "Image recognition content",
            "content": f"[placeholder] Content OCR'd from image {file_path}",
        }

    def _collect_from_competitor(self, url: str | None) -> dict:
        return {
            "source": url,
            "type": "competitor",
            "title": "Competitor analysis content",
            "content": f"[placeholder] Content generated from competitor analysis of {url}",
        }

    def _collect_from_video(self, file_path: str | None) -> dict:
        return {
            "source": file_path,
            "type": "video",
            "title": "Video transcription content",
            "content": f"[placeholder] Content transcribed from video {file_path}",
        }

    def _collect_from_mixed(self, sources: str | None) -> dict:
        return {
            "source": sources,
            "type": "mixed",
            "title": "Multi-source mixed content",
            "content": "[placeholder] Content collected from multiple sources",
        }

    # ----------------------------------------
    # Generate
    # ----------------------------------------

    def _generate(self, collected: dict, content_type: str) -> dict:
        """Generate standardized content"""
        import re
        title = collected.get("title", "Untitled content")
        slug = re.sub(r"[^\w\s-]", "", title.lower())
        slug = re.sub(r"[\s_]+", "-", slug).strip("-") or "untitled"

        data = {
            "id": self.cm._gen_id(content_type),
            "slug": slug,
            "title": title,
            "description": collected.get("content", "")[:200],
            "body": collected.get("content", ""),
            "status": "draft",
            "tags": [],
            "category": "",
            "source_url": collected.get("source", "") if collected.get("type") in ("url", "competitor") else "",
        }

        # Type-specific fields
        if content_type == "product":
            data.update({
                "sku": "",
                "price": 0.0,
                "currency": "USD",
                "specs": {},
                "images": [],
                "features": [],
                "applications": [],
            })
        elif content_type == "blog":
            data.update({
                "excerpt": collected.get("content", "")[:150],
                "cover_image": "",
                "reading_time": max(1, len(collected.get("content", "").split()) // 200),
                "toc": [],
            })

        return data

    # ----------------------------------------
    # --perfect 7-step workflow
    # ----------------------------------------

    def _run_step(self, step_name: str, source: str | None, source_type: str, content_type: str) -> dict:
        """Execute single step"""
        if self.debug:
            return {"step": step_name, "status": "debug_placeholder"}

        if step_name == "collect":
            collected = self._collect(source, source_type)
            self._collected = collected
            return {"status": "ok", "data": collected}
        if step_name == "understand":
            understood = self._understand(getattr(self, "_collected", {}))
            return {"status": "ok", "data": understood}
        if step_name == "plan":
            plan = self._plan(getattr(self, "_collected", {}), content_type)
            self._plan = plan
            return {"status": "ok", "data": plan}
        if step_name == "generate":
            generated = self._generate(getattr(self, "_collected", {}), content_type)
            self._generated = generated
            return {"status": "ok", "data": {"id": generated.get("id"), "title": generated.get("title")}}
        if step_name == "optimize":
            optimized = self._optimize(getattr(self, "_generated", {}))
            self._generated = optimized
            return {"status": "ok", "data": {"optimized_fields": list(optimized.keys())}}
        if step_name == "validate":
            validation = self._validate(getattr(self, "_generated", {}))
            return {"status": "ok" if validation["valid"] else "warning", "data": validation}
        if step_name == "deploy":
            if not self.dry_run:
                created = self.cm.create(content_type, getattr(self, "_generated", {}))
                return {"status": "ok", "data": {"id": created.get("id")}}
            return {"status": "dry_run", "data": {}}
        return {"status": "unknown_step"}

    def _understand(self, collected: dict) -> dict:
        """AI understands content"""
        return {
            "detected_type": collected.get("type"),
            "title": collected.get("title"),
            "key_entities": [],
            "sentiment": "neutral",
            "language": "auto",
        }

    def _plan(self, collected: dict, content_type: str) -> dict:
        """Plan content layout"""
        return {
            "content_type": content_type,
            "fields": list(self.cm.BASE_FIELDS.keys()) if hasattr(self.cm, "BASE_FIELDS") else [],
            "sections": ["header", "main", "footer"],
            "seo_keywords": [],
        }

    def _optimize(self, data: dict) -> dict:
        """SEO/readability optimization"""
        optimized = dict(data)
        # Ensure description exists
        if not optimized.get("description"):
            optimized["description"] = optimized.get("body", "")[:200]
        # Generate slug
        if not optimized.get("slug"):
            import re
            slug = re.sub(r"[^\w\s-]", "", optimized.get("title", "").lower())
            optimized["slug"] = re.sub(r"[\s_]+", "-", slug).strip("-")
        return optimized

    def _validate(self, data: dict) -> dict:
        """Content quality validation"""
        issues = []
        if not data.get("title"):
            issues.append("Missing title")
        if not data.get("body"):
            issues.append("Missing body content")
        if len(data.get("description", "")) < 50:
            issues.append("Description too short")
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "score": max(0, 100 - len(issues) * 20),
        }

    # ----------------------------------------
    # Auto-translation
    # ----------------------------------------

    def _auto_translate(self, item_id: str, content_type: str, languages: list[str]) -> dict:
        """Auto multi-language translation"""
        return {
            "item_id": item_id,
            "content_type": content_type,
            "languages": languages,
            "status": "placeholder",
            "message": "Auto-translation placeholder implementation",
        }

    # ----------------------------------------
    # Log
    # ----------------------------------------

    def _log_deploy(self, result: dict) -> None:
        log_id = sha256_str(str(result.get("timestamp", "")))[:12]
        dump_json(result, self.deploy_log / f"deploy_{log_id}.json")

    # ----------------------------------------
    # Query
    # ----------------------------------------

    def list_deployed(self, content_type: str | None = None) -> list:
        """List deployed content"""
        deploys = []
        for f in sorted(self.deploy_log.glob("deploy_*.json"), reverse=True):
            from ..core.utils import load_json
            data = load_json(f)
            if content_type and data.get("content_type") != content_type:
                continue
            deploys.append(data)
        return deploys

    def quality_check(self, content_type: str, item_id: str) -> dict:
        """Content quality assessment"""
        item = self.cm.get(content_type, item_id)
        if not item:
            return {"error": "Content not found"}
        return self._validate(item)

    def re_generate(
        self,
        content_type: str,
        item_id: str,
        creativity: str = "medium",
    ) -> dict:
        """Re-generate content"""
        item = self.cm.get(content_type, item_id)
        if not item:
            return {"error": "Content not found"}
        # Re-generate (placeholder)
        item["body"] = f"# {item.get('title', '')}\n\n[Re-generated - creativity level: {creativity}]"
        item["updated_at"] = datetime.now().isoformat(timespec="seconds")
        return self.cm.update(content_type, item_id, item)
