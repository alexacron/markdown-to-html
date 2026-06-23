"""Assemble a complete HTML document with embedded CSS."""

from __future__ import annotations

import html

_CSS = """\
:root { color-scheme: light; }
* { box-sizing: border-box; }
body {
  margin: 0 auto;
  max-width: 860px;
  padding: 2.5rem 1.25rem 4rem;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  font-size: 16px;
  line-height: 1.6;
  color: #24292f;
  background: #ffffff;
}
h1, h2, h3, h4, h5, h6 { line-height: 1.25; margin: 1.8em 0 0.6em; font-weight: 600; }
h1 { font-size: 2rem; border-bottom: 1px solid #e1e4e8; padding-bottom: .3em; }
h2 { font-size: 1.5rem; border-bottom: 1px solid #eaecef; padding-bottom: .3em; }
a { color: #0969da; text-decoration: none; }
a:hover { text-decoration: underline; }
p, ul, ol, blockquote, table { margin: 0 0 1rem; }
code {
  font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  font-size: .9em; background: #f6f8fa; padding: .2em .4em; border-radius: 6px;
}
pre { background: #f6f8fa; padding: 1rem; border-radius: 8px; overflow: auto; }
pre code { background: none; padding: 0; }
blockquote { color: #57606a; border-left: .25em solid #d0d7de; padding: 0 1em; margin-left: 0; }
table { border-collapse: collapse; width: 100%; display: block; overflow: auto; }
th, td { border: 1px solid #d0d7de; padding: .5em .75em; }
th { background: #f6f8fa; }
img { max-width: 100%; }
hr { border: 0; border-top: 1px solid #e1e4e8; margin: 2rem 0; }
.mermaid-diagram { margin: 1.5rem 0; text-align: center; }
.mermaid-diagram svg { max-width: 100%; height: auto; }
"""


def build_document(body: str, title: str, *, language: str = "en") -> str:
    """Wrap an HTML fragment in a complete document."""
    safe_title = html.escape(title)
    safe_language = html.escape(language, quote=True)
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{safe_language}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{safe_title}</title>\n"
        f"<style>\n{_CSS}</style>\n"
        "</head>\n"
        f"<body>\n{body}</body>\n"
        "</html>\n"
    )
