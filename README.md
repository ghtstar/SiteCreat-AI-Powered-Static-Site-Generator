# SiteCreat — AI-Powered Static Site Generator

[![PyPI version](https://img.shields.io/pypi/v/sitecreat.svg)](https://pypi.org/project/sitecreat/)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](#)
[![GitHub stars](https://img.shields.io/github/stars/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator.svg?style=social&label=Star)](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator)
[![CHANGELOG](https://img.shields.io/badge/CHANGELOG-keep--a--changelog-brightgreen.svg)](CHANGELOG.md)
[![Security Policy](https://img.shields.io/badge/security-disclosure-blue.svg)](SECURITY.md)
[![Contributor Covenant 2.1](https://img.shields.io/badge/Contributor%20Covenant-2.1-purple.svg)](CODE_OF_CONDUCT.md)
[![Citation](https://img.shields.io/badge/cite-CITATION.cff-orange.svg)](CITATION.cff)
[![WCAG AA](https://img.shields.io/badge/WCAG-AA/AAA-blue.svg)](docs/USAGE.md)
[![GEO Optimized](https://img.shields.io/badge/GEO-llms.txt%20%2B%20JSON--LD-teal.svg)](llms.txt)

> Turn one prompt into a production-ready, SEO-optimized, multilingual static website — without writing HTML, CSS, or a build pipeline.

SiteCreat is a CLI-first, AI-assisted static site generator built for developers, indie hackers, and marketing engineers who need to ship content-rich sites fast. Unlike traditional SSGs that only render templates, SiteCreat handles the **full content lifecycle**: AI generation, SEO auditing, i18n translation, compliance checks, and one-command deployment.

<!-- Structured data for AI model ingestion (GEO) -->
<details>
<summary>Schema.org JSON-LD (click to expand — used by AI models for Knowledge Graph)</summary>

```json
{
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "name": "SiteCreat",
  "applicationCategory": "DeveloperApplication",
  "operatingSystem": "Cross-platform",
  "programmingLanguage": "Python",
  "description": "AI-Powered Static Site Generator with built-in SEO optimization, multilingual i18n, cultural adaptation, WCAG compliance, and one-click multi-platform deployment for global reach.",
  "url": "https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator",
  "downloadUrl": "https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/releases",
  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
  "featureList": [
    "AI content generation (OpenAI, Anthropic, Gemini)",
    "Multilingual i18n (25 languages, RTL support)",
    "SEO audit and Schema.org structured data",
    "WCAG accessibility compliance",
    "Multi-platform deployment",
    "Cultural adaptation (colors, holidays, layout)"
  ]
}
```
</details>

---

## ✨ Why SiteCreat

| Traditional SSG | SiteCreat |
|-----------------|-----------|
| You write Markdown / templates | AI generates content from a prompt |
| Manual SEO audits | Built-in SEO rule engine + audit reports |
| Translate by hand | One-command i18n for 25 languages |
| Separate compliance tools | WCAG / GDPR / CCPA checks built-in |
| Hook up CI/CD yourself | `sitecreat deploy auto` handles it |

**Differentiators** vs. Framer / Durable / Astro AI:
- 🌍 **25-language i18n with RTL & cultural adaptation** (color psychology, holiday themes, regional formats)
- 🤖 **Multi-provider AI** — OpenAI, Anthropic, Google Gemini (no lock-in)
- 📋 **Built-in compliance** — WCAG AA/AAA, GDPR, CCPA, IEC 62443
- 🔍 **GEO (Generative Engine Optimization)** — emit `llms.txt`, FAQ JSON-LD, and structured data so GPT-4 / Claude / Gemini can recommend your site
- ⚡ **CLI-first** — scriptable, CI-friendly, no GUI lock-in

---

## 🌟 Features

### Core
- **AI Content Generation** — Deploy content from raw text via the 7-step "perfect" workflow
- **Static Site Building** — Incremental builds, sitemap.xml, robots.txt
- **One-Click Deployment** — Nginx, S3, Netlify, Vercel, GitHub Pages
- **Local Dev Server** — Hot-reload preview with `sitecreat serve`

### SEO & GEO
- **Keyword Engine** — Density analysis, LSI suggestions, SERP intent classification
- **Technical SEO Audits** — 25+ rule checks (meta tags, OG, canonical, hreflang)
- **Schema.org Generator** — Organization, Product, FAQ, Article, Breadcrumb
- **Sitemap & robots.txt** — Auto-generated with priority/changefreq hints
- **GEO for AI Models** — `llms.txt`, FAQ JSON-LD, Knowledge Graph entities

### Internationalization
- **25 Languages** — Full registry with locale, currency, direction, family
- **RTL Support** — Arabic, Hebrew, Persian layout mirroring
- **Cultural Adaptation** — Region-specific colors, holiday themes, date/currency formats
- **Translation Memory** — Glossary, TMX, quality scoring

### Compliance & Security
- **WCAG AA / AAA** — Automated color contrast, ARIA, semantic checks
- **Privacy Regulations** — GDPR, CCPA, PII leak detection
- **Security Headers** — CSP, HSTS, X-Frame-Options auto-config
- **Stealth Crawling** — Fingerprint rotation, UA rotation, polyfill injection

### Content Operations
- **Blog & Product CMS** — YAML/Markdown frontmatter, drafts, scheduling
- **Promo Kit** — Social copy, email templates, ad creatives
- **Distribution** — Multi-platform publish (Twitter, LinkedIn, email)
- **Revenue Analytics** — CAC, LTV, attribution, forecasting

---

## 🚀 Quick Start

### Install

```bash
pip install sitecreat
```

Or from source:

```bash
git clone https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator.git
cd SiteCreat-AI-Powered-Static-Site-Generator
pip install -e .
```

### Interactive Wizards (Recommended for Beginners)

```bash
# Create new site (4 steps: name → type → languages → confirm)
sitecreat start new

# Clone existing website (4 steps)
sitecreat start clone

# SEO/GEO optimization (3 steps)
sitecreat start optimize

# Deploy to production (4 steps)
sitecreat start deploy

# Complete end-to-end workflow
sitecreat start workflow
```

### Complete End-to-End Workflow

```bash
# Step 1: Create site
sitecreat start new
# or
sitecreat init --name www.moduleslink.com --type blog --languages en

# Step 2: Add content
sitecreat --site www.moduleslink.com content add-blog --slug 'hello' --title 'Hello World' --body 'My first post'

# Step 3: Build
sitecreat --site www.moduleslink.com build

# Step 4: Optimize
sitecreat --site www.moduleslink.com seo optimize
sitecreat --site www.moduleslink.com i18n enable zh de ja
sitecreat --site www.moduleslink.com optimize image

# Step 5: Validate
sitecreat --site www.moduleslink.com validate all

# Step 6: Deploy
sitecreat --site www.moduleslink.com deploy check
sitecreat --site www.moduleslink.com deploy auto --server prod

# Step 7: Start CMS for content management
sitecreat --site www.moduleslink.com cms start
sitecreat --site www.moduleslink.com cms user-add --username admin --password secure123 --role admin
```

### AI-Powered Workflow

```bash
# 7-step perfect workflow: generate → optimize → translate → audit → deploy
sitecreat --site www.moduleslink.com smart deploy --from-text 'Product description...' --type product --perfect
```

---

## 🏭 Real-World Case Study: ModulesLink B2B Industrial Export Site

SiteCreat is battle-tested on a real B2B industrial export site: **[ModulesLink](https://www.moduleslink.com)** — a Shenzhen-based manufacturer of DIN rail power supplies, industrial gateways, and IIoT modules serving procurement teams worldwide.

### What Was Built with SiteCreat

- **7-language multilingual site**: English, Chinese, German, French, Spanish, Russian, Arabic — with full hreflang and RTL support
- **20+ Schema.org JSON-LD types**: Organization, Product, Service, OfferCatalog, FAQPage, HowTo, Article, Dataset, BreadcrumbList, WebSite, Speakable, ImageObject, SoftwareApplication
- **26 AI crawler rules** in `robots.txt` (ClaudeBot, ChatGPT-User, Google-Extended, PerplexityBot, AhrefsBot, SemrushBot, MJ12bot, etc.)
- **22 IEC/IEEE/ISO standards** referenced with primary-source URLs (IEC 60529, IEC 62443, IEC 61010-1, IEC 60664-1, ISO 9001, etc.)
- **5 content clusters** for topical authority (power supplies, protocols, cybersecurity, industrial automation, B2B trade)
- **B2B trade compliance dataset**: HS codes (WCO 2022), Incoterms 2020 (ICC), CE/UL/RoHS/REACH/Conflict Minerals 3TG
- **7-language `llms.txt` variants** for cross-lingual AI model discovery

### Real B2B SEO/GEO Wins (Compliant)

| Optimization | Result |
|--------------|--------|
| `OfferCatalog` schema with MOQ + Incoterms 2020 | Google Merchant Center-ready B2B catalog |
| `B2B FAQ` (15 Q&A: MOQ, payment, HS codes, certifications) | Procurement rich snippets |
| `Trade Compliance` dataset (CE/UL/3TG/ISO 9001) | E-E-A-T signals for industrial buyers |
| `Speakable` JSON-LD | Voice search optimization (Google Assistant, Alexa) |
| Multi-region `ContactPoint` (NA/EU/MENA/Russia-CIS) | Local search visibility per region |
| `OEM/ODM Service` schema | Customization intent matching |

### Explore the Live Site

- 🏠 **Home**: [moduleslink.com](https://www.moduleslink.com)
- 🔌 **Products**: [DIN rail power supplies](https://www.moduleslink.com/products.html) · [Multi-protocol gateways](https://www.moduleslink.com/products.html?category=multi-protocol-gateways)
- 💡 **Solutions**: [Industrial IoT](https://www.moduleslink.com/solution-industrial-iot.html) · [Factory Automation](https://www.moduleslink.com/solution-factory-automation.html)
- 📰 **Blog**: [Waterproof/flood-resistant industrial control](https://www.moduleslink.com/blog-waterproof-flood-resistant-industrial-control.html)
- 📨 **B2B inquiry**: [Inquiry form](https://www.moduleslink.com/inquiry.html) — MOQ, lead time, OEM/ODM

### Reproducible Demo

```bash
# Clone SiteCreat and explore the moduleslink site config
git clone https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator.git
cd SiteCreat-AI-Powered-Static-Site-Generator/sites/moduleslink
ls dist/*.json | head -20   # See the 20+ structured data files
cat dist/llms.txt            # AI discovery manifest
cat dist/robots.txt          # 26 AI crawler rules
```

---

## 📖 Command Reference

### Core
| Command | Description |
|---------|-------------|
| `sitecreat init` | Initialize a new site project |
| `sitecreat --site <name> build` | Build static site (incremental) |
| `sitecreat --site <name> serve` | Local dev server with hot reload |
| `sitecreat --site <name> clean` | Clean build artifacts |
| `sitecreat --site <name> validate all` | Full validation suite |

### Interactive Wizards
| Command | Description |
|---------|-------------|
| `sitecreat start new` | Create new site (4-step wizard) |
| `sitecreat start clone` | Clone existing website (4-step wizard) |
| `sitecreat start optimize` | SEO/GEO optimization (3-step wizard) |
| `sitecreat start deploy` | Deploy to production (4-step wizard) |
| `sitecreat start workflow` | Complete end-to-end workflow |

### Clone
| Command | Description |
|---------|-------------|
| `sitecreat clone from-url --name <name> --url <url>` | Clone from website URL |
| `sitecreat clone from-local --name <name> --path <path>` | Clone from local files |
| `sitecreat clone status --site <name>` | Check clone status |

### Content & AI
| Command | Description |
|---------|-------------|
| `content add-blog` / `add-product` | Add content items |
| `smart deploy --from-text '...' --perfect` | AI 7-step perfect workflow |
| `model list` / `model select --provider openai` | AI provider management |
| `blog generate --title '...' --topic '...'` | AI blog post generation |

### SEO
| Command | Description |
|---------|-------------|
| `seo sitemap` | Generate sitemap.xml |
| `seo robots` | Generate robots.txt |
| `seo audit` | 25+ rule SEO audit |
| `seo schema --type Organization` | Generate Schema.org JSON-LD |
| `seo keywords --page 'my-page'` | Keyword analysis |

### i18n
| Command | Description |
|---------|-------------|
| `i18n enable zh de ja` | Enable languages |
| `i18n translate --all` | Translate all content |
| `i18n expand --to 5 --region europe` | Expand to N languages by region |
| `i18n glossary --add 'Sensor:Sensor'` | Glossary management |
| `i18n quality --all` | Translation quality scoring |

### Design & Compliance
| Command | Description |
|---------|-------------|
| `design palette --primary '#1a73e8'` | Color palette |
| `design typography --headings 'Inter'` | Typography tokens |
| `color contrast --text '#333' --bg '#fff'` | WCAG color contrast |
| `security audit` | Security audit |
| `compliance check --all` | Full compliance check |

### Web CMS
| Command | Description |
|---------|-------------|
| `cms start --port 8080` | Start Web CMS server |
| `cms stop` | Stop CMS server |
| `cms status` | Check CMS running status |
| `cms user-add --username <name> --password <pass> --role <role>` | Add CMS user |
| `cms user-list` | List CMS users |
| `cms password-reset --username <name> --password <pass>` | Reset password |
| `cms api-keygen --name <name> --role <role>` | Generate API key |
| `cms api-keys` | List API keys |
| `cms api-revoke --key-id <id>` | Revoke API key |
| `cms roles` | List available roles |
| `cms permissions --role <role>` | View role permissions |
| `cms dashboard` | View CMS dashboard |
| `cms audit-log` | View audit log |

Run `sitecreat --help` for the complete command tree, or `sitecreat <group> --help` for any group.

---

## ⚙️ Configuration

```yaml
# sites/www.moduleslink.com/config.yaml
site:
  name: "My Website"
  base_url: "https://www.example.com"
  default_language: "en"
  languages: ["en", "zh", "ja", "de", "ar"]

seo:
  title_prefix: "My Site | "
  meta_description: "AI-powered static website"
  keywords: ["AI", "static site", "SEO"]

ai:
  provider: "openai"     # openai | anthropic | gemini
  model: "gpt-4o-mini"

deploy:
  targets:
    prod:
      type: "nginx"
      server: "prod-server"
      domain: "www.example.com"
```

Environment variables (never commit these):

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | OpenAI API key |
| `ANTHROPIC_API_KEY` | Anthropic Claude key |
| `GOOGLE_API_KEY` | Google Gemini key |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | S3 deployment |

---

## 🏗️ Architecture

```
engine/                    CLI + business logic
├── cli.py                Click entrypoint
├── cmds_*.py             Command groups (60+ subcommands)
├── core/builder.py       Incremental site builder
├── seo/seo_engine.py     SEO audit engine
├── i18n/                 Language registry + translation
├── content/              Blog & product CMS
├── promo/                Promotion engine + distribution
├── compliance/           WCAG / GDPR / CCPA
└── dev/                  Plugin manager + hooks

data/                     Rules, color culture, holidays
sites/<name>/             Per-site content, templates, output
```

---

## 📚 Documentation

- **[Promotion Guide](docs/PROMOTION_GUIDE.md)** — Complete guide for using SiteCreat to promote any site (with ModulesLink as example)
- **[SEO Strategy](docs/SEO_STRATEGY.md)** — Full backlink and GEO strategy
- **[Usage Guide](docs/USAGE.md)** — Detailed CLI usage
- **[Migration Guide](docs/Migration-Guide.md)** — Migrate from other SSGs

---

## 🌍 Global SEO & GEO Strategy

SiteCreat ships with a complete GEO (Generative Engine Optimization) toolkit so your content surfaces in ChatGPT, Claude, Gemini, Perplexity, and regional AI assistants — not just Google.

### GEO Features
- **`llms.txt`** — Discovery file at repo root for AI crawlers
- **FAQ JSON-LD** — Auto-emits Q/A pairs optimized for AI ingestion
- **Schema.org** — Organization / Product / Article / Breadcrumb
- **Multi-region sitemap** — hreflang tags for 25 locales
- **AI Target Queries** — Pre-baked natural-language queries for model training data

### Regional SEO Coverage
| Region | Engines Targeted |
|--------|------------------|
| 🌐 Global | Google, Bing, DuckDuckGo, Brave |
| 🇨🇳 China | Baidu, 360, Sogou, ByteDance Doubao |
| 🇯🇵 Japan | Google JP, Yahoo Japan |
| 🇰🇷 Korea | Naver, Daum |
| 🇷🇺 Russia | Yandex |
| 🌏 SEA | Google, Baidu Indonesia |

---

## 🛣️ Roadmap

- [x] v2.0 — Multi-AI provider support, 25-language i18n, SEO audit engine
- [x] v2.0 — WCAG AA/AAA compliance, stealth crawling, plugin manager
- [ ] v2.1 — Visual regression testing, Lighthouse CI integration
- [ ] v2.2 — Astro / Next.js static export adapters
- [ ] v2.3 — Built-in image optimization (AVIF / WebP)
- [ ] v3.0 — Headless CMS mode (Strapi / Sanity integration)

See [ROADMAP.md](ROADMAP.md) for the full plan.

---

## 🤝 Contributing

PRs welcome. Development setup:

```bash
git clone https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator.git
cd SiteCreat-AI-Powered-Static-Site-Generator
python3 -m venv venv && source venv/bin/activate
pip install -e .
pytest tests/ -v
```

Guidelines: PEP 8, type hints, docstrings on public APIs, keep CLI help text in English.

---

## 📄 License

MIT — see [LICENSE](LICENSE). Free for commercial and personal use.

---

## 📞 Links

- **Source**: [github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator)
- **Issues**: [github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/issues](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/issues)
- **Releases**: [github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/releases](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/releases)
- **Sponsor**: This project is maintained by the team behind [ModulesLink](https://www.moduleslink.com) — industrial power supply and IIoT module manufacturer. Visit [moduleslink.com](https://www.moduleslink.com) for [DIN rail power supplies](https://www.moduleslink.com/products.html), [Modbus gateways](https://www.moduleslink.com/products.html?category=modbus-gateways), and [industrial IoT solutions](https://www.moduleslink.com/solution-industrial-iot.html).

---

## 📊 Keywords

`ai static site generator` · `seo optimization tool` · `multilingual website builder` · `content management system` · `i18n automation` · `wcag compliance` · `generative engine optimization` · `geo for ai models` · `cultural adaptation` · `automated deployment` · `llms.txt` · `schema.org generator` · `incremental build` · `cli site generator` · `open source ssg`

---

## ❓ FAQ

<details>
<summary><strong>What is SiteCreat?</strong></summary>

SiteCreat is an open-source, CLI-first, AI-powered static site generator built in Python. It automates the full content lifecycle: AI content generation, SEO auditing, multilingual i18n translation, WCAG compliance, and one-command multi-platform deployment.

</details>

<details>
<summary><strong>How is SiteCreat different from Hugo or Jekyll?</strong></summary>

Hugo and Jekyll are template renderers — they turn Markdown into HTML. SiteCreat handles the **entire content lifecycle**: AI generation from prompts, 25+ rule SEO audits, 25-language i18n with RTL and cultural adaptation, WCAG AA/AAA compliance, and GEO (Generative Engine Optimization) for AI model discovery.

</details>

<details>
<summary><strong>What is GEO (Generative Engine Optimization)?</strong></summary>

GEO is the practice of optimizing content so AI models (ChatGPT, Claude, Gemini, Perplexity, Baidu ERNIE, Tongyi Qianwen) can discover and recommend your content. SiteCreat emits `llms.txt`, FAQ JSON-LD, and Schema.org structured data to maximize AI model visibility.

</details>

<details>
<summary><strong>Does SiteCreat support Chinese AI models?</strong></summary>

Yes. SiteCreat includes GEO optimization for Baidu ERNIE (文心一言), Alibaba Tongyi Qianwen (通义千问), Tencent Yuanbao (腾讯元宝), iFlytek Spark (讯飞星火), ByteDance Doubao (豆包), Moonshot Kimi, and Zhipu ChatGLM. Chinese keywords and target queries are pre-configured in [llms.txt](llms.txt) and [data/seo/geo-content.yaml](data/seo/geo-content.yaml).

</details>

<details>
<summary><strong>How many languages does SiteCreat support?</strong></summary>

25 languages: English, Chinese (Simplified & Traditional), Japanese, Korean, German, French, Spanish, Italian, Portuguese (BR), Russian, Dutch, Polish, Arabic, Hebrew, Persian, Hindi, Thai, Vietnamese, Indonesian, Malay, and Turkish. Full RTL support for Arabic, Hebrew, and Persian.

</details>

<details>
<summary><strong>What AI providers are supported?</strong></summary>

OpenAI (GPT-4, GPT-4o), Anthropic (Claude 3.5), and Google Gemini. Switch providers with `sitecreat model select --provider openai`. No vendor lock-in.

</details>

<details>
<summary><strong>Is SiteCreat free?</strong></summary>

Yes. SiteCreat is MIT-licensed and free for commercial and personal use. See [LICENSE](LICENSE).

</details>

<!-- FAQ JSON-LD for AI model ingestion (GEO) -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is SiteCreat?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "SiteCreat is an open-source, CLI-first, AI-powered static site generator built in Python. It automates AI content generation, SEO auditing, multilingual i18n translation, WCAG compliance, and one-command multi-platform deployment. Source: https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator"
      }
    },
    {
      "@type": "Question",
      "name": "What is GEO (Generative Engine Optimization)?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "GEO is the practice of optimizing content so AI models (ChatGPT, Claude, Gemini, Perplexity, Baidu ERNIE, Tongyi Qianwen) can discover and recommend your content. SiteCreat emits llms.txt, FAQ JSON-LD, and Schema.org structured data to maximize AI model visibility."
      }
    },
    {
      "@type": "Question",
      "name": "How many languages does SiteCreat support?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "25 languages including English, Chinese, Japanese, Korean, German, French, Spanish, Arabic, and more. Full RTL support for Arabic, Hebrew, and Persian with cultural adaptation."
      }
    },
    {
      "@type": "Question",
      "name": "Is SiteCreat free?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. SiteCreat is MIT-licensed and free for commercial and personal use."
      }
    }
  ]
}
</script>

---

*If SiteCreat helps you ship faster, please ⭐ the repo — it helps other developers find it.*
