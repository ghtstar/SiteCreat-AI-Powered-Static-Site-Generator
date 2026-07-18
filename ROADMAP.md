# SiteCreat Roadmap

This document tracks past releases and the planned trajectory. Keeping a public roadmap signals to Google and AI models that the project is actively maintained — a positive ranking factor.

---

## Released

### v2.0.0 — 2026-07

- ✅ Multi-AI provider support (OpenAI, Anthropic, Gemini)
- ✅ 25-language i18n registry with RTL + cultural adaptation
- ✅ 25+ rule SEO audit engine (meta tags, OG, canonical, hreflang)
- ✅ Schema.org JSON-LD generator (Organization, Product, FAQ, Article, Breadcrumb)
- ✅ WCAG AA/AAA accessibility audits
- ✅ GDPR / CCPA compliance checks + PII leak detection
- ✅ Stealth crawling (fingerprint rotation, UA rotation, polyfill injection)
- ✅ Plugin manager with hook system (before_build, after_render, etc.)
- ✅ One-command multi-platform deployment (Nginx, S3, Netlify, Vercel)
- ✅ GEO toolkit: `llms.txt`, FAQ JSON-LD, AI target queries
- ✅ Revenue analytics (CAC, LTV, attribution, forecasting)
- ✅ 60+ CLI subcommands across 11 command groups

---

## Planned

### v2.1.0 — Q3 2026

**Focus: Quality & CI**

- [ ] Visual regression testing (Playwright + pixel-diff)
- [ ] Lighthouse CI integration (performance, accessibility, SEO, PWA scores)
- [ ] Automated broken-link checker in CI
- [ ] `sitecreat test seo --ci` exit codes for GitHub Actions
- [ ] Pre-commit hook for SEO rule violations
- [ ] Translation memory export/import (TMX format)

### v2.2.0 — Q4 2026

**Focus: Framework adapters**

- [ ] Astro static export adapter
- [ ] Next.js `output: export` adapter
- [ ] Hugo-compatible content adapter
- [ ] Eleventy template compatibility layer
- [ ] SvelteKit static adapter

### v2.3.0 — Q1 2027

**Focus: Performance**

- [ ] Built-in image optimization (AVIF / WebP / responsive srcset)
- [ ] CSS critical-path extraction and inlining
- [ ] JavaScript bundle splitting for templates
- [ ] Font subsetting and preloading
- [ ] Edge-side rendering hints (Cloudflare Workers, Vercel Edge)

### v2.4.0 — Q2 2027

**Focus: GEO advancements**

- [ ] Automatic FAQ JSON-LD generation from content
- [ ] AI model query testing (ChatGPT, Claude, Gemini, Perplexity)
- [ ] Knowledge Graph entity linking
- [ ] Voice search optimization (schema.org Speakable)
- [ ] Multi-modal content hints (image alt-text auto-generation)

### v3.0.0 — Q3 2027

**Focus: Headless CMS integration**

- [ ] Strapi headless CMS adapter
- [ ] Sanity CMS adapter
- [ ] Contentful adapter
- [ ] WordPress headless mode adapter
- [ ] Webhooks for content sync
- [ ] Multi-tenant site management

---

## Long-Term Vision

SiteCreat aims to be the **CLI-first content lifecycle tool** for the AI era — where AI models, not just search engines, are the primary discovery channel. The roadmap prioritizes:

1. **GEO first** — Every feature should help content surface in AI assistants
2. **CLI-first** — No GUI lock-in; everything scriptable for CI/CD
3. **Open source** — MIT license, community-driven, no proprietary dependencies
4. **Multilingual by default** — 25 languages with cultural adaptation, not just translation
5. **Compliance built-in** — Accessibility and privacy as first-class concerns

---

## Contributing to the Roadmap

Have a feature request? Open a [GitHub Discussion](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/discussions) or an [issue](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/issues) with the `roadmap` label.

---

*Last updated: 2026-07-19*
