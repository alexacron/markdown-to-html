"""Render Mermaid diagrams to inline-ready SVG through Mermaid CLI."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MERMAID_THEME = "default"
MMDC_ENV_VAR = "MERMAID_MD2HTML_MMDC"


class RenderError(Exception):
    """A Mermaid diagram failed to render."""


class MmdcNotFound(Exception):
    """The Mermaid CLI executable could not be resolved safely."""


def _clean_svg(svg: str) -> str:
    """Strip wrappers that cannot be embedded in an HTML document."""
    start = svg.find("<svg")
    end = svg.rfind("</svg>")
    if start == -1 or end == -1:
        return svg.strip()
    return svg[start : end + len("</svg>")]


_ID_ATTRIBUTE = re.compile(r"(\bid\s*=\s*)(['\"])(.*?)\2", re.DOTALL)
_ARIA_ID_REFERENCE = re.compile(
    r"(\b(?:aria-labelledby|aria-describedby)\s*=\s*)(['\"])(.*?)\2", re.DOTALL
)
_ID_CHARACTERS = r"A-Za-z0-9_.:-"


def _namespace_svg(svg: str, namespace: str) -> str:
    """Prefix SVG IDs and fragment references to prevent cross-diagram collisions."""
    ids = list(dict.fromkeys(match.group(3) for match in _ID_ATTRIBUTE.finditer(svg)))
    if not ids:
        return svg

    mapping = {old: f"{namespace}-{old}" for old in ids}

    def replace_id(match: re.Match[str]) -> str:
        return f"{match.group(1)}{match.group(2)}{mapping[match.group(3)]}{match.group(2)}"

    namespaced = _ID_ATTRIBUTE.sub(replace_id, svg)

    def replace_aria_references(match: re.Match[str]) -> str:
        references = " ".join(mapping.get(value, value) for value in match.group(3).split())
        return f"{match.group(1)}{match.group(2)}{references}{match.group(2)}"

    namespaced = _ARIA_ID_REFERENCE.sub(replace_aria_references, namespaced)
    for old in sorted(ids, key=len, reverse=True):
        fragment = re.compile(
            rf"(?<![{_ID_CHARACTERS}])#{re.escape(old)}(?![{_ID_CHARACTERS}])"
        )
        namespaced = fragment.sub(f"#{mapping[old]}", namespaced)
    return namespaced


class DiagramRenderer:
    """Render Mermaid source, cache raw SVGs, and isolate each embedded instance."""

    def __init__(
        self,
        cache_dir: Path,
        use_cache: bool = True,
        *,
        mmdc: str | Path | None = None,
        timeout: float = 120,
        allow_no_sandbox: bool = False,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        self.cache_dir = cache_dir
        self.use_cache = use_cache
        self.configured_mmdc = str(mmdc) if mmdc is not None else None
        self.timeout = timeout
        self.allow_no_sandbox = allow_no_sandbox
        self._mmdc: str | None = None
        self._version: str | None = None

    @staticmethod
    def _resolve_executable(candidate: str) -> str | None:
        path = shutil.which(candidate)
        if path:
            return path
        explicit = Path(candidate).expanduser()
        if explicit.is_file() and os.access(explicit, os.X_OK):
            return str(explicit.resolve())
        return None

    def _locate_mmdc(self) -> str | None:
        """Resolve only an explicit, configured, or PATH-provided executable."""
        if self.configured_mmdc:
            return self._resolve_executable(self.configured_mmdc)
        configured = os.environ.get(MMDC_ENV_VAR)
        if configured:
            return self._resolve_executable(configured)
        return shutil.which("mmdc")

    def _ensure_mmdc(self) -> str:
        if self._mmdc is None:
            path = self._locate_mmdc()
            if path is None:
                configured = self.configured_mmdc or os.environ.get(MMDC_ENV_VAR)
                detail = f"at configured path {configured!r}" if configured else "on PATH"
                raise MmdcNotFound(
                    "Mermaid CLI (mmdc) was not found "
                    f"{detail}. Install @mermaid-js/mermaid-cli or pass --mmdc PATH."
                )
            self._mmdc = path
            self._version = self._read_version(path)
        return self._mmdc

    def _read_version(self, mmdc: str) -> str:
        try:
            proc = subprocess.run(
                [mmdc, "--version"],
                capture_output=True,
                text=True,
                timeout=min(self.timeout, 60),
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return "unknown"
        return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else "unknown"

    @property
    def version(self) -> str:
        self._ensure_mmdc()
        return self._version or "unknown"

    def _cache_key(self, code: str) -> str:
        payload = f"{self.version}\x00{MERMAID_THEME}\x00{code}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def render(self, code: str, order: int) -> str:
        """Return SVG with IDs unique to this occurrence in the document."""
        mmdc = self._ensure_mmdc()
        key = self._cache_key(code)
        cache_file = self.cache_dir / f"{key}.svg"

        if self.use_cache and cache_file.is_file():
            raw_svg = cache_file.read_text(encoding="utf-8")
        else:
            raw_svg = self._run_mmdc(mmdc, code, order, f"mermaid-source-{key[:12]}")
            self._write_cache_atomically(cache_file, raw_svg)

        namespace = f"mermaid-{order}-{key[:12]}"
        return _namespace_svg(_clean_svg(raw_svg), namespace)

    def _write_cache_atomically(self, cache_file: Path, svg: str) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.cache_dir,
                prefix=".tmp-",
                suffix=".svg",
                delete=False,
            ) as handle:
                handle.write(svg)
                temp_name = handle.name
            os.replace(temp_name, cache_file)
        finally:
            if temp_name:
                Path(temp_name).unlink(missing_ok=True)

    def _run_mmdc(self, mmdc: str, code: str, order: int, svg_id: str) -> str:
        with tempfile.TemporaryDirectory(prefix="mermaid-md2html-") as directory:
            temp_dir = Path(directory)
            source = temp_dir / "diagram.mmd"
            destination = temp_dir / "diagram.svg"
            source.write_text(code, encoding="utf-8")
            command = [
                mmdc,
                "-i",
                str(source),
                "-o",
                str(destination),
                "-t",
                MERMAID_THEME,
                "-b",
                "transparent",
                "-I",
                svg_id,
            ]
            if self.allow_no_sandbox:
                config = temp_dir / "puppeteer.json"
                config.write_text(json.dumps({"args": ["--no-sandbox"]}), encoding="utf-8")
                command.extend(["-p", str(config)])

            try:
                proc = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RenderError(
                    f"Mermaid diagram #{order} exceeded the {self.timeout:g}s timeout."
                ) from exc
            except OSError as exc:
                raise RenderError(f"Could not execute mmdc: {exc}") from exc

            if proc.returncode != 0 or not destination.is_file():
                first_line = next(
                    (line for line in code.strip().splitlines() if line.strip()), "(empty)"
                )
                detail = (proc.stderr or proc.stdout or "No diagnostic output.").strip()[:8000]
                raise RenderError(
                    f"Mermaid diagram #{order} (starts: {first_line!r}) failed to render.\n{detail}"
                )
            return destination.read_text(encoding="utf-8")
