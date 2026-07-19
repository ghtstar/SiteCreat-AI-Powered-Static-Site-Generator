# SiteCreat Usage Documentation

> **Version**: V2.0.0 | **Updated**: 2026-07-18 | **Test Coverage**: Fully covers all command groups

> **Note**: This documentation uses `moduleslink` as the demo site name. Replace it with your actual site name when using.

## Table of Contents

1. [Overview](#1-overview)
2. [Quick Start with Wizard](#2-quick-start-with-wizard)
3. [Installation](#3-installation)
4. [Configuration Files](#4-configuration-files)
5. [Template System](#5-template-system)
6. [AI Model Layer](#6-ai-model-layer)
7. [Smart Deploy](#7-smart-deploy)
8. [One-Click Site Creation (Clone)](#8-one-click-site-creation-clone)
9. [Complete Workflow](#9-complete-workflow)
10. [Command Reference](#10-command-reference)
11. [FAQ](#11-faq)

---

## 1. Overview

SiteCreat is an AI-powered pure static website generator. Key features:

- **One-click site creation**: Use `clone` command from target website's sitemap_index.xml or local directory to quickly create deployable static sites
- **Website template cloning**: Input target website URL, automatically analyze colors/typography/layout/components, generate complete usable templates
- **Unified AI model access**: Supports OpenAI / Google Gemini / Anthropic / Local(Ollama) four providers with automatic fallback
- **Smart content deployment**: Multi-source input (URL/text/Markdown/document) one-click generate structured content, --perfect mode auto SEO optimization
- **Multi-language support**: 7 core languages + 40+ extended languages, RTL support
- **Full SEO coverage**: Schema.org / Sitemap / hreflang / canonical / OG / robots
- **Deployment engine**: rsync / sftp / s3 / local four methods
- **Rule engine**: 32 rules + 12 update channels

---

## 2. Quick Start with Wizard

For beginners, use the **interactive wizard** to guide you through common workflows:

```bash
# Create a new site with guided setup
sitecreat start new

# Clone an existing website with guided setup
sitecreat start clone

# Optimize a site for SEO/GEO with guided setup
sitecreat start optimize

# Deploy a site with guided setup
sitecreat start deploy

# Complete end-to-end workflow (clone → content → optimize → build → deploy)
sitecreat start workflow
```

### 2.1 Wizard Features

| Wizard | Purpose | Steps |
|--------|---------|-------|
| `start new` | Create a new site from scratch | Site name → Site type → Languages → Confirm |
| `start clone` | Clone an existing website | URL → Site name → Languages → Confirm |
| `start optimize` | SEO/GEO optimization | Select site → Optimization type → Confirm |
| `start deploy` | Deploy to production | Select site → Build → Target → Confirm |
| `start workflow` | Complete end-to-end workflow | Full guided experience |

### 2.2 Example: Clone Wizard

```bash
sitecreat start clone

# Step 1: Enter website URL to clone
# Step 2: Enter site name
# Step 3: Enter languages (e.g., en,zh,de,fr,es,ru,ar)
# Step 4: Confirm and clone
```

---

## 3. Installation

```bash
# Clone project
git clone <repository-url>
cd sitecreat

# Install dependencies
pip install -r requirements.txt

# Verify installation
python sitecreat.py --version
# Output: SiteCreat, version 1.0.0
```

---

## 3. Configuration Files

### 3.1 Directory Structure

```
config/
├── settings.yaml          # Global configuration (commit to Git)
└── credentials.yaml       # Credential configuration (don't commit to Git, added to .gitignore)
```

> **Note**: There is no `.sitecreat.yaml` in the project root directory. The only configuration file is `config/settings.yaml`.

### 3.2 settings.yaml

Global configuration file containing site/language/build/deployment/color/AI parameters.

```yaml
# Example: Key configuration items
site: null                    # Default site name
lang: null                    # Default language
region: null                  # Default region
build:
  incremental: true           # Incremental build
  minify: true                # Minify HTML/CSS/JS
deploy:
  method: rsync               # Deployment method
design:
  template: null              # Current template ID (automatically set by template apply)
  template_dir: templates/local
```

Configuration priority:
```
Command line arguments > --config specified file > config/settings.yaml > ~/.sitecreat/settings.yaml > Default values
```

### 3.3 credentials.yaml

**The only credential file** (no more credentials.example.yaml).

Edit this file directly to fill in API Keys, or use environment variable references:
```yaml
ai:
  openai_api_key: ${OPENAI_API_KEY}    # Automatically resolves environment variable at runtime
```

Credential loading priority:
```
1. Path specified by SITECREAT_CREDENTIALS_FILE environment variable
2. config/credentials.yaml (project level)
3. ~/.sitecreat/credentials.yaml (user level)
```

Check credential status:
```bash
sitecreat config credentials
```

---

## 4. Template System

### 4.1 Design Philosophy

SiteCreat **does not use pre-built templates**, instead it **dynamically generates** templates based on the target website's style.

This means: You specify a website URL you like, SiteCreat will analyze its color scheme, typography, layout structure, UI components, and then generate a complete, customizable set of template files.

### 4.2 Three Acquisition Methods

| Method | Command | Principle | Recommendation |
|--------|---------|-----------|----------------|
| **clone** | `template clone --url <URL>` | Analyzes design language then regenerates clean templates | ⭐⭐⭐ |
| fetch | `template fetch --source <id>` | Fetches from open source template sources | ⭐⭐ |
| scrape | `template scrape --url <URL>` | Saves raw HTML | ⭐ |

### 4.3 clone vs scrape

| Feature | clone (Recommended) | scrape |
|---------|---------------------|--------|
| Principle | Analyze colors/typography/layout/components → Regenerate | Save raw HTML |
| Output | Clean HTML + CSS + Analysis report | Raw HTML (may contain JS framework placeholders) |
| Usability | Directly usable, customizable | May require extensive cleaning |
| Page count | Home + Product + Contact (+ sub-pages) | Only home page |
| Analysis report | ✅ Generates report.md | ❌ |

### 4.4 Template Directory Structure

All templates are stored flat under `data/templates/`, one directory per template:

```
data/templates/
├── clone-a1b2c3d4/          # Cloned template
│   ├── template.yaml        # Metadata (includes color/typography/layout analysis results)
│   ├── index.html           # Home page template
│   ├── style.css            # Stylesheet (generated based on target website colors)
│   ├── product.html         # Product detail page template
│   ├── contact.html         # Contact page template
│   └── report.md            # Analysis report (colors/typography/layout/components)
├── html5up_business_01/      # Template fetched from open source
│   ├── template.yaml
│   ├── index.html
│   └── style.css
└── url_abcd1234/             # Template scraped from URL
    ├── template.yaml
    └── index.html
```

---

## 5. AI Model Layer

### 5.1 Four Providers

SiteCreat supports 4 AI providers, unified through `ModelHub`:

| Provider | Models | Call Method | Requires SDK |
|----------|--------|-------------|--------------|
| **OpenAI** | gpt-4o / gpt-4o-mini / gpt-4-turbo / gpt-3.5-turbo | OpenAI Python SDK | Yes (`openai`) |
| **Google Gemini** | gemini-pro / gemini-1.5-pro / gemini-1.5-flash | REST API (no SDK needed) | No (only requires `requests`) |
| **Anthropic** | claude-3-opus / claude-3-sonnet / claude-3-haiku | Anthropic Python SDK | Yes (`anthropic`) |
| **Local (Ollama)** | ollama-llama3 / ollama-mistral / comfyui-sd | Ollama REST API | No (requires locally running Ollama) |

### 5.2 Automatic Fallback Chain

When the primary provider call fails, automatically falls back in the following order:

```
OpenAI → Google Gemini → Anthropic → Local (Ollama)
```

Only providers with configured API Keys are used during fallback. Local provider doesn't require API Key (runs locally).

### 5.3 Configure Credentials

Configure API Keys for each provider in `config/credentials.yaml`:

```yaml
ai:
  openai_api_key: ${OPENAI_API_KEY}        # OpenAI
  google_api_key: ${GOOGLE_API_KEY}        # Google Gemini
  anthropic_api_key: ${ANTHROPIC_API_KEY}  # Anthropic
  # Local (Ollama) doesn't require API Key, connects to localhost:11434 by default
```

### 5.4 Model Management Commands

```bash
# List all available AI models (includes provider/status/cost)
sitecreat model list

# Test AI model calls
sitecreat model test --prompt "Hello" --provider google --model gemini-1.5-flash
sitecreat model test --prompt "Write a product description" --provider openai
```

**`model list` Output Example**:
```
Available AI Models (13)
┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅┅
  Model                 Provider    Status    Cost
  gpt-4o               openai      Available $0.005/1K
  gpt-4o-mini          openai      Available $0.0003/1K
  gemini-1.5-flash     google      Available $0.000075/1K
  claude-3-haiku       anthropic   Available $0.00025/1K
  ollama-llama3        local       Available $0.0/1K
  ...
```

---

## 6. Smart Deploy

SmartDeployer is the AI-powered smart content deployment engine that supports one-click generation of structured content from multiple sources and deployment to sites.

### 6.1 Four Input Sources

| Input Source | Parameter | Use Case | Example |
|--------------|-----------|----------|---------|
| **URL** | `--from-url` | Scrape product/article content from web pages | `--from-url "https://moduleslink.com/product"` |
| **Text** | `--from-text` | Generate structured content from plain text description | `--from-text "5W DC-DC, 24V to 5V, SIP package"` |
| **Markdown** | `--from-md` | Parse from Markdown file (supports front matter) | `--from-md "/path/to/article.md"` |
| **Document** | `--from-doc` | Parse from document files (PDF/Word/Excel/TXT) | `--from-doc "/path/to/datasheet.pdf"` |

### 6.2 Three Content Types

| Type | Parameter Value | Output Directory | Template |
|------|-----------------|------------------|----------|
| Product | `--type product` | `content/products/` | `product.html` |
| Blog | `--type blog` | `content/blog/` | `blog-article.html` |
| Page | `--type page` | `content/pages/` | `page.html` |

### 6.3 Perfect Mode (--perfect)

Adding `--perfect` flag automatically executes 7 optimization steps:

| Step | Description |
|------|-------------|
| 1. SEO meta | Auto-generate or truncate meta_description (≤160 characters) |
| 2. Title optimization | Truncate title to ≤60 characters |
| 3. Slug normalization | Remove duplicate hyphens |
| 4. SEO fields | Add robots / OG type / canonical |
| 5. Multi-language preparation | Mark i18n translation status as pending |
| 6. Schema.org | Add Product / BlogPosting / WebPage structured data based on content type |
| 7. Quality check | Add warning marker when content is too short |

### 6.4 Auto-Extract Product Specifications

Automatically identify product specification parameters from text (Chinese/English bilingual):

| Specification | English Pattern | Chinese Pattern |
|---------------|-----------------|-----------------|
| Input Voltage | `input voltage: 24V` | `输入电压: 24V` |
| Output Voltage | `output voltage: 5V` | `输出电压: 5V` |
| Power | `power: 5W` | `功率: 5W` |
| Package | `package: SIP` | `encapsulation: SIP` |
| Frequency | `frequency: 400kHz` | — |
| Temperature | `temperature: -40 to 85°C` | — |
| Efficiency | `efficiency: 89%` | — |

### 6.5 Command Examples

```bash
# Deploy product content from URL (perfect mode)
sitecreat --site www.moduleslink.com smart deploy \
  --from-url "https://www.moduleslink.com/products/k3s" \
  --type product --perfect

# Deploy product from text description
sitecreat --site www.moduleslink.com smart deploy \
  --from-text "5W DC-DC converter, 24V input 5V output, SIP package, 89% efficiency" \
  --type product

# Deploy blog article from Markdown (perfect mode)
sitecreat --site www.moduleslink.com smart deploy \
  --from-md "/path/to/dc-dc-basics.md" \
  --type blog --perfect

# Deploy product from PDF datasheet
sitecreat --site www.moduleslink.com smart deploy \
  --from-doc "/path/to/datasheet.pdf" \
  --type product

# List deployed content (includes SEO/i18n/Schema status)
sitecreat --site www.moduleslink.com smart list

# Filter by type
sitecreat --site www.moduleslink.com smart list --type product

# View engine info
sitecreat smart info
```

### 6.6 Document Parsing Dependencies

Formats supported by `--from-doc` and required dependencies:

| Format | Extension | Dependency | Installation Command |
|--------|-----------|------------|---------------------|
| TXT | `.txt` | None (built-in) | — |
| PDF | `.pdf` | PyPDF2 | `pip install PyPDF2` |
| Word | `.doc/.docx` | python-docx | `pip install python-docx` |
| Excel | `.xls/.xlsx` | openpyxl | `pip install openpyxl` |

When the corresponding dependency package is not installed, no error will be thrown, and a prompt message will be returned.

---

## 7. One-Click Site Creation (Clone)

### 7.1 Feature Overview

The `clone` command group provides one-click site creation capability with two modes:

| Mode | Command | Description |
|------|---------|-------------|
| **from-url** | `clone from-url --name <name> --url <sitemap>` | Crawl all pages from target website's `sitemap_index.xml`, automatically categorize and create complete site |
| **from-local** | `clone from-local --name <name> --path <directory>` | Scan HTML/Markdown files in local directory, extract content and create site |

### 7.2 from-url Mode

Crawl content from target website's `sitemap_index.xml` and create a new site:

```bash
# Basic usage
sitecreat clone from-url --name www.moduleslink.com --url https://www.moduleslink.com/sitemap_index.xml

# Specify site type and language
sitecreat clone from-url --name www.moduleslink.com --url https://moduleslink.com/sitemap_index.xml \
  --site-type industrial-b2b \
  --languages en,zh

# Crawl only, don't build
sitecreat clone from-url --name www.moduleslink.com --url https://moduleslink.com/sitemap_index.xml --no-build
```

**Execution Flow**:
1. Create site directory structure (`config/`, `content/`, `templates/`, `assets/`, `output/`)
2. Crawl sitemap_index.xml, recursively parse all child sitemaps
3. Fetch title, description, body, images, etc. for each page
4. Automatically categorize based on URL path (products, blogs, solutions, news, pages)
5. Save content to corresponding directories (`content/products/`, `content/blog/`, etc.)
6. Auto-build to generate static pages
7. Generate `sitemap.xml` and `robots.txt`

### 7.3 from-local Mode

Create a new site by scanning HTML/Markdown files from a local directory:

```bash
# Basic usage
sitecreat clone from-local --name www.moduleslink.com --path /path/to/local/site

# Specify site type and language
sitecreat clone from-local --name www.moduleslink.com --path ./my-old-site \
  --site-type industrial-b2b \
  --languages en
```

**Execution Flow**:
1. Create site directory structure
2. Scan `.html`, `.htm`, `.md`, `.markdown` files in local directory
3. Extract content and automatically categorize based on file path
4. Copy static assets (CSS/JS/images) to `assets/` directory
5. Auto-build to generate static pages

### 7.4 View Clone Status

```bash
sitecreat clone status --name www.moduleslink.com
```

**Output Example**:
```
[Clone Status] moduleslink
              Directory: sites/moduleslink
              Build Output: ✅ Generated

Content Statistics:
  product: 15 items
  blog: 8 items
  solution: 5 items
  news: 12 items
  page: 6 items
  Total: 46 items
```

### 7.5 Sitemap Crawl Commands

In addition to the `clone` command, you can use `crawl sitemap` command to crawl sitemap content to an existing site:

```bash
# Crawl sitemap and save content to site
sitecreat --site www.moduleslink.com crawl sitemap --url https://moduleslink.com/sitemap_index.xml --save-content

# Collect URLs only, don't fetch page content
sitecreat --site www.moduleslink.com crawl sitemap --url https://moduleslink.com/sitemap_index.xml --no-fetch
```

### 7.6 Content Management CRUD

After creating a site, manage content through the `content` command:

```bash
# Create content
sitecreat --site www.moduleslink.com content create --type product --slug test-product --title "Test Product"

# List content
sitecreat --site www.moduleslink.com content list --type product

# View details
sitecreat --site www.moduleslink.com content show --type product --id test-product

# Edit content
sitecreat --site www.moduleslink.com content edit --type product --id test-product --field title --value "New Title"

# Delete content
sitecreat --site www.moduleslink.com content delete --type product --id test-product

# Publish content
sitecreat --site www.moduleslink.com content publish --type product --id test-product
```

---

## 8. Complete Workflow

Using **www.moduleslink.com** as an example:

### Step 1: Initialize Site

```bash
sitecreat init --name www.moduleslink.com --type industrial-b2b
```

**Description**: Creates `sites/moduleslink/` directory structure, including configuration files, default content, translation files.

### Step 2: Clone Template from Target Website

```bash
sitecreat template clone --url https://www.moduleslink.com
```

**Description**: 
- Crawls target website home page + sub-pages (depth 2)
- Extracts inline CSS + external CSS
- Analyzes color scheme (primary/accent/background/text colors)
- Analyzes typography (font/font-size/line-height/font-weight)
- Analyzes layout (container width/Grid/Flexbox)
- Detects UI components (navigation/Hero/card/form/FAQ/footer, etc.)
- Generates template files: index.html + style.css + product.html + contact.html + report.md

**Output Example**:
```
Template cloned successfully!
  ID: clone-a1b2c3d4
  Name: moduleslink
  Source: https://www.moduleslink.com
  Path: data/templates/clone-a1b2c3d4
  Sub-pages: 3
  Files: template.yaml, style.css, index.html, product.html, contact.html, report.md

Design Analysis Summary:
  Primary Color: #0f2c4d
  Accent Color: #e85d2f
  Font: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif
  Components: navbar, hero, card, grid, form, table, faq, footer, button, badge, stats
```

### Step 3: Install Template to Site

```bash
sitecreat --site www.moduleslink.com template apply --id clone-a1b2c3d4
```

**Description**:
- Copies template files to `sites/moduleslink/templates/local/`
- Updates `design.template` configuration in `config/settings.yaml`
- Updates site color scheme `config/design-system.yaml`

### Step 4: Build Website

```bash
sitecreat --site www.moduleslink.com build
```

**Description**: Combines content + template + translation → generates final HTML files to `sites/moduleslink/output/`

### Step 5: Local Preview

```bash
sitecreat --site www.moduleslink.com serve
```

**Description**: Starts local HTTP server (default port 3000), access via browser at `http://localhost:3000`

### Step 6: SEO Optimization

```bash
sitecreat --site www.moduleslink.com seo optimize
sitecreat --site www.moduleslink.com seo sitemap
sitecreat --site www.moduleslink.com seo robots
```

**Description**: SEO optimization, generate sitemap and robots.txt

### Step 7: Multi-language Support

```bash
sitecreat --site www.moduleslink.com i18n enable zh de ja fr es ru ar
sitecreat --site www.moduleslink.com i18n translate --all
```

**Description**: Enable multi-language support and translate content

### Step 8: Validation

```bash
sitecreat --site www.moduleslink.com validate all
```

**Description**: Full validation suite (SEO, accessibility, links, responsive)

### Step 9: Deploy to Production

```bash
sitecreat --site www.moduleslink.com deploy check
sitecreat --site www.moduleslink.com deploy auto --server prod
```

**Description**: Deploys to production server via rsync/sftp/s3 (requires server info configured in credentials.yaml)

### Step 10: Start Web CMS (Optional)

```bash
sitecreat --site www.moduleslink.com cms start
sitecreat --site www.moduleslink.com cms user-add --username admin --password secure123 --role admin
```

**Description**: Start Web CMS for content management, access at http://localhost:8080

### Step 11: SEO Submission

```bash
sitecreat --site www.moduleslink.com seo submit
```

**Description**: Submits sitemap to Google/Bing/Baidu (requires platform API Keys configured in credentials.yaml)

---

## 9. Command Reference

> **Test Status**: All commands below have been verified through automated testing, 100% coverage.

### 9.1 Core Commands

```bash
# Initialize site
sitecreat init --name <name> [--type industrial-b2b] [--languages en,zh,de,fr,es,ru,ar]

# Build website
sitecreat --site <name> build [--incremental] [--force] [--perfect]

# Local preview
sitecreat --site <name> serve [--hot] [--port 3000]

# Deploy
sitecreat --site <name> deploy [--server production] [--auto]

# Validate
sitecreat --site <name> validate [--all]

# Clean
sitecreat [--site <name>] clean [--target {output,cache,pycache,all}]
  --site <name>    Specify site (cleans all sites by default, global option)
  --target output  Clean build output directory
  --target cache   Clean cache directory
  --target pycache Clean Python cache
  --target all     Clean all (default)

Examples:
  sitecreat clean --target all              # Clean all sites
  sitecreat --site www.moduleslink.com clean --target output  # Clean only specified site's build output
```

### 9.2 Template Commands

```bash
# Clone template from target website (recommended)
sitecreat template clone --url https://www.moduleslink.com [--name my-template] [--depth 2]

# List template library
sitecreat template list [--source cloned] [--type industrial-b2b]

# Preview template
sitecreat template preview --id clone-xxxxxxxx

# Install and set as current template
sitecreat --site <name> template apply --id clone-xxxxxxxx

# Fetch from open source
sitecreat template fetch --source html5up [--name business_01]

# Scrape raw HTML from URL
sitecreat template scrape --url https://moduleslink.com [--name example]

# Search templates
sitecreat template search --keyword industrial

# Delete template
sitecreat template remove --id clone-xxxxxxxx

# View current template
sitecreat --site <name> template current

# List open source template sources
sitecreat template sources
```

### 9.3 AI Model Commands

```bash
# List all available AI models (4 providers × multiple models, includes cost)
sitecreat model list

# Test AI model calls
sitecreat model test --prompt "Hello" --provider google --model gemini-1.5-flash
sitecreat model test --prompt "Write a product description" --provider openai
sitecreat model test --prompt "Translate to German" --provider anthropic --model claude-3-haiku
```

### 9.4 Smart Deploy Commands

```bash
# Smart deploy content from multiple sources
sitecreat --site <name> smart deploy --from-url <URL> [--type product] [--perfect]
sitecreat --site <name> smart deploy --from-text "description text" [--type product] [--perfect]
sitecreat --site <name> smart deploy --from-md <file path> [--type blog] [--perfect]
sitecreat --site <name> smart deploy --from-doc <file path> [--type product] [--perfect]

# List deployed content (includes SEO/i18n/Schema status)
sitecreat --site <name> smart list [--type product|blog|page]

# View smart deploy engine info
sitecreat smart info
```

### 9.5 Generation & Optimization Commands

| Command | Description |
|---------|-------------|
| `generate search-index` | Generate site search index JSON |
| `generate image-sitemap` | Generate image sitemap |
| `generate sitemap` | Generate sitemap |
| `generate robots` | Generate robots.txt |
| `generate error-pages` | Generate error pages (404/500/403) |
| `generate cookie-banner` | Generate Cookie consent banner |
| `generate analytics` | Generate analytics tracking code |
| `generate redirects` | Generate redirect rules |
| `optimize images [--watermark] [--resize]` | Image optimization (WebP/srcset/watermark/multi-size) |
| `optimize css` | CSS optimization (minify/merge) |
| `optimize html` | HTML optimization (minify/Critical CSS) |

### 9.6 Validation Commands

```bash
# Full validation
sitecreat --site www.moduleslink.com validate --all

# Specific validation
sitecreat --site www.moduleslink.com validate --seo
sitecreat --site www.moduleslink.com validate --search     # Search index validation
sitecreat --site www.moduleslink.com validate --images     # Image alt/format validation
sitecreat --site www.moduleslink.com validate --i18n       # Multi-language completeness
```

### 9.7 Configuration Commands

```bash
# View configuration
sitecreat config show
sitecreat config get site.default_language    # Get single config item
sitecreat config credentials                  # Credential status
sitecreat config explain                      # Link rules
```

### 9.8 Leads & CRM Commands

```bash
# Leads management
sitecreat leads list                           # Leads list
sitecreat leads list --status new --score-min 50  # Filter by status and score
sitecreat leads show --id lead_abc123          # Lead details
sitecreat leads score --id lead_abc123         # AI lead scoring
sitecreat leads assign --id lead_abc123 --to sales1  # Assign lead
sitecreat leads followup --id lead_abc123      # Start follow-up sequence
sitecreat leads nurture --id lead_abc123       # Start nurture sequence
sitecreat leads stats --period month           # Leads statistics
sitecreat leads funnel                         # Conversion funnel
sitecreat leads export --format csv            # Export leads data
sitecreat leads import --file leads.yaml       # Import leads data
sitecreat leads crm-sync --platform salesforce # CRM sync
sitecreat leads auto-reply --config            # Auto-reply configuration
```

### 9.9 Revenue Tracking Commands

```bash
# Revenue analysis
sitecreat revenue dashboard                    # Revenue overview dashboard
sitecreat revenue roi --period month --by-channel  # ROI analysis
sitecreat revenue cac --period month           # Customer acquisition cost analysis
sitecreat revenue ltv --period year            # Customer lifetime value
sitecreat revenue channels --period month      # Channel performance comparison
sitecreat revenue funnel --from visitor --to deal  # Conversion funnel analysis
sitecreat revenue optimize --auto-apply-safe   # AI optimization suggestions
sitecreat revenue report --period month --format json  # Revenue report
sitecreat revenue attribution --model data-driven  # Attribution analysis
sitecreat revenue forecast --period quarter    # Revenue forecast
```

### 9.10 Affiliate Marketing Commands

```bash
# Affiliate marketing management
sitecreat affiliate partner-add --name "Partner1" --type affiliate --rate 0.1  # Add partner
sitecreat affiliate partner-list               # Partner list
sitecreat affiliate partner-link --id aff_123  # Generate unique referral link
sitecreat affiliate commission-calculate --period month  # Commission calculation
sitecreat affiliate commission-report --partner aff_123  # Commission report
sitecreat affiliate payout --partner aff_123 --amount 500  # Commission payout
sitecreat affiliate kol-campaign --kol-id kol1 --product prod1  # KOL marketing campaign
sitecreat affiliate dashboard                  # Affiliate performance dashboard
```

### 9.11 Crawler Stealth Commands

```bash
# Anti-detection management
sitecreat stealth check --url https://moduleslink.com   # Detect anti-crawl level
sitecreat stealth scan --url https://moduleslink.com    # Scan protection measures
sitecreat stealth fingerprint-rotate                # Rotate browser fingerprint
sitecreat stealth fingerprint-show                  # Show current fingerprint configuration
sitecreat stealth proxy-status                      # Proxy pool status
sitecreat stealth proxy-health                      # Proxy IP health check
sitecreat stealth proxy-rotate                      # Manually rotate proxy IP
sitecreat stealth proxy-add --config '{"name":"proxy1","type":"residential"}'  # Add proxy
sitecreat stealth cleanup                           # Erase all crawler traces
sitecreat stealth honeypot-check --url https://moduleslink.com  # Honeypot detection
sitecreat stealth test --url https://moduleslink.com    # Test anti-detection effectiveness
sitecreat stealth report                            # Anti-detection effectiveness report
```

### 9.12 Smart Push Adapt Commands

```bash
# Push adaptation management
sitecreat push-adapt analyze --all               # Analyze all platform profiles
sitecreat push-adapt analyze --platform linkedin  # Analyze specific platform
sitecreat push-adapt match --content "article1" --platform twitter  # Content-platform matching
sitecreat push-adapt generate --content "content text" --platform linkedin  # Generate adapted version
sitecreat push-adapt generate --content "content text" --all  # Generate all platform versions
sitecreat push-adapt score --content "content text"   # Credibility scoring
sitecreat push-adapt score --content "content text" --fix  # Credibility scoring + AI correction
sitecreat push-adapt schedule --content "article1" --platform linkedin  # Smart scheduling
sitecreat push-adapt schedule --auto             # Fully automatic push scheduling
sitecreat push-adapt track --campaign "summer2026"  # Track push effectiveness
sitecreat push-adapt optimize --platform linkedin  # Optimize push strategy
sitecreat push-adapt report --period month       # Push adaptation effectiveness report
```

### 9.13 One-Click Site Creation Commands (clone)

```bash
# Crawl target website via sitemap_index.xml to create new site
sitecreat clone from-url --name www.moduleslink.com --url <sitemap_index.xml URL> [--site-type industrial-b2b] [--languages en] [--no-build]

# Scan local directory to create new site
sitecreat clone from-local --name www.moduleslink.com --path <local directory> [--site-type industrial-b2b] [--languages en] [--no-build]

# View clone task status
sitecreat clone status --name www.moduleslink.com
```

### 9.14 Crawl Commands

```bash
# Crawl via sitemap_index.xml and save content to existing site
sitecreat --site www.moduleslink.com crawl sitemap --url <sitemap_index.xml URL> [--save-content] [--no-fetch]

# Crawl website
sitecreat --site www.moduleslink.com crawl fetch --url <URL> [--depth 3]

# Competitor analysis
sitecreat crawl competitor --url <URL>

# Anti-detection assessment
sitecreat crawl stealth --url <URL>

# Push adaptation
sitecreat crawl push-adapt --url <URL>
```

### 9.15 Content Management Commands

```bash
# Create content
sitecreat --site www.moduleslink.com content create --type <type> --slug <slug> --title <title> [--description <description>] [--content <body>] [--tags <tags>]

# List content
sitecreat --site www.moduleslink.com content list [--type <type>] [--status <status>] [--category <category>]

# View details
sitecreat --site www.moduleslink.com content show --type <type> --id <ID>

# Edit content
sitecreat --site www.moduleslink.com content edit --type <type> --id <ID> --field <field> --value <value>

# Delete content
sitecreat --site www.moduleslink.com content delete --type <type> --id <ID> [--force]

# Publish/unpublish
sitecreat --site www.moduleslink.com content publish --type <type> --id <ID>
sitecreat --site www.moduleslink.com content unpublish --type <type> --id <ID>

# Add product (interactive/AI completion)
sitecreat --site www.moduleslink.com content add-product

# Add blog
sitecreat --site www.moduleslink.com content add-blog

# Batch import products
sitecreat --site www.moduleslink.com content import-products

# AI content optimization
sitecreat --site www.moduleslink.com content ai-optimize --type <type> --id <ID>

# Submit for review
sitecreat --site www.moduleslink.com content submit-review --type <type> --id <ID>

# Approve/reject review
sitecreat --site www.moduleslink.com content approve --type <type> --id <ID>
sitecreat --site www.moduleslink.com content reject --type <type> --id <ID>

# View review queue
sitecreat --site www.moduleslink.com content review-queue

# Content statistics
sitecreat --site www.moduleslink.com content stats

# Export content
sitecreat --site www.moduleslink.com content export [--type <type>]

# Batch update
sitecreat --site www.moduleslink.com content batch-update --type <type> --field <field> --value <value>

# Archive/reorder/feature
sitecreat --site www.moduleslink.com content archive --type <type> --id <ID>
sitecreat --site www.moduleslink.com content reorder --type <type> --id <ID> --order <order>
sitecreat --site www.moduleslink.com content feature --type <type> --id <ID>
```

### 9.16 Design System Management Commands

```bash
# List design systems
sitecreat design list

# Apply design system
sitecreat design apply --name <design system name>

# Export design system
sitecreat design export

# Import design system
sitecreat design import --file <design system file>

# Preview design system
sitecreat design preview
```

### 9.17 Template Library Management Commands

```bash
# List template library
sitecreat template list

# Search templates
sitecreat template search --keyword <keyword>

# Preview template
sitecreat template preview --id <template ID>

# Apply template
sitecreat template apply --id <template ID>

# Install template
sitecreat template install --id <template ID>

# Delete template
sitecreat template remove --id <template ID>

# View current template
sitecreat template current

# Clone template
sitecreat template clone --url <target website URL>

# Fetch open source template
sitecreat template fetch --source <source>

# Scrape raw HTML
sitecreat template scrape --url <URL>

# List template sources
sitecreat template sources
```

### 9.18 Browser Adaptation Commands

```bash
# Browser compatibility audit
sitecreat browser audit

# Auto-fix compatibility issues
sitecreat browser fix
```

### 9.19 Operations Management Commands

```bash
# Operations management
sitecreat ops status                     # View operations status
sitecreat ops backup                     # Backup site
sitecreat ops restore --file <backup file>  # Restore site
sitecreat ops monitor                   # Monitor status
sitecreat ops scale --up                # Scale up
sitecreat ops scale --down              # Scale down
```

### 9.20 Fix Tool Commands

```bash
# Fix local website source directory
sitecreat fix --dir <directory path> [--site-type <type>] [--languages <languages>]

# View fix configuration
sitecreat fix config
```

### 9.21 Migration Commands

```bash
# Migrate old site content
sitecreat --site www.moduleslink.com migrate from-url --url <old site URL> [--type <content type>]

# Migrate local content
sitecreat --site www.moduleslink.com migrate from-local --dir <directory> [--type <content type>]

# View migration status
sitecreat --site www.moduleslink.com migrate status
```

### 9.22 Color Adaptation Commands

```bash
# Color cultural adaptation audit
sitecreat color audit

# Color optimization
sitecreat color optimize

# View color configuration
sitecreat color config
```

### 9.23 Layout Adaptation Commands

```bash
# Layout adaptation configuration
sitecreat layout config

# Layout optimization
sitecreat layout optimize

# Regional layout adaptation
sitecreat layout regional
```

### 9.24 GEO Optimization Commands

```bash
# GEO generative engine optimization
sitecreat geo optimize

# GEO configuration
sitecreat geo config

# GEO location testing
sitecreat geo test
```

### 9.25 Revenue Analysis Commands

```bash
# Revenue analysis report
sitecreat revenue report --period month

# Revenue forecast
sitecreat revenue forecast

# ROI analysis
sitecreat revenue roi

# Conversion analysis
sitecreat revenue conversion
```

### 9.26 Affiliate Marketing Commands

```bash
# Partner management
sitecreat affiliate list                 # Partner list
sitecreat affiliate add --name <name>    # Add partner
sitecreat affiliate remove --id <ID>     # Remove partner

# Commission management
sitecreat affiliate commission --id <ID>

# Performance report
sitecreat affiliate report --period month
```

### 9.27 Rule Engine Commands

```bash
# Rule engine management
sitecreat rule list                      # Rule list
sitecreat rule show --id <rule ID>        # Rule details
sitecreat rule create --config <config>    # Create rule
sitecreat rule update --id <rule ID> --config <config>
sitecreat rule delete --id <rule ID>      # Delete rule
sitecreat rule enable --id <rule ID>      # Enable rule
sitecreat rule disable --id <rule ID>     # Disable rule

# AI adaptive rule engine
sitecreat rules analyze                  # Rule analysis
sitecreat rules optimize                 # Rule optimization
sitecreat rules sync                     # Rule synchronization
sitecreat rules test                     # Rule testing
```

### 9.28 Daemon Commands

```bash
# Start daemon
sitecreat daemon start

# Stop daemon
sitecreat daemon stop

# Restart daemon
sitecreat daemon restart

# View status
sitecreat daemon status

# View logs
sitecreat daemon log

# Configuration management
sitecreat daemon config
```

### 9.29 Global Options

| Option | Description | Example |
|--------|-------------|---------|
| `--site` | Specify site | `--site www.moduleslink.com` |
| `--lang` | Specify language | `--lang de` |
| `--region` | Specify region | `--region cn` |
| `--debug` | Debug mode (no AI) | `--debug` |
| `--no-ai` | Local execution only | `--no-ai` |
| `--dry-run` | Dry run | `--dry-run` |
| `--verbose` | Verbose output | `--verbose` |
| `--quiet` | Quiet mode | `--quiet` |
| `--config` | Specify config file | `--config custom.yaml` |
| `--format` | Output format | `--format json` |
| `--perfect` | Perfect mode | `--perfect` |
| `--auto` | Fully automatic | `--auto` |

### 9.30 Global Commands (no --site required)

The following commands are global and don't require the `--site` parameter:

| Command | Description |
|---------|-------------|
| `system` | System tools |
| `dev` | Development tools |
| `plugin` | Plugin management |
| `ai` | AI interface |
| `model` | AI model management |
| `hybrid` | Local-AI hybrid execution |
| `cicd` | CI/CD integration |
| `config` | Configuration management |
| `audit` | Operation audit |
| `gsc` | Google Search Console |
| `cms` | Web CMS management |
| `server` | Server management |
| `daemon` | 24/7 daemon |
| `clean` | Clean build artifacts |
| `design` | Design system management |
| `template` | Template library management |
| `stealth` | Smart crawler anti-detection |
| `update` | Old site incremental update |

### 9.31 Web CMS Commands

SiteCreat includes a built-in Web CMS backend for content management:

```bash
# Start CMS server
sitecreat --site <name> cms start [--port 8080] [--host 127.0.0.1] [--https] [--foreground]

# Stop CMS server
sitecreat --site <name> cms stop

# Check CMS status
sitecreat --site <name> cms status

# User management
sitecreat --site <name> cms user-add --username <name> --password <pass> [--role admin|editor|viewer] [--email <email>]
sitecreat --site <name> cms user-list
sitecreat --site <name> cms user-remove --username <name>
sitecreat --site <name> cms user-role --username <name> --role <role>
sitecreat --site <name> cms password-reset --username <name> --password <pass>

# API Key management
sitecreat --site <name> cms api-keygen --name <name> [--role admin|editor|viewer]
sitecreat --site <name> cms api-keys
sitecreat --site <name> cms api-revoke --key-id <id>

# Roles and permissions
sitecreat --site <name> cms roles
sitecreat --site <name> cms permissions --role <role>

# Dashboard and audit
sitecreat --site <name> cms dashboard
sitecreat --site <name> cms audit-log [--limit 50] [--action <action>]
sitecreat --site <name> cms routes
```

#### CMS Execution Flow

| Step | Command | Description |
|------|---------|-------------|
| 1 | `cms start` | Start CMS server on port 8080 |
| 2 | `cms user-add` | Add admin user |
| 3 | Access Web UI | Open http://localhost:8080 in browser |
| 4 | Manage content | Use CMS to create/edit content |
| 5 | `cms stop` | Stop CMS server when done |

#### CMS Roles

| Role | Permissions |
|------|-------------|
| `admin` | Full access to all features |
| `editor` | Content editing permissions |
| `viewer` | Read-only access |

---

## 10. FAQ

### Q: "Fetch failed" error when cloning template

**A**: Possible reasons:
1. Target website is unreachable (check URL)
2. Network timeout (add `--depth 1` to crawl only home page)
3. Target website has anti-crawl measures (configure proxy credentials in credentials.yaml under crawl section)

### Q: What's the difference between clone and scrape

**A**: 
- `clone`: Analyzes target website's colors/typography/layout/components, then **regenerates** a clean template. Output includes home page + product page + contact page + analysis report. Recommended.
- `scrape`: Directly **saves raw HTML**. If target website uses frameworks like React/Vue, saved content may be empty shells with JS placeholders. Not recommended.

### Q: Which one takes effect, credentials.yaml or credentials.example.yaml

**A**: This tool has only one file: `config/credentials.yaml`. Edit this file directly to fill in API Keys.

### Q: Where did the .sitecreat.yaml file go

**A**: There is no `.sitecreat.yaml` in the project root. The only configuration file is `config/settings.yaml`.

### Q: How to customize generated templates

**A**: After templates are installed to `sites/<name>/templates/local/`, you can directly edit the HTML and CSS files there. Rebuild after modification.

### Q: Why aren't there three subdirectories in the template directory

**A**: Template directory uses flat structure. All templates are placed directly under `data/templates/`, one directory per template. No more distinction between builtin/fetched/inspired subdirectories. Source information is recorded in each template's `template.yaml` under the `source` field.

### Q: How to configure Google Gemini

**A**: Add `google_api_key` in `config/credentials.yaml`:
```yaml
ai:
  google_api_key: ${GOOGLE_API_KEY}  # Or directly fill in API Key
```
Google Gemini is called via REST API, no additional SDK required, only `requests` package (already in requirements.txt). Get API Key: https://makersuite.google.com/app/apikey

### Q: Which document formats does smart deploy support

**A**: Supports 4 formats:
- `.txt` — Built-in support, no additional dependencies
- `.pdf` — Requires `PyPDF2`: `pip install PyPDF2`
- `.doc/.docx` — Requires `python-docx`: `pip install python-docx`
- `.xls/.xlsx` — Requires `openpyxl`: `pip install openpyxl`

No error will be thrown when dependencies are not installed, a prompt message will be returned.

### Q: What does --perfect mode do

**A**: The `--perfect` flag enables 7 automatic optimization steps:
1. Auto-generate and truncate SEO meta_description (≤160 characters)
2. Title length optimization (≤60 characters)
3. Slug normalization (remove duplicate hyphens)
4. Add SEO fields (robots/OG type/canonical)
5. Multi-language preparation marker (i18n status=pending)
6. Schema.org structured data (Product/BlogPosting/WebPage)
7. Content quality check (too short warning)

### Q: What to do when AI model calls fail

**A**: ModelHub has automatic fallback mechanism, tries in the following order:
```
OpenAI → Google Gemini → Anthropic → Local (Ollama)
```
Only providers with configured API Keys are used. If all providers fail, original error message will be returned. Use `sitecreat model test` command to quickly verify model availability.

### Q: What's the difference between clone from-url and crawl sitemap

**A**: 
- `clone from-url`: **Creates a new site**. Crawls all page content from sitemap, automatically categorizes and saves, initializes site directory structure and builds static pages. Complete one-click site creation workflow.
- `crawl sitemap`: **Adds content to an existing site**. Crawls sitemap content and saves to existing site's content directory, doesn't create new site or build.

### Q: Does clone from-url require the target website's sitemap_index.xml

**A**: Yes, `clone from-url` requires the target website's sitemap_index.xml URL. If the target website only has a single sitemap.xml (no sitemap_index.xml), you can use that URL directly.

### Q: Which file types does clone from-local support

**A**: Supports the following file types:
- HTML: `.html`, `.htm`
- Markdown: `.md`, `.markdown`
- Static assets: `.css`, `.js`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.svg`, `.webp`

### Q: How are crawled contents categorized

**A**: Automatically categorized based on URL path:
- `/products/` or `/product/` → product
- `/blog/` → blog
- `/solutions/` or `/solution/` → solution
- `/news/` → news
- Other paths → page

### Q: How to view crawled content status

**A**: Use the following commands:
```bash
# View clone status
sitecreat clone status --name www.moduleslink.com

# View content list
sitecreat --site www.moduleslink.com content list --type product
sitecreat --site www.moduleslink.com content list --type blog
```

### Q: "Please specify --site <name>" error

**A**: This error occurs when using commands that require an existing site. Solutions:
- For `clone from-url` / `clone from-local`: These commands **create** new sites, no `--site` parameter needed. Use:
  ```bash
  sitecreat clone from-url --name www.moduleslink.com --url https://www.moduleslink.com
  ```
- For other commands like `build`, `serve`, `seo`: Use `--site` parameter to specify the site:
  ```bash
  sitecreat --site www.moduleslink.com build
  ```
- For `model list`: This command doesn't require `--site`, just run directly:
  ```bash
  sitecreat model list
  ```

### Q: "Site already exists" error

**A**: You're trying to create a site with a name that already exists. Solutions:
```bash
# View existing sites
sitecreat list

# Delete the existing site first
sitecreat clean --site www.moduleslink.com

# Then create/clone again
sitecreat clone from-url --name www.moduleslink.com --url https://www.moduleslink.com
```

### Q: "Missing option '--name'" error when using clone

**A**: The `clone from-url` command requires two mandatory parameters: `--name` and `--url`. Correct usage:
```bash
# ❌ Wrong: missing parameters
sitecreat clone from-url https://www.moduleslink.com

# ❌ Wrong: missing space before --name
sitecreat clone from-url --name www.moduleslink.com

# ✅ Correct
sitecreat clone from-url --name www.moduleslink.com --url https://www.moduleslink.com
```

### Q: "Clone dependencies not available" error

**A**: This error means the `src.sitecreat` package is not properly installed. Ensure:
1. PYTHONPATH includes the project root directory
2. The package is installed in development mode:
   ```bash
   pip install -e .
   ```
3. All required files exist in `src/sitecreat/` directory

### Q: Which commands don't require --site

**A**: The following commands work without specifying `--site`:
- `sitecreat init` — Creates a new site
- `sitecreat clone from-url` — Creates a new site by cloning
- `sitecreat clone from-local` — Creates a new site from local files
- `sitecreat model list` — Lists available AI models
- `sitecreat model test` — Tests AI model calls
- `sitecreat start new` — Interactive wizard for creating sites
- `sitecreat start clone` — Interactive wizard for cloning sites