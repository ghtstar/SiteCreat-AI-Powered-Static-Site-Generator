# SiteCreat Migration Guide

## Migrating from Old Sites

### 1. Analyze the Old Site

```bash
sitecreat migrate analyze --url https://old-site.com
```

Analysis results include: tech stack, page structure, content quality, SEO assets.

### 2. Import Content

```bash
sitecreat migrate import --url https://old-site.com
```

### 3. URL Mapping

```bash
sitecreat migrate map-urls
sitecreat migrate generate-redirects
```

### 4. SEO Asset Transfer

```bash
sitecreat migrate seo-transfer
```

### 5. Build New Site

```bash
sitecreat migrate build --from-migration
```

### 6. Verify Migration

```bash
sitecreat migrate verify
sitecreat migrate monitor --days 90
```

## In-Place Updates for Old Sites

```bash
# Check for available updates
sitecreat update check --url https://old-site.com

# Apply incremental updates
sitecreat update apply --url https://old-site.com --scope seo
sitecreat update apply --url https://old-site.com --scope performance
sitecreat update apply --url https://old-site.com --scope multilang
```

## Supported Old Site Types

- WordPress
- Shopify
- Joomla
- Pure Static HTML
- SPA (React/Vue/Angular)
- Dynamic Sites (PHP/Node.js)
- Website Builders (Wix/Squarespace)