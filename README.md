# mermaid-md2html

Convert Markdown containing [Mermaid](https://mermaid.js.org/) diagrams into
portable HTML. Mermaid diagrams are rendered to inline SVG at build time, CSS
is embedded, and local images are converted to data URIs. The generated page
does not need Mermaid, Node.js, or runtime JavaScript.

Remote images remain remote URLs and still require network access. Raw HTML is
escaped by default and can be enabled only for trusted input.

## Requirements

- Python 3.10 or newer
- Node.js `^18.19` or `>=20`
- [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli) (`mmdc`)

## Install

Install the Python command and Mermaid CLI separately:

```bash
python -m pip install mermaid-md2html
npm install --global @mermaid-js/mermaid-cli
```

For an isolated Python installation, `pipx install mermaid-md2html` is also
supported. If `mmdc` is not on `PATH`, pass its path explicitly:

```bash
mermaid-md2html input.md --mmdc /path/to/mmdc
```

You can also set `MERMAID_MD2HTML_MMDC`. The tool deliberately does not execute
an arbitrary `node_modules/.bin/mmdc` discovered in the input repository.

### Install from source

```bash
git clone https://github.com/alexacron/markdown-to-html.git
cd markdown-to-html
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e '.[dev]'
npm ci
```

Use the development dependency explicitly:

```bash
mermaid-md2html examples/sample.md --mmdc ./node_modules/.bin/mmdc
```

## Usage

```bash
# Single file
mermaid-md2html input.md
mermaid-md2html input.md -o out.html
mermaid-md2html input.md --title "My document" --lang en

# Directory tree
mermaid-md2html docs
mermaid-md2html docs --out-dir site
mermaid-md2html docs --force
mermaid-md2html docs --no-recursive
```

Directory mode converts `.md` files independently, mirrors subdirectories under
`--out-dir`, skips existing output unless `--force` is supplied, and returns a
non-zero status if any conversion fails.

Local links ending in `.md` are rewritten to `.html`, including links with query
strings or fragments. Use `--keep-md-links` to disable rewriting.

### Relevant options

| Option | Purpose |
|---|---|
| `-o`, `--output` | Output file in single-file mode. |
| `-d`, `--out-dir` | Output root, with source subdirectories mirrored. |
| `--cache-dir` | Override the `.mermaid-md2html-cache` location. |
| `--no-cache` | Render diagrams again instead of reading cached SVGs. |
| `--no-embed-images` | Keep local image paths rather than data URIs. |
| `--allow-raw-html` | Preserve raw HTML from trusted Markdown. |
| `--mmdc PATH` | Use a specific Mermaid CLI executable. |
| `--render-timeout SECONDS` | Limit each diagram render; default is 120 seconds. |
| `--allow-no-sandbox` | Disable Chromium sandbox in a trusted CI/container only. |

Run `mermaid-md2html --help` for the complete list.

## Security model

- Raw HTML is escaped by default.
- `mmdc` is resolved from `--mmdc`, `MERMAID_MD2HTML_MMDC`, or `PATH` only.
- Chromium sandboxing stays enabled unless `--allow-no-sandbox` is explicit.
- Remote images are never downloaded, avoiding unexpected network access and
  server-side request forgery risks.
- Cache and output writes are atomic.

Do not use `--allow-raw-html` or `--allow-no-sandbox` with untrusted documents.
See [SECURITY.md](SECURITY.md) for reporting vulnerabilities.

## Development

```bash
python -m pip install -e '.[dev]'
npm ci
pytest
ruff check .
python -m build
twine check dist/*
npm run audit:production
```

The test suite does not require Chromium. The GitHub Actions integration job
also converts the bundled Mermaid example with the real `mmdc` binary.

## Release

Publishing to PyPI uses GitHub Actions and a repository secret.

1. Create a PyPI API token for this project.
2. Add it to GitHub as `PYPI_TOKEN` under `Settings` -> `Secrets and variables` -> `Actions`.
3. Tag a release commit with `v*`, for example `v0.1.1`.
4. Push the tag to GitHub.

The `.github/workflows/release.yml` workflow will build the package and upload
`dist/*` to PyPI with `twine`.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. |
| `1` | Conversion, asset, rendering, or file-system failure. |
| `2` | Invalid arguments or missing input. |
| `3` | Mermaid CLI could not be found. |

## Contributing and license

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening
a pull request. This project is available under the [MIT License](LICENSE).
