"""Convert Markdown to HTML and replace Mermaid fences with isolated inline SVG."""

from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt

from .renderer import DiagramRenderer


class AssetError(Exception):
    """A local asset could not be embedded in the output."""


def _is_mermaid(info: str) -> bool:
    stripped = info.strip()
    return bool(stripped) and stripped.split()[0].lower() == "mermaid"


def _rewrite_md_link(href: str) -> str:
    parts = urlsplit(href)
    if parts.scheme or parts.netloc:
        return href
    if parts.path.lower().endswith(".md"):
        path = parts.path[: -len(".md")] + ".html"
        return urlunsplit(("", "", path, parts.query, parts.fragment))
    return href


def _walk_tokens(tokens):
    for token in tokens:
        yield token
        if token.children:
            yield from _walk_tokens(token.children)


def _rewrite_md_links_in_tokens(tokens) -> None:
    for token in _walk_tokens(tokens):
        if token.type == "link_open":
            href = token.attrGet("href")
            if href:
                token.attrSet("href", _rewrite_md_link(href))


def _embed_local_images(tokens, asset_base: Path) -> None:
    for token in _walk_tokens(tokens):
        if token.type != "image":
            continue
        source = token.attrGet("src")
        if not source:
            continue
        parts = urlsplit(source)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        asset = Path(unquote(parts.path))
        if not asset.is_absolute():
            asset = asset_base / asset
        try:
            payload = asset.read_bytes()
        except OSError as exc:
            raise AssetError(f"could not embed local image {source!r}: {exc}") from exc
        media_type = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
        encoded = base64.b64encode(payload).decode("ascii")
        data_uri = f"data:{media_type};base64,{encoded}"
        if parts.fragment:
            data_uri += f"#{parts.fragment}"
        token.attrSet("src", data_uri)


def convert_markdown(
    md_text: str,
    renderer: DiagramRenderer,
    *,
    rewrite_md_links: bool = True,
    allow_raw_html: bool = False,
    embed_local_images: bool = True,
    asset_base: Path | None = None,
) -> str:
    """Render Markdown to an HTML body with safe defaults and inline local assets."""
    markdown = MarkdownIt(
        "gfm-like",
        {
            "html": allow_raw_html,
            "linkify": False,
        },
    )
    tokens = markdown.parse(md_text, {})

    if rewrite_md_links:
        _rewrite_md_links_in_tokens(tokens)
    if embed_local_images and asset_base is not None:
        _embed_local_images(tokens, asset_base)

    svg_by_token: dict[int, str] = {}
    order = 0
    for index, token in enumerate(tokens):
        if token.type == "fence" and _is_mermaid(token.info):
            order += 1
            svg_by_token[index] = renderer.render(token.content, order)

    default_fence = markdown.renderer.rules["fence"]

    def fence(tokens_, index, options, env):
        if index in svg_by_token:
            return f'<figure class="mermaid-diagram">{svg_by_token[index]}</figure>\n'
        return default_fence(tokens_, index, options, env)

    markdown.renderer.rules["fence"] = fence
    return markdown.renderer.render(tokens, markdown.options, {})
