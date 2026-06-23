from pathlib import Path

import pytest

from mermaid_md2html.converter import AssetError, convert_markdown


class StubRenderer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []

    def render(self, code: str, order: int) -> str:
        self.calls.append((code, order))
        return f'<svg id="diagram-{order}"></svg>'


def test_converts_mermaid_fences_and_keeps_normal_code() -> None:
    renderer = StubRenderer()
    body = convert_markdown(
        "```mermaid\ngraph TD\nA-->B\n```\n\n```python\nprint('ok')\n```",
        renderer,
    )

    assert '<figure class="mermaid-diagram"><svg id="diagram-1"></svg></figure>' in body
    assert '<code class="language-python">' in body
    assert renderer.calls == [("graph TD\nA-->B\n", 1)]


def test_raw_html_is_escaped_by_default_and_opt_in_is_explicit() -> None:
    renderer = StubRenderer()
    source = "<script>alert('x')</script>"

    safe = convert_markdown(source, renderer)
    trusted = convert_markdown(source, renderer, allow_raw_html=True)

    assert "<script>" not in safe
    assert "&lt;script&gt;" in safe
    assert "<script>" in trusted


def test_rewrites_only_local_markdown_links() -> None:
    body = convert_markdown(
        "[local](guide.md?view=1#top) [remote](https://example.com/a.md) [anchor](#top)",
        StubRenderer(),
    )

    assert 'href="guide.html?view=1#top"' in body
    assert 'href="https://example.com/a.md"' in body
    assert 'href="#top"' in body


def test_embeds_local_images_but_does_not_fetch_remote_images(tmp_path: Path) -> None:
    (tmp_path / "pixel.png").write_bytes(b"PNG")
    source = "![local](pixel.png)\n\n![remote](https://example.com/pixel.png)"

    body = convert_markdown(source, StubRenderer(), asset_base=tmp_path)

    assert 'src="data:image/png;base64,UE5H"' in body
    assert 'src="https://example.com/pixel.png"' in body


def test_missing_local_image_is_a_conversion_error(tmp_path: Path) -> None:
    with pytest.raises(AssetError, match="missing.png"):
        convert_markdown("![missing](missing.png)", StubRenderer(), asset_base=tmp_path)


def test_can_keep_local_image_paths(tmp_path: Path) -> None:
    body = convert_markdown(
        "![local](missing.png)",
        StubRenderer(),
        asset_base=tmp_path,
        embed_local_images=False,
    )

    assert 'src="missing.png"' in body
