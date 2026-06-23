import subprocess
from pathlib import Path

import pytest

from mermaid_md2html.renderer import DiagramRenderer, RenderError, _namespace_svg


SVG = """<svg id="my-svg"><style>#my-svg .node{fill:red}</style>
<defs><marker id="arrow"><path /></marker></defs>
<path id="edge" marker-end="url(#arrow)" aria-labelledby="edge" />
<a href="#edge">edge</a></svg>"""


def test_namespaces_svg_ids_and_fragment_references() -> None:
    result = _namespace_svg(SVG, "document-2")

    assert 'id="document-2-my-svg"' in result
    assert '#document-2-my-svg .node' in result
    assert 'id="document-2-arrow"' in result
    assert 'url(#document-2-arrow)' in result
    assert 'href="#document-2-edge"' in result
    assert 'aria-labelledby="document-2-edge"' in result


def test_cached_svg_gets_a_unique_namespace_per_occurrence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    renderer = DiagramRenderer(tmp_path, mmdc="mmdc")
    renderer._mmdc = "mmdc"
    renderer._version = "11.15.0"
    monkeypatch.setattr(renderer, "_run_mmdc", lambda *args: SVG)

    first = renderer.render("graph TD; A-->B", 1)
    second = renderer.render("graph TD; A-->B", 2)

    assert 'id="mermaid-1-' in first
    assert 'id="mermaid-2-' in second
    assert first != second
    assert len(list(tmp_path.glob("*.svg"))) == 1


def test_render_timeout_becomes_a_localized_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    renderer = DiagramRenderer(tmp_path, timeout=0.5)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", timeout)

    with pytest.raises(RenderError, match="diagram #3 exceeded the 0.5s timeout"):
        renderer._run_mmdc("mmdc", "graph TD", 3, "svg-id")


def test_chromium_no_sandbox_is_opt_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[list[str]] = []

    def successful_run(command, **kwargs):
        commands.append(command)
        destination = Path(command[command.index("-o") + 1])
        destination.write_text("<svg></svg>", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", successful_run)
    DiagramRenderer(tmp_path)._run_mmdc("mmdc", "graph TD", 1, "safe")
    DiagramRenderer(tmp_path, allow_no_sandbox=True)._run_mmdc(
        "mmdc", "graph TD", 1, "unsafe"
    )

    assert "-p" not in commands[0]
    assert "-p" in commands[1]


def test_explicit_mmdc_path_must_be_executable(tmp_path: Path) -> None:
    candidate = tmp_path / "mmdc"
    candidate.write_text("#!/bin/sh\n", encoding="utf-8")
    renderer = DiagramRenderer(tmp_path / "cache", mmdc=candidate)

    assert renderer._locate_mmdc() is None

    candidate.chmod(0o755)
    assert renderer._locate_mmdc() == str(candidate.resolve())


def test_timeout_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        DiagramRenderer(tmp_path, timeout=0)
