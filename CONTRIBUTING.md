# Contributing

## Before opening an issue

Search existing issues and include the operating system, Python version, Node.js
version, Mermaid CLI version, exact command, input sample, exit code, and full
error output. Remove confidential information from Markdown and diagrams.

Security vulnerabilities must follow [SECURITY.md](SECURITY.md), not a public
issue.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
npm ci
```

Before submitting a pull request:

```bash
pytest
ruff check .
python -m build
twine check dist/*
npm run audit:production
```

Add tests for behavior changes. Keep pull requests focused and update the README
and changelog when user-visible behavior changes. By contributing, you agree
that your contribution is licensed under the project's MIT License.
