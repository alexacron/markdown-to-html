"""Convert Markdown and Mermaid diagrams into portable HTML."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mermaid-md2html")
except PackageNotFoundError:  # Running directly from an unpacked source tree.
    __version__ = "0.1.0"

__all__ = ["__version__"]
