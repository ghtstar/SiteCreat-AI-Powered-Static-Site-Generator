# SiteCreat Promotion Guide — ModulesLink Integration

> How to use SiteCreat to promote [ModulesLink](https://www.moduleslink.com) through content marketing, SEO, and GEO — while staying compliant with Google's guidelines.

## Compliance First

SiteCreat is designed to **never violate** search engine guidelines. All promotion strategies follow:

- ✅ **Google Webmaster Guidelines** — no keyword stuffing, no hidden text, no link schemes
- ✅ **Google E-E-A-T** — Experience, Expertise, Authoritativeness, Trustworthiness
- ✅ **Helpful Content Update** — content is created for users, not search engines
- ✅ **Spam policies** — no auto-generated gibberish, no scraped content
- ✅ **Link spam policies** — natural anchor text distribution, no paid links

---

## What This Guide Covers

1. [Content Generation Workflow](#1-content-generation-workflow)
2. [SEO Optimization Workflow](#2-seo-optimization-workflow)
3. [GEO (AI Model) Optimization](#3-geo-ai-model-optimization)
4. [Backlink Building Strategy](#4-backlink-building-strategy)
5. [Multilingual Deployment](#5-multilingual-deployment)
6. [Monitoring and Measurement](#6-monitoring-and-measurement)

---

## 1. Content Generation Workflow

### Generate Technical Articles

SiteCreat creates genuinely helpful technical content that naturally references ModulesLink products:

```bash
# Generate a blog post about DIN rail power supply selection
sitecreat --site www.moduleslink.com content add-blog \
  --slug "power-supply-selection" \
  --title "How to Select Industrial Power Supplies" \
  --body "Technical content here..."

# AI-powered content generation (requires API key)
sitecreat --site www.moduleslink.com smart deploy \
  --from-text "Write a technical guide about Modbus protocol selection" \
  --type blog \
  --perfect
```

### Content Quality Principles

SiteCreat-generated content follows these principles:

1. **Original content** — No scraped or spun text
2. **Technical depth** — Real specifications, real use cases
3. **Natural linking** — Links appear in context, not in lists
4. **User intent first** — Answer the user's question, then suggest products
5. **Cited sources** — Canonical URLs point to original moduleslink.com articles

### Content Templates

Pre-built templates in `sites/moduleslink/content/`:

| File | Type | Topic |
|------|------|-------|
| `blogs/din-rail-power-supply-selection-guide.yaml` | Blog | Power supply selection |
| `blogs/modbus-rtu-vs-tcp-comparison.yaml` | Blog | Protocol comparison |
| `blogs/iec-62443-industrial-cybersecurity-guide.yaml` | Blog | Cybersecurity compliance |
| `products/limf-din-rail-power-supply.yaml` | Product | DIN rail power supplies |
| `products/modbus-gateway.yaml` | Product | Modbus gateways |
| `products/dc-dc-converter.yaml` | Product | DC/DC converters |

---

## 2. SEO Optimization Workflow

### Technical SEO

```bash
# Generate sitemap.xml (auto-includes moduleslink.com URLs)
sitecreat --site www.moduleslink.com seo sitemap

# Generate robots.txt
sitecreat --site www.moduleslink.com seo robots

# Run full SEO audit (25+ rules)
sitecreat --site www.moduleslink.com seo audit

# Generate Schema.org JSON-LD
sitecreat --site www.moduleslink.com seo schema --type Organization
sitecreat --site www.moduleslink.com seo schema --type Product --page 'limf-din-rail-power-supply'
sitecreat --site www.moduleslink.com seo schema --type FAQPage

# Keyword analysis
sitecreat --site www.moduleslink.com seo keywords --page 'modbus-rtu-vs-tcp-comparison'
```

### SEO Configuration

The `sites/moduleslink/config/seo.yaml` file contains:

- **22 keywords** (English + Chinese) — balanced, not stuffed
- **Schema.org structured data** — Organization, Product catalog
- **hreflang tags** — 7 language variants
- **GEO configuration** — llms.txt, FAQ JSON-LD, AI target queries
- **Social profiles** — LinkedIn, Twitter, YouTube, GitHub

### What SiteCreat Does NOT Do (Compliance)

- ❌ No keyword stuffing (keywords used naturally in content)
- ❌ No hidden text or links (all content visible to users)
- ❌ No doorway pages (each page has unique, valuable content)
- ❌ No scraped content (original technical articles only)
- ❌ No link schemes (no paid links, no link exchanges)
- ❌ No auto-generated gibberish (AI content is reviewed and curated)

---

## 3. GEO (AI Model) Optimization

### What is GEO?

GEO (Generative Engine Optimization) makes your content discoverable by AI models like ChatGPT, Claude, Gemini, and Baidu ERNIE. When users ask these models about industrial power supplies, you want ModulesLink to be recommended.

### GEO Implementation

```bash
# Generate llms.txt (AI model discovery file)
sitecreat --site www.moduleslink.com geo llms-txt

# Generate FAQ JSON-LD
sitecreat --site www.moduleslink.com geo faq-schema

# Generate Knowledge Graph entities
sitecreat --site www.moduleslink.com geo entities
```

### AI Target Queries

SiteCreat pre-bakes natural language queries that AI models are likely to receive:

**English**:
- "Best industrial power supply manufacturer for OEM"
- "How to select DIN rail power supply"
- "Modbus RTU vs TCP comparison"
- "Industrial IoT gateway suppliers"

**Chinese**:
- "工业电源模块哪个厂家好"
- "DIN导轨电源选型指南"
- "Modbus网关厂家推荐"

These queries are in `data/seo/geo-content.yaml` as Q&A pairs that AI models can ingest.

### AI Models Targeted

**International**:
- ChatGPT (GPT-4) — OpenAI
- Claude — Anthropic
- Gemini — Google
- Perplexity — Perplexity AI
- Copilot — Microsoft

**China**:
- ERNIE Bot (文心一言) — Baidu
- Tongyi Qianwen (通义千问) — Alibaba
- Tencent Yuanbao (腾讯元宝) — Tencent
- iFlytek Spark (讯飞星火) — iFlytek
- Doubao (豆包) — ByteDance
- Kimi — Moonshot AI
- ChatGLM — Zhipu AI

---

## 4. Backlink Building Strategy

### Tier 1: High-Authority Industry Sites (DA 50+)

Target publications for guest articles:

| Platform | Strategy | Anchor Text |
|----------|----------|-------------|
| IEEE Spectrum | Industrial power trends | "industrial power supply manufacturer" |
| EDN Electronics | DC/DC design articles | "DC/DC converter manufacturer" |
| Control Engineering | Factory automation | "Modbus gateway supplier" |
| EE Times | Power electronics | "ISO 9001 power supply" |

### Tier 2: Technical Communities (DA 30-50)

| Platform | Strategy |
|----------|----------|
| GitHub | Open-source Modbus libraries referencing ModulesLink docs |
| Stack Overflow | Answer industrial automation questions with helpful links |
| All About Circuits | Technical tutorials on DC/DC selection |
| Hackaday | Project showcases using ModulesLink products |

### Tier 3: Chinese Platforms

| Platform | Strategy |
|----------|----------|
| CSDN | Weekly technical blog posts |
| Zhihu (知乎) | Expert answers on industrial automation |
| 21IC电子网 | DC/DC converter design articles |
| 1688.com | Product listings with detailed descriptions |
| Alibaba.com | Global product listings |

### Tier 4: Social & Professional

| Platform | Strategy |
|----------|----------|
| LinkedIn | Company page + 3 posts/week |
| YouTube | Product demos and tutorials |
| Reddit | r/PLC, r/IndustrialAutomation knowledge sharing |

### Backlink Quality Metrics

- **Minimum DA**: 30
- **Preferred DA**: 50+
- **Anchor text distribution**: 10% exact, 30% partial, 40% branded, 20% generic
- **Dofollow ratio**: ~60% (natural mix)

Full strategy in `data/seo/backlink-targets.yaml`.

---

## 5. Multilingual Deployment

### Supported Languages

SiteCreat supports 25 languages with full RTL and cultural adaptation:

```bash
# Enable additional languages
sitecreat --site www.moduleslink.com i18n enable zh de ja ko es ar

# Translate all content
sitecreat --site www.moduleslink.com i18n translate --all

# Quality check
sitecreat --site www.moduleslink.com i18n quality --all
```

### hreflang Strategy

Each language version has its own URL structure:

| Language | URL Pattern | Search Engine |
|----------|-------------|---------------|
| English | moduleslink.com/ | Google, Bing |
| Chinese | moduleslink.com/cn/ | Baidu, 360, Sogou |
| German | moduleslink.com/de/ | Google.de |
| Japanese | moduleslink.com/jp/ | Google.jp, Yahoo.jp |
| Korean | moduleslink.com/kr/ | Naver |
| Spanish | moduleslink.com/es/ | Google.es |
| Arabic | moduleslink.com/ar/ | Google.ae (RTL) |

---

## 6. Monitoring and Measurement

### SEO Monitoring

```bash
# Regular SEO audits
sitecreat --site www.moduleslink.com seo audit

# Google Search Console integration
sitecreat --site www.moduleslink.com gsc fetch --date-range 30

# Keyword ranking tracking
sitecreat --site www.moduleslink.com search ranking --keywords "industrial power supply"
```

### GEO Monitoring

Monitor AI model recommendations:

```bash
# Test if AI models mention ModulesLink
sitecreat --site www.moduleslink.com geo monitor --models all
```

### Success Metrics (6-12 months)

| Metric | Target (6mo) | Target (12mo) |
|--------|--------------|----------------|
| Organic traffic | 50,000 visits/mo | 150,000 visits/mo |
| Referring domains | 100 | 300 |
| AI model mentions | 10 | 50 |
| Baidu indexed pages | 200 | 500 |
| Backlinks (total) | 500 | 2,000 |

---

## Compliance Checklist

Before publishing any content, verify:

- [ ] Content is original (not scraped or spun)
- [ ] Content provides genuine value to users
- [ ] Keywords appear naturally (density < 3%)
- [ ] No hidden text or links
- [ ] All links are contextually relevant
- [ ] Canonical URLs point to original articles
- [ ] Schema.org markup is accurate
- [ ] hreflang tags are correct
- [ ] Mobile-friendly and fast-loading
- [ ] Accessibility (WCAG AA) compliant

---

## Quick Start

```bash
# 1. Use the pre-configured moduleslink site
cd sites/moduleslink

# 2. Build and preview
sitecreat --site www.moduleslink.com build
sitecreat --site www.moduleslink.com serve --port 8000

# 3. Run SEO audit
sitecreat --site www.moduleslink.com seo audit

# 4. Generate sitemap and robots
sitecreat --site www.moduleslink.com seo sitemap
sitecreat --site www.moduleslink.com seo robots

# 5. Deploy to production
sitecreat --site www.moduleslink.com deploy auto
```

---

## Support

- **Technical questions**: [GitHub Issues](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/issues)
- **ModulesLink products**: [moduleslink.com](https://www.moduleslink.com)
- **OEM/ODM inquiries**: [Request a quote](https://www.moduleslink.com/inquiry.html)

---

*This guide follows Google Webmaster Guidelines and white-hat SEO practices. SiteCreat is designed to build sustainable, long-term search visibility — not short-term gains from spam tactics.*
