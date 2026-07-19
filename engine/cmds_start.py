"""engine/cmds_start.py — Scene-based interactive wizard

Provides guided workflows for common SiteCreat use cases:
1. New Site Wizard - Create a new site from scratch
2. Clone Wizard - Clone an existing website
3. Optimize Wizard - SEO/GEO optimize an existing site
4. Deploy Wizard - Deploy to production
"""

from __future__ import annotations

import os
import sys

import click

from .cmds_base import emit, make_group
from .core.utils import site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "start", """
Interactive wizard for common SiteCreat workflows

Quick Start Guide:
  1. Create/Clone Site  → sitecreat start new    OR    sitecreat start clone
  2. Optimize           → sitecreat start optimize
  3. Deploy             → sitecreat start deploy

Complete Workflow:
  sitecreat start workflow  # One command to clone → optimize → build → deploy

Available Wizards:
  new        - Create a new site from scratch (4 steps)
  clone      - Clone an existing website (4 steps)
  optimize   - SEO/GEO optimization for existing site (3 steps)
  deploy     - Deploy site to production (4 steps)
  workflow   - Complete end-to-end workflow (5 steps)

Each wizard provides:
  - Step-by-step interactive prompts
  - Default values for quick setup
  - Confirmation before execution
  - Next steps guidance after completion
  - Shortcut command for skipping the wizard next time
""")

    @group.command(name="new", short_help="Create a new site (4 steps: name → type → languages → confirm)", help="""
Create a new site with guided setup

\b
Execution Flow:
  Step 1/4: Site Name    - Enter site name (e.g., www.moduleslink.com)
  Step 2/4: Site Type    - Choose from: industrial-b2b / blog / portfolio / e-commerce / landing
  Step 3/4: Languages    - Enter comma-separated languages (e.g., en,zh for English+Chinese)
  Step 4/4: Confirmation - Review settings and confirm creation

Shortcut: sitecreat init --name <name> --type <type> --languages <langs>

Example:
  sitecreat start new
  # Then follow prompts to create your site
  # Default: www.moduleslink.com, industrial-b2b, en
""")
    @click.pass_obj
    def start_new(ctx):
        echo("\n" + "="*60)
        echo("🎯 SiteCreat New Site Wizard")
        echo("="*60 + "\n")

        echo("Step 1/4: Basic Information")
        echo("-" * 40)
        name = click.prompt("Enter site name", default="www.moduleslink.com")
        
        echo("\nStep 2/4: Site Type")
        echo("-" * 40)
        echo("Choose site type:")
        echo("  [1] industrial-b2b (Industrial B2B products)")
        echo("  [2] blog (Content blog)")
        echo("  [3] portfolio (Personal/company portfolio)")
        echo("  [4] e-commerce (Online store)")
        echo("  [5] landing (Single landing page)")
        type_choice = click.prompt("Enter number [1-5]", type=int, default=1)
        site_types = {1: "industrial-b2b", 2: "blog", 3: "portfolio", 4: "e-commerce", 5: "landing"}
        site_type = site_types[type_choice]

        echo("\nStep 3/4: Languages")
        echo("-" * 40)
        echo("Enter languages separated by commas")
        echo("Example: en,zh for English + Chinese")
        echo("Example: en,zh,de,fr,es,ru,ar for 7 languages")
        languages = click.prompt("Languages", default="en")

        echo("\nStep 4/4: Confirmation")
        echo("-" * 40)
        echo(f"Site Name:    {name}")
        echo(f"Site Type:    {site_type}")
        echo(f"Languages:    {languages}")
        confirm = click.confirm("Create site?", default=True)

        if not confirm:
            echo("\n✅ Setup cancelled")
            return

        echo(f"\n🚀 Creating site '{name}'...")
        os.system(f"sitecreat init --name {name} --type {site_type} --languages {languages}")
        
        echo("\n" + "="*60)
        echo("🎉 Site created successfully!")
        echo("="*60)
        echo(f"\nNext steps:")
        echo(f"  1. Build your site:          sitecreat --site {name} build")
        echo(f"  2. Preview locally:          sitecreat --site {name} serve")
        echo(f"  3. Add SEO optimization:     sitecreat --site {name} seo optimize")
        echo(f"  4. Deploy to production:     sitecreat --site {name} deploy")
        echo(f"\nTo skip this wizard next time, use: sitecreat init --name {name}")

    @group.command(name="clone", short_help="Clone an existing website (4 steps: URL → name → languages → confirm)", help="""
Clone an existing website with guided setup

\b
Execution Flow:
  Step 1/4: Website URL   - Enter target website URL (e.g., https://www.moduleslink.com)
  Step 2/4: Site Name    - Enter site name (auto-suggested from URL)
  Step 3/4: Languages    - Enter comma-separated languages (e.g., en,zh,de,fr,es,ru,ar)
  Step 4/4: Confirmation - Review settings and confirm cloning

Shortcut: sitecreat clone from-url --name <name> --url <url> --languages <langs>

Example:
  sitecreat start clone
  # Then follow prompts to clone moduleslink.com
""")
    @click.pass_obj
    def start_clone(ctx):
        echo("\n" + "="*60)
        echo("🎯 SiteCreat Clone Wizard")
        echo("="*60 + "\n")

        echo("Step 1/4: Website URL")
        echo("-" * 40)
        url = click.prompt("Enter website URL to clone", default="https://www.moduleslink.com")

        echo("\nStep 2/4: Site Name")
        echo("-" * 40)
        default_name = url.replace("https://", "").replace("http://", "").replace("www.", "").split(".")[0]
        name = click.prompt("Enter site name", default=default_name)

        echo("\nStep 3/4: Languages")
        echo("-" * 40)
        echo("Enter languages separated by commas")
        echo("Example: en,zh for English + Chinese")
        echo("Example: en,zh,de,fr,es,ru,ar for 7 languages")
        languages = click.prompt("Languages", default="en")

        echo("\nStep 4/4: Confirmation")
        echo("-" * 40)
        echo(f"Source URL:   {url}")
        echo(f"Site Name:    {name}")
        echo(f"Languages:    {languages}")
        confirm = click.confirm("Clone site?", default=True)

        if not confirm:
            echo("\n✅ Clone cancelled")
            return

        if os.path.exists(f"sites/{name}"):
            overwrite = click.confirm(f"Site '{name}' already exists. Overwrite?", default=False)
            if overwrite:
                echo(f"\n🗑️  Removing existing site...")
                os.system(f"sitecreat clean --site {name}")
            else:
                echo("\n✅ Clone cancelled")
                return

        echo(f"\n🚀 Cloning '{url}' to '{name}'...")
        os.system(f"sitecreat clone from-url --name {name} --url {url} --languages {languages}")

        echo("\n" + "="*60)
        echo("🎉 Site cloned successfully!")
        echo("="*60)
        echo(f"\nNext steps:")
        echo(f"  1. Build your site:          sitecreat --site {name} build")
        echo(f"  2. Preview locally:          sitecreat --site {name} serve")
        echo(f"  3. Add SEO optimization:     sitecreat --site {name} seo optimize")
        echo(f"  4. Deploy to production:     sitecreat --site {name} deploy")
        echo(f"\nTo skip this wizard next time, use: sitecreat clone from-url --name {name} --url {url}")

    @group.command(name="optimize", short_help="SEO/GEO optimization (3 steps: site → type → confirm)", help="""
Optimize an existing site for SEO/GEO

Execution Flow:
  Step 1/3: Select Site       - Choose from available sites
  Step 2/3: Optimization Type - Choose: seo / geo / both (recommended)
  Step 3/3: Confirmation      - Review settings and start optimization

SEO: Search Engine Optimization (sitemap, schema, meta tags)
GEO: Generative Engine Optimization (AI crawler access, structured data)

Shortcut: sitecreat --site <name> seo optimize && sitecreat --site <name> geo optimize

Example:
  sitecreat start optimize
  # Then follow prompts to optimize your site
""")
    @click.pass_obj
    def start_optimize(ctx):
        echo("\n" + "="*60)
        echo("🎯 SiteCreat Optimization Wizard")
        echo("="*60 + "\n")

        echo("Step 1/3: Select Site")
        echo("-" * 40)
        sites = []
        if os.path.exists("sites"):
            sites = [f for f in os.listdir("sites") if os.path.isdir(os.path.join("sites", f))]
        
        if not sites:
            echo("❌ No sites found. Please create a site first.")
            echo("   Use: sitecreat start new")
            return

        echo("Available sites:")
        for i, s in enumerate(sites, 1):
            echo(f"  [{i}] {s}")
        choice = click.prompt("Enter number", type=int, default=1)
        name = sites[choice-1]

        echo("\nStep 2/3: Optimization Type")
        echo("-" * 40)
        echo("Choose optimization focus:")
        echo("  [1] seo (Search Engine Optimization)")
        echo("  [2] geo (Generative Engine Optimization)")
        echo("  [3] both (SEO + GEO - recommended)")
        opt_choice = click.prompt("Enter number [1-3]", type=int, default=3)
        
        echo("\nStep 3/3: Confirmation")
        echo("-" * 40)
        opt_types = {1: "SEO", 2: "GEO", 3: "SEO + GEO"}
        echo(f"Site:           {name}")
        echo(f"Optimization:   {opt_types[opt_choice]}")
        confirm = click.confirm("Start optimization?", default=True)

        if not confirm:
            echo("\n✅ Optimization cancelled")
            return

        echo(f"\n🚀 Starting {opt_types[opt_choice]} optimization for '{name}'...")
        
        if opt_choice in (1, 3):
            echo("\n🔍 Running SEO optimization...")
            os.system(f"sitecreat --site {name} seo optimize")
        
        if opt_choice in (2, 3):
            echo("\n🤖 Running GEO optimization...")
            os.system(f"sitecreat --site {name} geo optimize")

        echo("\n" + "="*60)
        echo("🎉 Optimization completed!")
        echo("="*60)
        echo(f"\nNext steps:")
        echo(f"  1. Build your site:          sitecreat --site {name} build")
        echo(f"  2. Preview changes:          sitecreat --site {name} serve")
        echo(f"  3. Deploy to production:     sitecreat --site {name} deploy")

    @group.command(name="deploy", short_help="Deploy to production (4 steps: site → build → target → confirm)", help="""
Deploy a site with guided setup

Execution Flow:
  Step 1/4: Select Site     - Choose from available sites
  Step 2/4: Build Site      - Optionally build before deployment
  Step 3/4: Deployment Target - Choose: github-pages / netlify / vercel / ftp / custom
  Step 4/4: Confirmation    - Review settings and start deployment

Supported Targets:
  github-pages - GitHub Pages hosting (free)
  netlify      - Netlify hosting (free tier available)
  vercel       - Vercel hosting (free tier available)
  ftp          - FTP/SFTP deployment
  custom       - Custom deployment script

Shortcut: sitecreat --site <name> deploy --target <target>

Example:
  sitecreat start deploy
  # Then follow prompts to deploy your site
""")
    @click.pass_obj
    def start_deploy(ctx):
        echo("\n" + "="*60)
        echo("🎯 SiteCreat Deployment Wizard")
        echo("="*60 + "\n")

        echo("Step 1/4: Select Site")
        echo("-" * 40)
        sites = []
        if os.path.exists("sites"):
            sites = [f for f in os.listdir("sites") if os.path.isdir(os.path.join("sites", f))]
        
        if not sites:
            echo("❌ No sites found. Please create a site first.")
            echo("   Use: sitecreat start new")
            return

        echo("Available sites:")
        for i, s in enumerate(sites, 1):
            echo(f"  [{i}] {s}")
        choice = click.prompt("Enter number", type=int, default=1)
        name = sites[choice-1]

        echo("\nStep 2/4: Build Site")
        echo("-" * 40)
        build = click.confirm("Build site before deployment?", default=True)
        if build:
            echo("\n🏗️  Building site...")
            os.system(f"sitecreat --site {name} build")

        echo("\nStep 3/4: Deployment Target")
        echo("-" * 40)
        echo("Choose deployment target:")
        echo("  [1] github-pages (GitHub Pages)")
        echo("  [2] netlify (Netlify)")
        echo("  [3] vercel (Vercel)")
        echo("  [4] ftp (FTP/SFTP)")
        echo("  [5] custom (Custom deployment)")
        target_choice = click.prompt("Enter number [1-5]", type=int, default=1)
        targets = {1: "github-pages", 2: "netlify", 3: "vercel", 4: "ftp", 5: "custom"}
        target = targets[target_choice]

        echo("\nStep 4/4: Confirmation")
        echo("-" * 40)
        echo(f"Site:           {name}")
        echo(f"Target:         {target}")
        confirm = click.confirm("Start deployment?", default=True)

        if not confirm:
            echo("\n✅ Deployment cancelled")
            return

        echo(f"\n🚀 Deploying '{name}' to {target}...")
        os.system(f"sitecreat --site {name} deploy --target {target}")

        echo("\n" + "="*60)
        echo("🎉 Deployment completed!")
        echo("="*60)
        echo(f"\nYour site should be live shortly.")

    @group.command(name="workflow", short_help="Complete end-to-end workflow (clone → content → optimize → build → deploy)", help="""
Complete end-to-end workflow (clone → content → optimize → build → deploy)

Execution Flow:
  Step 1: Clone Site       - Clone target website
  Step 2: Add Content      - Add blog/article content
  Step 3: SEO Optimization - Optimize for search engines
  Step 4: GEO Optimization - Optimize for AI crawlers
  Step 5: Build & Deploy   - Build static site and deploy

This is a complete automated workflow for:
  - Creating a new site from an existing website
  - Adding initial content
  - Applying SEO/GEO optimizations
  - Deploying to production

Shortcut: sitecreat start clone && sitecreat --site <name> seo optimize && sitecreat --site <name> geo optimize && sitecreat --site <name> build && sitecreat --site <name> deploy

Example:
  sitecreat start workflow
  # Then follow prompts to complete the full workflow
""")
    @click.pass_obj
    def start_workflow(ctx):
        echo("\n" + "="*60)
        echo("🎯 SiteCreat Complete Workflow")
        echo("="*60 + "\n")

        echo("This wizard will guide you through the complete workflow:")
        echo("  1. Create/Clone a site")
        echo("  2. Add content")
        echo("  3. Optimize for SEO/GEO")
        echo("  4. Build and preview")
        echo("  5. Deploy\n")

        if click.confirm("Start workflow?", default=True):
            start_clone(ctx)
            if os.path.exists("sites/www.moduleslink.com"):
                echo("\n📝 Adding content...")
                os.system("sitecreat --site www.moduleslink.com content add --type blog --title 'Welcome to SiteCreat'")
                echo("\n🔍 Optimizing...")
                os.system("sitecreat --site www.moduleslink.com seo optimize")
                os.system("sitecreat --site www.moduleslink.com geo optimize")
                echo("\n🏗️  Building...")
                os.system("sitecreat --site www.moduleslink.com build")
                echo("\n🎉 Workflow completed!")


def echo(msg: str):
    click.echo(msg)
