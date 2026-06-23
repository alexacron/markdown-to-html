# mermaid-md2html — sample document

This document exercises the converter: regular Markdown plus a couple of
**Mermaid** diagrams that get pre-rendered to inline SVG.

## A flowchart

```mermaid
flowchart TD
    A[Start] --> B{Has Mermaid block?}
    B -- yes --> C[Render to SVG with mmdc]
    B -- no --> D[Render as plain Markdown]
    C --> E[Inline SVG into HTML]
    D --> E
    E --> F[Single self-contained .html]
```

## A sequence diagram

```mermaid
sequenceDiagram
    participant U as User
    participant CLI as mermaid-md2html
    participant M as mmdc
    U->>CLI: mermaid-md2html input.md -o out.html
    CLI->>M: render diagram (cache miss)
    M-->>CLI: SVG
    CLI-->>U: out.html
```

## Ordinary content still works

- Lists
- `inline code`
- [links](https://example.com)

```python
# A normal (non-mermaid) code block is left untouched.
print("hello")
```

| Feature        | Supported |
|----------------|-----------|
| Tables         | yes       |
| Inline SVG     | yes       |
| Offline view   | yes       |
