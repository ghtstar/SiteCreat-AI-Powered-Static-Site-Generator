# Contributing to SiteCreat

First off, thanks for taking the time to contribute! 🎉

This project is maintained by the engineering team at [ModulesLink](https://www.moduleslink.com) and the open-source community.

## Code of Conduct

Be respectful, constructive, and inclusive. Harassment or discrimination will not be tolerated.

## How Can I Contribute?

### Reporting Bugs

- Use [GitHub Issues](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/issues) with the `bug` label
- Include OS, Python version, and `sitecreat --version` output
- Paste the full error traceback
- Provide a minimal reproduction case

### Suggesting Enhancements

- Open an issue with the `enhancement` label
- Describe the use case and expected behavior
- Reference similar features in other tools (Framer, Hugo, Astro, etc.)

### Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Run tests: `pytest tests/ -v`
5. Commit with a clear message
6. Open a PR against `main`

## Development Setup

```bash
git clone https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator.git
cd SiteCreat-AI-Powered-Static-Site-Generator
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

## Code Style

- **Python**: PEP 8, type hints, docstrings on public APIs
- **CLI help text**: English only (the tool ships globally)
- **Comments**: English preferred (code comments may be in Chinese for legacy modules, but new code should be English)
- **YAML**: 2-space indent, no tabs

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_seo.py -v

# Run with coverage
pytest --cov=engine tests/
```

## Adding New Commands

1. Create `engine/cmds_<group>.py` with a Click group
2. Register it in `engine/cli.py`
3. Add help text in English
4. Add to the appropriate section in `README.md`
5. Add to the command tree in `llms.txt`

## SEO & GEO Guidelines

When adding features that generate content, ensure:

- Schema.org JSON-LD is emitted where appropriate
- `llms.txt` is updated if the feature affects AI discovery
- Multilingual support (use the language registry, not hardcoded strings)
- WCAG compliance for any generated HTML
- No hardcoded Chinese in user-facing strings

## Commit Message Convention

- `feat:` new feature
- `fix:` bug fix
- `docs:` documentation only
- `refactor:` code change that neither fixes a bug nor adds a feature
- `perf:` performance improvement
- `test:` adding tests
- `chore:` build, deps, config

Example: `feat(seo): add FAQ JSON-LD generator for GEO optimization`

## Release Process

1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md` (if present)
3. Tag the release: `git tag v2.1.0`
4. Push tags: `git push --tags`
5. GitHub Actions will publish to PyPI automatically

## Questions?

- Open a [GitHub Discussion](https://github.com/ghtstar/SiteCreat-AI-Powered-Static-Site-Generator/discussions)
- Email: contact@moduleslink.com

---

*By contributing, you agree that your contributions will be licensed under the MIT License.*
