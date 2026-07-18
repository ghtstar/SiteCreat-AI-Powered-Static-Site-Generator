"""engine/cmds_blog.py — blog command group

Blog management, generation and listing.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .content.content_manager import ContentManager


def _cm(ctx):
    return ContentManager(ctx.site)


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "blog", "Blog Management")

    @group.command(name="generate", help="Generate blog post")
    @click.option("--title", required=True)
    @click.option("--topic", required=True)
    @click.pass_obj
    def generate(ctx, title, topic):
        require_site(ctx)
        data = {
            "slug": title.lower().replace(" ", "-"),
            "title": title,
            "topic": topic,
            "body": f"# {title}\n\n## Introduction\n\nContent about {topic} is being generated...\n\n## Key Points\n\n1. Core Concepts\n2. Application Scenarios\n3. Best Practices\n\n## Summary\n\nThis article covers the key aspects of {topic}.",
            "excerpt": f"{title} - Content about {topic}",
            "reading_time": 5,
            "toc": ["Introduction", "Key Points", "Summary"],
            "tags": [topic],
            "category": "Technology",
            "status": "draft",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        result = _cm(ctx).create("blog", data)
        emit(ctx, {"action": "blog_generate", **result})

    @group.command(name="list", help="List blog posts")
    @click.pass_obj
    def list_(ctx):
        require_site(ctx)
        result = _cm(ctx).list("blog", page_size=100)
        emit(ctx, {"action": "blog_list", **result})
