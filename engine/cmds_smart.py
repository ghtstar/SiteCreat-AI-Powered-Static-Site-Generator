"""engine/cmds_smart.py — smart command group

Implemented per specification document §20 V1.5: AI intelligent content deployment engine
Integrates with engine/content/smart_deployer.py:SmartDeployer
"""

from __future__ import annotations

import click

from .cmds_base import emit, make_group, require_site
from .content.smart_deployer import SmartDeployer


def _make_deployer(ctx, **kwargs) -> SmartDeployer:
    """Construct SmartDeployer instance"""
    return SmartDeployer(
        site_name=ctx.site,
        debug=getattr(ctx, "debug", False),
        no_ai=kwargs.get("no_ai", False),
        dry_run=kwargs.get("dry_run", False),
    )


def _resolve_source_type(kwargs) -> tuple[str | None, str]:
    """Resolve (source, source_type) from kwargs"""
    if kwargs.get("from_url"):
        return kwargs["from_url"], "url"
    if kwargs.get("from_text"):
        return kwargs["from_text"], "text"
    if kwargs.get("from_md"):
        return kwargs["from_md"], "md"
    if kwargs.get("from_doc"):
        return kwargs["from_doc"], "doc"
    if kwargs.get("from_image"):
        return kwargs["from_image"], "image"
    if kwargs.get("from_competitor"):
        return kwargs["from_competitor"], "competitor"
    if kwargs.get("from_video"):
        return kwargs["from_video"], "video"
    if kwargs.get("from_mixed"):
        return None, "mixed"
    return None, "text"


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "smart", "AI intelligent content deployment")

    @group.command(name="deploy", help="Smart deploy from multiple sources")
    @click.option("--from-url")
    @click.option("--from-text")
    @click.option("--from-md")
    @click.option("--from-doc")
    @click.option("--from-image")
    @click.option("--from-competitor")
    @click.option("--from-video")
    @click.option("--from-mixed", is_flag=True)
    @click.option("--type", "type_", default='product')
    @click.option("--perfect", is_flag=True)
    @click.option("--auto-deploy", is_flag=True)
    @click.option("--auto-translate", is_flag=True)
    @click.option("--languages", help="Target languages, comma separated")
    @click.option("--dry-run", is_flag=True)
    @click.pass_obj
    def deploy(ctx, **kwargs):
        require_site(ctx)
        source, source_type = _resolve_source_type(kwargs)
        if source is None and source_type != "mixed":
            emit(ctx, {"error": "No input source specified, please use one of --from-url/--from-text/--from-md/--from-doc/--from-image/--from-competitor/--from-video"})
            return
        deployer = _make_deployer(ctx, dry_run=kwargs.get("dry_run", False))
        result = deployer.deploy(
            source=source,
            source_type=source_type,
            content_type=kwargs.get("type_", "product"),
            perfect=kwargs.get("perfect", False),
            auto_deploy=kwargs.get("auto_deploy", False),
            auto_translate=kwargs.get("auto_translate", False),
            target_languages=[l.strip() for l in (kwargs.get("languages") or "").split(",") if l.strip()] or None,
        )
        emit(ctx, result)

    @group.command(name="info", help="Smart deployment engine info")
    @click.pass_obj
    def info(ctx):
        require_site(ctx)
        emit(ctx, {
            "engine": "SmartDeployer",
            "version": "v1.5",
            "source_types": SmartDeployer.SOURCE_TYPES,
            "perfect_steps": SmartDeployer.PERFECT_STEPS,
            "site": ctx.site,
        })

    @group.command(name="list", help="List deployed content")
    @click.option("--type", "type_")
    @click.pass_obj
    def list_(ctx, type_):
        require_site(ctx)
        deployer = _make_deployer(ctx)
        emit(ctx, deployer.list_deployed(content_type=type_))

    @group.command(name="watch", help="Watch directory for auto-generation")
    @click.option("--dir", "dir_", required=True)
    @click.option("--type", "type_", default='product')
    @click.option("--auto-deploy", is_flag=True)
    @click.option("--interval", type=int, default=5, help="Scan interval (seconds)")
    @click.pass_obj
    def watch(ctx, dir_, type_, auto_deploy, interval):
        require_site(ctx)
        # Simplified implementation: scan all .md/.txt/.pdf files in directory and generate at once
        from pathlib import Path
        watch_dir = Path(dir_)
        if not watch_dir.exists():
            emit(ctx, {"error": f"Directory does not exist: {dir_}"})
            return
        deployer = _make_deployer(ctx)
        results = []
        for ext in ("*.md", "*.txt", "*.pdf", "*.docx"):
            for f in watch_dir.glob(ext):
                source_type = "md" if f.suffix == ".md" else "doc"
                r = deployer.deploy(
                    source=str(f),
                    source_type=source_type,
                    content_type=type_,
                    auto_deploy=auto_deploy,
                )
                results.append({"file": str(f), "status": r.get("status"), "item_id": r.get("item_id")})
        emit(ctx, {"watched_dir": dir_, "processed": len(results), "results": results})

    @group.command(name="batch", help="Batch generation (from directory or manifest file)")
    @click.option("--from-doc", required=True, help="Directory or manifest file")
    @click.option("--auto-deploy", is_flag=True)
    @click.pass_obj
    def batch(ctx, from_doc, auto_deploy):
        require_site(ctx)
        from pathlib import Path
        src = Path(from_doc)
        if not src.exists():
            emit(ctx, {"error": f"Path does not exist: {from_doc}"})
            return
        deployer = _make_deployer(ctx)
        results = []
        if src.is_dir():
            files = list(src.glob("*.md")) + list(src.glob("*.txt")) + list(src.glob("*.pdf"))
        else:
            # checklistfile: 每行一filepath
            files = [Path(line.strip()) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
        for f in files:
            source_type = "md" if f.suffix == ".md" else "doc"
            r = deployer.deploy(
                source=str(f),
                source_type=source_type,
                content_type="product",
                auto_deploy=auto_deploy,
            )
            results.append({"file": str(f), "status": r.get("status"), "item_id": r.get("item_id")})
        emit(ctx, {"total": len(results), "results": results})

    @group.command(name="quality-check", help="Content quality scoring")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def quality_check(ctx, type_, id_):
        require_site(ctx)
        deployer = _make_deployer(ctx)
        emit(ctx, deployer.quality_check(type_, id_))

    @group.command(name="re-generate", help="Re-generate content")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.option("--creativity", default="medium", type=click.Choice(["low", "medium", "high"]))
    @click.pass_obj
    def re_generate(ctx, type_, id_, creativity):
        require_site(ctx)
        deployer = _make_deployer(ctx)
        emit(ctx, deployer.re_generate(type_, id_, creativity))
