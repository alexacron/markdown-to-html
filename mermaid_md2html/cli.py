"""Command-line interface for mermaid-md2html."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .converter import AssetError, convert_markdown
from .renderer import DiagramRenderer, MmdcNotFound, RenderError
from .template import build_document


def _convert_file(md_path: Path, renderer: DiagramRenderer, args: argparse.Namespace) -> str:
    markdown = md_path.read_text(encoding="utf-8")
    body = convert_markdown(
        markdown,
        renderer,
        rewrite_md_links=not args.keep_md_links,
        allow_raw_html=args.allow_raw_html,
        embed_local_images=not args.no_embed_images,
        asset_base=md_path.resolve().parent,
    )
    return build_document(body=body, title=args.title or md_path.stem, language=args.lang)


def _write_text_atomically(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            handle.write(content)
            temporary = handle.name
        os.replace(temporary, path)
    finally:
        if temporary:
            Path(temporary).unlink(missing_ok=True)


def _renderer(args: argparse.Namespace, cache_dir: Path) -> DiagramRenderer:
    return DiagramRenderer(
        cache_dir=cache_dir,
        use_cache=not args.no_cache,
        mmdc=args.mmdc,
        timeout=args.render_timeout,
        allow_no_sandbox=args.allow_no_sandbox,
    )


def _report_error(error: Exception, *, prefix: str = "error") -> None:
    print(f"{prefix}: {error}", file=sys.stderr)


def _run_single(args: argparse.Namespace) -> int:
    if args.force:
        _report_error("--force is only valid in directory mode")
        return 2
    output = (
        args.output
        if args.output is not None
        else args.out_dir / args.input.with_suffix(".html").name
        if args.out_dir is not None
        else args.input.with_suffix(".html")
    )
    try:
        if output.resolve() == args.input.resolve():
            _report_error("output path must differ from the input path")
            return 2
    except OSError as exc:
        _report_error(exc)
        return 1

    cache_dir = args.cache_dir or args.input.resolve().parent / ".mermaid-md2html-cache"
    renderer = _renderer(args, cache_dir)
    try:
        document = _convert_file(args.input, renderer, args)
        _write_text_atomically(output, document)
    except MmdcNotFound as exc:
        _report_error(exc)
        return 3
    except (AssetError, RenderError, OSError, UnicodeError) as exc:
        _report_error(exc)
        return 1

    print(f"wrote {output} ({len(document):,} bytes)")
    return 0


def _run_directory(args: argparse.Namespace) -> int:
    if args.output is not None:
        _report_error("--output is only valid in file mode")
        return 2
    if args.title is not None:
        _report_error("--title is only valid in file mode")
        return 2

    root = args.input
    pattern = "**/*.md" if args.recursive else "*.md"
    try:
        markdown_files = sorted(path for path in root.glob(pattern) if path.is_file())
    except OSError as exc:
        _report_error(exc)
        return 1
    if not markdown_files:
        print(f"no .md files found in {root}")
        return 0

    cache_base = args.out_dir or root
    cache_dir = args.cache_dir or cache_base.resolve() / ".mermaid-md2html-cache"
    renderer = _renderer(args, cache_dir)
    written = skipped = failed = 0

    for markdown_path in markdown_files:
        html_path = (
            args.out_dir / markdown_path.relative_to(root).with_suffix(".html")
            if args.out_dir is not None
            else markdown_path.with_suffix(".html")
        )
        if html_path.exists() and not args.force:
            print(f"skip   {markdown_path}  (html exists)")
            skipped += 1
            continue
        per_file_args = argparse.Namespace(**vars(args))
        per_file_args.title = None
        try:
            document = _convert_file(markdown_path, renderer, per_file_args)
            _write_text_atomically(html_path, document)
        except MmdcNotFound as exc:
            _report_error(exc)
            return 3
        except (AssetError, RenderError, OSError, UnicodeError) as exc:
            _report_error(exc, prefix=f"FAILED {markdown_path}")
            failed += 1
            continue
        print(f"wrote  {html_path}")
        written += 1

    print(f"\n{written} written, {skipped} skipped, {failed} failed")
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mermaid-md2html",
        description="Convert Markdown and Mermaid diagrams into portable HTML.",
    )
    parser.add_argument("input", type=Path, help="Markdown file or directory to scan.")
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument(
        "-o", "--output", type=Path, help="Output HTML path (file mode only)."
    )
    destination.add_argument(
        "-d",
        "--out-dir",
        type=Path,
        help="Output directory; mirrors source subdirectories in directory mode.",
    )
    parser.add_argument("--cache-dir", type=Path, help="Diagram cache directory.")
    parser.add_argument("--no-cache", action="store_true", help="Re-render every diagram.")
    parser.add_argument("--title", help="HTML title (file mode only).")
    parser.add_argument("--lang", default="en", help="HTML language tag (default: en).")
    parser.add_argument("--force", action="store_true", help="Overwrite outputs in directory mode.")
    recursion = parser.add_mutually_exclusive_group()
    recursion.add_argument(
        "--recursive",
        dest="recursive",
        action="store_true",
        help="Recurse in directory mode (default).",
    )
    recursion.add_argument(
        "--no-recursive",
        dest="recursive",
        action="store_false",
        help="Scan only the top-level directory.",
    )
    parser.set_defaults(recursive=True)
    parser.add_argument(
        "--keep-md-links", action="store_true", help="Do not rewrite local .md links."
    )
    parser.add_argument(
        "--no-embed-images",
        action="store_true",
        help="Keep local image paths instead of data URIs.",
    )
    parser.add_argument(
        "--allow-raw-html",
        action="store_true",
        help="Allow raw HTML from trusted Markdown input (disabled by default).",
    )
    parser.add_argument(
        "--mmdc",
        type=Path,
        help="Explicit path to mmdc; alternatively set MERMAID_MD2HTML_MMDC.",
    )
    parser.add_argument(
        "--render-timeout",
        type=float,
        default=120,
        metavar="SECONDS",
        help="Timeout per Mermaid diagram (default: 120).",
    )
    parser.add_argument(
        "--allow-no-sandbox",
        action="store_true",
        help="Disable Chromium sandbox when required by a trusted CI/container environment.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.render_timeout <= 0:
        _report_error("--render-timeout must be greater than zero")
        return 2
    if not args.input.exists():
        _report_error(f"input not found: {args.input}")
        return 2
    if not (args.input.is_file() or args.input.is_dir()):
        _report_error(f"input is not a regular file or directory: {args.input}")
        return 2
    return _run_directory(args) if args.input.is_dir() else _run_single(args)


if __name__ == "__main__":
    raise SystemExit(main())
