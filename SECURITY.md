# Security Policy

## Supported Versions

We actively support the latest minor release of SiteCreat. Security fixes are
backported only to the most recent minor version.

| Version | Supported          |
|---------|--------------------|
| 2.0.x   | ✅ Active support  |
| < 2.0   | ❌ No support      |

## Reporting a Vulnerability

The SiteCreat team takes security issues seriously. We appreciate your efforts
to responsibly disclose your findings.

### How to Report

**Please do NOT open public GitHub issues for security vulnerabilities.**

Instead, report vulnerabilities via one of these private channels:

1. **GitHub Security Advisories** (preferred):
   - Navigate to https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/security/advisories/new
   - Use the GitHub private vulnerability reporting feature

2. **Email**: Send details to `security@moduleslink.com` with subject line
   `[SiteCreat Security] <brief description>`

### What to Include

Please include the following in your report:

- Description of the vulnerability and its impact
- Affected version(s) and commit SHA(s)
- Reproduction steps (proof of concept)
- Suggested fix or mitigation (optional but appreciated)
- Your name/handle for credit in the disclosure (optional)

### Response Timeline

- **Acknowledgement**: Within 48 hours
- **Initial Assessment**: Within 5 business days
- **Fix or Mitigation**: Critical vulnerabilities within 30 days; others
  coordinated with the next minor release
- **Public Disclosure**: After fix is released, with credit to the reporter
  (unless they prefer to remain anonymous)

## Scope

### In Scope

- SiteCreat CLI (`sitecreat` PyPI package)
- Engine modules under `engine/`
- GitHub Actions workflows under `.github/workflows/`
- Generated static site output (SEO/structured data injection vulnerabilities)
- Supply chain: dependencies in `requirements.txt` and `pyproject.toml`

### Out of Scope

- Vulnerabilities in third-party dependencies (report to upstream maintainers)
- Vulnerabilities in user-generated content (the tool only generates static files)
- Social engineering attacks
- DoS attacks against the project's infrastructure

## Security Best Practices for Users

When deploying SiteCreat-generated sites, follow these practices:

1. **API Keys**: Never commit AI provider API keys (OpenAI, Anthropic, Gemini) to
   your repository. Use environment variables or secret managers.

2. **Generated Content Review**: Always review AI-generated content before
   deployment. SiteCreat's compliance engine catches common issues but does not
   replace human editorial review.

3. **Security Headers**: Enable the auto-generated security headers (CSP, HSTS,
   X-Frame-Options) in your deployment configuration.

4. **Dependency Updates**: Run `pip-audit` regularly to detect vulnerable
   dependencies. SiteCreat uses pinned versions in `requirements.txt` for
   reproducibility.

5. **Deployment Target**: Use HTTPS-only for production deployments. SiteCreat
   auto-generates HTTPS URLs in `sitemap.xml` and Schema.org JSON-LD.

## Security Features Built Into SiteCreat

SiteCreat includes the following built-in security features for generated sites:

- **Content Security Policy (CSP)** generation
- **HTTP Strict Transport Security (HSTS)** header
- **X-Frame-Options** to prevent clickjacking
- **X-Content-Type-Options: nosniff**
- **Referrer-Policy** configuration
- **Permissions-Policy** for browser feature restrictions
- **Subresource Integrity (SRI)** for external scripts
- **PII leak detection** in generated content
- **GDPR / CCPA compliance** checks for privacy regulations

## Acknowledgements

We thank security researchers who responsibly disclose vulnerabilities. Past
contributors are listed in the project's SECURITY.md history.

## Contact

- Security email: `security@moduleslink.com`
- GitHub Security Advisories: https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/security/advisories/new
- General security discussions: GitHub Discussions (not for vulnerability reports)
