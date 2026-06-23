from pathlib import Path

from mermaid_md2html.cli import main


def test_single_file_conversion_uses_safe_defaults(tmp_path: Path) -> None:
    source = tmp_path / "input.md"
    output = tmp_path / "output.html"
    source.write_text("# Title\n\n<script>alert(1)</script>", encoding="utf-8")

    result = main([str(source), "-o", str(output), "--lang", "ro"])

    assert result == 0
    document = output.read_text(encoding="utf-8")
    assert '<html lang="ro">' in document
    assert "<script>" not in document
    assert "&lt;script&gt;" in document


def test_output_cannot_overwrite_input(tmp_path: Path) -> None:
    source = tmp_path / "input.md"
    source.write_text("original", encoding="utf-8")

    assert main([str(source), "-o", str(source)]) == 2
    assert source.read_text(encoding="utf-8") == "original"


def test_directory_rejects_file_only_options(tmp_path: Path) -> None:
    assert main([str(tmp_path), "--title", "Shared title"]) == 2
    assert main([str(tmp_path), "--output", str(tmp_path / "out.html")]) == 2


def test_directory_mode_continues_after_asset_failure(tmp_path: Path) -> None:
    (tmp_path / "good.md").write_text("# Good", encoding="utf-8")
    (tmp_path / "bad.md").write_text("![missing](missing.png)", encoding="utf-8")

    result = main([str(tmp_path)])

    assert result == 1
    assert (tmp_path / "good.html").is_file()
    assert not (tmp_path / "bad.html").exists()


def test_missing_input_and_invalid_timeout_return_usage_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing.md"
    source = tmp_path / "input.md"
    source.write_text("# Input", encoding="utf-8")

    assert main([str(missing)]) == 2
    assert main([str(source), "--render-timeout", "0"]) == 2


def test_mermaid_without_mmdc_returns_dedicated_exit_code(
    tmp_path: Path, monkeypatch
) -> None:
    source = tmp_path / "input.md"
    source.write_text("```mermaid\ngraph TD\nA-->B\n```", encoding="utf-8")
    monkeypatch.delenv("MERMAID_MD2HTML_MMDC", raising=False)
    monkeypatch.setenv("PATH", "")

    assert main([str(source)]) == 3
