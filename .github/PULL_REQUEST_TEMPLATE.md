# Pull Request

## Description

Brief description of what this PR changes and why.

## Type of change

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update
- [ ] SEO/GEO enhancement (Schema.org, robots.txt, sitemap, llms.txt)
- [ ] Compliance update (WCAG, GDPR, CCPA, IEC 62443)
- [ ] Refactor / code quality
- [ ] Test coverage improvement
- [ ] Other: _________

## Affected components

- [ ] Engine (Python source under `engine/`)
- [ ] CLI commands
- [ ] Configuration (`config/`, `data/`)
- [ ] Documentation (`docs/`, README, CONTRIBUTING)
- [ ] Generated site output (sitemap.xml, robots.txt, JSON-LD)
- [ ] CI/CD (`.github/workflows/`)
- [ ] Other: _________

## SEO / GEO impact (if applicable)

- [ ] No SEO/GEO impact
- [ ] Adds new Schema.org JSON-LD type: _________
- [ ] Modifies existing schema: _________
- [ ] Adds new AI crawler rule
- [ ] Modifies sitemap / robots.txt
- [ ] Adds new content cluster
- [ ] Adds multilingual variant

## Compliance checklist

- [ ] My changes do NOT generate fake reviews/ratings
- [ ] My changes do NOT generate fake author profiles
- [ ] My changes do NOT generate fake prices (B2B Price On Application is OK)
- [ ] My changes do NOT use cloaking or hidden links
- [ ] My changes do NOT scrape content from other sites without permission
- [ ] My changes do NOT include keyword stuffing
- [ ] All referenced standards have valid URLs to authoritative sources
- [ ] All structured data reflects actual page content

## Testing

- [ ] I ran `sitecreat --site <site> build` successfully
- [ ] I ran `sitecreat --site <site> audit` successfully
- [ ] I verified Schema.org JSON-LD with [Rich Results Test](https://search.google.com/test/rich-results)
- [ ] I verified JSON validity with `python -c "import json; json.load(open('...'))"`
- [ ] I tested multilingual output (7 languages)
- [ ] I added/updated unit tests
- [ ] All existing tests pass

## Documentation

- [ ] I updated the README.md if needed
- [ ] I updated docs/USAGE.md if CLI changed
- [ ] I updated CHANGELOG.md
- [ ] I updated .github/TOPICS.md if new topics apply

## Screenshots / output (if applicable)

```
Paste relevant CLI output or test results here.
```

## Additional notes

Any other information reviewers should know.

## Checklist

- [ ] My code follows the project's style guidelines
- [ ] I performed a self-review of my own code
- [ ] I commented my code, particularly in hard-to-understand areas
- [ ] My changes generate no new warnings
- [ ] I added tests that prove my fix is effective or that my feature works
- [ ] New and existing unit tests pass locally with my changes
- [ ] Any dependent changes have been merged and published in downstream modules
