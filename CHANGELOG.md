# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Multilingual `llms.txt` variants (en, zh, de, fr, es, ru, ar) for cross-lingual AI discovery
- Speakable JSON-LD schema for voice search optimization (Google Assistant, Alexa)
- 7-language hreflang implementation reference for static sites
- B2B procurement FAQ schema (15 Q&A covering MOQ, Incoterms 2020, HS codes, certifications)
- Trade compliance dataset (CE, UL, CB, RoHS, REACH, ISO 9001, IEC 62443, Conflict Minerals 3TG)
- HS Code (WCO Harmonized System 2022) reference dataset for B2B export
- Incoterms 2020 reference dataset with ICC citation
- OEM/ODM Service schema for B2B customization
- OfferCatalog schema with multi-currency, multi-Incoterm B2B catalog
- Content cluster strategy (5 clusters, 22 cluster pages, hub-and-spoke internal linking)

### Changed
- Expanded `robots.txt` to 26 User-agents (14 AI crawlers + 8 search tools + 3 SEO backlink tools + default)
- Enhanced `organization.json` with multi-region ContactPoint (NA/EU/MENA/Russia-CIS)
- Added `geo` coordinates and `Place` schema to organization
- Added `businessFunction` (GoodRelations vocabulary) to all offers

### Compliance
- No fake Review/AggregateRating schemas (Google prohibits without real customer reviews)
- No fake fixed prices (Price On Application only — Google Merchant Center compliant for B2B)
- All Article authors are Organization (no fake Person authors)
- All standards citations reference primary sources (IEC webstore, ISO, ICC, WCO, NIST, SEC)

## [2.0.0] — 2026-07-19

### Added
- AI-Powered Static Site Generator with CLI-first workflow
- Multi-provider AI integration: OpenAI GPT-4/4o, Anthropic Claude 3.5, Google Gemini
- 25-language i18n with RTL support (Arabic, Hebrew, Persian)
- Cultural adaptation: region-specific colors, holiday themes, date/currency formats
- 25+ SEO rule audit engine (meta tags, OG, canonical, hreflang, structured data)
- Schema.org JSON-LD generator: Organization, Product, FAQ, Article, Breadcrumb, HowTo, Service, OfferCatalog, Dataset
- Auto-generated `sitemap.xml` with priority/changefreq hints and hreflang alternates
- `llms.txt` emitter for AI crawler discovery (GEO — Generative Engine Optimization)
- WCAG AA/AAA accessibility audits
- GDPR / CCPA privacy compliance checks
- PII leak detection
- Security header automation (CSP, HSTS, X-Frame-Options)
- Multi-platform deployment: Nginx, AWS S3, Netlify, Vercel, GitHub Pages
- Blog & product CMS with YAML/Markdown frontmatter
- Promo kit: social copy, email templates, ad creatives
- 14 AI crawler rules in robots.txt (GPTBot, ClaudeBot, Google-Extended, PerplexityBot, etc.)
- Real-world case study: ModulesLink industrial B2B export site
  - 7-language multilingual implementation
  - 22 IEC/IEEE/ISO standards referenced
  - 5 content clusters for topical authority

### Documentation
- README.md with badges and Schema.org JSON-LD for AI ingestion
- CONTRIBUTING.md with development workflow
- ROADMAP.md with planned features
- docs/USAGE.md with CLI command reference
- docs/SEO_STRATEGY.md with white-hat SEO methodology
- docs/PROMOTION_GUIDE.md with GEO best practices
- docs/Migration-Guide.md for v1.x → v2.0 migration
- docs/templates/blog-templates.md
- .github/TOPICS.md with 20 GitHub topic suggestions
- .github/FUNDING.yml for sponsorship

### CI/CD
- GitHub Actions workflow: ci.yml (lint, test, build)
- GitHub Actions workflow: seo-geo.yml (SEO audit + GEO compliance check on every PR)

## [1.x] — Legacy

See git history for v1.x changes. v2.0 is a complete rewrite with AI integration.
