"""Programmatic technical diagrams from ONE structured spec.

The same spec renders to Mermaid text, Graphviz DOT and a self-contained SVG (pure Python, no
Node/Java/Graphviz needed on Windows). Because the diagram and the post are both derived from
structured data, we can check consistency mechanically — AI image models are never used for
architecture diagrams (they invent components and garble labels; see IMAGE_GENERATION_RESEARCH.md).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

# Brand palette (see IMAGE_GENERATION_RESEARCH.md §Brand style). Kind -> (fill, stroke).
PALETTE = {
    "source": ("#E8F1EC", "#00684A"),     # MongoDB-adjacent green family, not MongoDB's logo/brand assets
    "stream": ("#EEF0FF", "#3D4DB7"),
    "store": ("#FFF4E5", "#B26A00"),
    "service": ("#F2F4F7", "#344054"),
    "ai": ("#F5EDFF", "#6B3FA0"),
}
FONT = "Inter, 'Segoe UI', Arial, sans-serif"


@dataclass
class Node:
    id: str
    label: str
    kind: str = "service"


@dataclass
class Edge:
    src: str
    dst: str
    label: str = ""


@dataclass
class DiagramSpec:
    title: str
    nodes: list[Node]
    edges: list[Edge]
    direction: str = "LR"
    caption: str = ""
    _ids: set = field(default_factory=set, repr=False)

    def validate(self) -> list[str]:
        errs, ids = [], [n.id for n in self.nodes]
        if len(ids) != len(set(ids)):
            errs.append("duplicate node ids")
        for e in self.edges:
            for end in (e.src, e.dst):
                if end not in ids:
                    errs.append(f"edge references unknown node '{end}'")
        if _has_cycle(ids, self.edges):
            errs.append("cycle detected (layered layout needs a DAG; split the diagram)")
        return errs


def _has_cycle(ids, edges) -> bool:
    adj = {i: [e.dst for e in edges if e.src == i] for i in ids}
    state = {}

    def visit(n):
        if state.get(n) == 1:
            return True
        if state.get(n) == 2:
            return False
        state[n] = 1
        if any(visit(m) for m in adj.get(n, [])):
            return True
        state[n] = 2
        return False
    return any(visit(i) for i in ids)


def to_mermaid(spec: DiagramSpec) -> str:
    lines = [f"flowchart {spec.direction}"]
    shape = {"store": ("[(", ")]"), "stream": ("[[", "]]"), "ai": ("{{", "}}")}
    for n in spec.nodes:
        o, c = shape.get(n.kind, ("[", "]"))
        lines.append(f'    {n.id}{o}"{n.label}"{c}')
    for e in spec.edges:
        lines.append(f'    {e.src} -->|"{e.label}"| {e.dst}' if e.label else f"    {e.src} --> {e.dst}")
    return "\n".join(lines) + "\n"


def to_dot(spec: DiagramSpec) -> str:
    q = lambda s: '"' + s.replace('"', '\\"') + '"'
    out = [f"digraph G {{", f"  rankdir={spec.direction}; labelloc=t; label={q(spec.title)};",
           f'  node [shape=box style="rounded,filled" fontname="Inter"];']
    for n in spec.nodes:
        fill, stroke = PALETTE.get(n.kind, PALETTE["service"])
        shape = "cylinder" if n.kind == "store" else "box"
        out.append(f"  {n.id} [label={q(n.label)} shape={shape} fillcolor={q(fill)} color={q(stroke)}];")
    for e in spec.edges:
        out.append(f"  {e.src} -> {e.dst}" + (f" [label={q(e.label)}];" if e.label else ";"))
    out.append("}")
    return "\n".join(out) + "\n"


def _layers(spec: DiagramSpec) -> list[list[Node]]:
    """Longest-path layering (DAG)."""
    by_id = {n.id: n for n in spec.nodes}
    depth = {n.id: 0 for n in spec.nodes}
    for _ in range(len(spec.nodes)):
        for e in spec.edges:
            depth[e.dst] = max(depth[e.dst], depth[e.src] + 1)
    layers: list[list[Node]] = [[] for _ in range(max(depth.values(), default=0) + 1)]
    for nid in [n.id for n in spec.nodes]:
        layers[depth[nid]].append(by_id[nid])
    return layers


def to_svg(spec: DiagramSpec, width: int = 1200, height: int = 627) -> str:
    """LinkedIn link-share friendly 1200x627 default. Left-to-right layered layout."""
    errs = spec.validate()
    if errs:
        raise ValueError("; ".join(errs))
    layers = _layers(spec)
    top, bottom, side = 90, 60, 40
    col_w = (width - 2 * side) / len(layers)
    box_w, box_h = min(200, col_w * 0.72), 64
    pos = {}
    for li, layer in enumerate(layers):
        row_h = (height - top - bottom) / len(layer)
        for ri, n in enumerate(layer):
            cx = side + col_w * (li + 0.5)
            cy = top + row_h * (ri + 0.5)
            pos[n.id] = (cx, cy)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
             '<path d="M0,0 L10,5 L0,10 z" fill="#475467"/></marker></defs>',
             f'<rect width="100%" height="100%" fill="#FFFFFF"/>',
             f'<text x="{side}" y="52" font-family="{FONT}" font-size="30" font-weight="700" fill="#101828">{escape(spec.title)}</text>']
    for e in spec.edges:
        (x1, y1), (x2, y2) = pos[e.src], pos[e.dst]
        x1 += box_w / 2
        x2 -= box_w / 2
        parts.append(f'<path d="M{x1:.0f},{y1:.0f} C{(x1 + x2) / 2:.0f},{y1:.0f} {(x1 + x2) / 2:.0f},{y2:.0f} {x2 - 4:.0f},{y2:.0f}" '
                     f'fill="none" stroke="#475467" stroke-width="2" marker-end="url(#arrow)"/>')
        if e.label:
            parts.append(f'<text x="{(x1 + x2) / 2:.0f}" y="{(y1 + y2) / 2 - 8:.0f}" text-anchor="middle" font-family="{FONT}" '
                         f'font-size="14" fill="#475467">{escape(e.label)}</text>')
    for n in spec.nodes:
        cx, cy = pos[n.id]
        fill, stroke = PALETTE.get(n.kind, PALETTE["service"])
        rx = 30 if n.kind == "store" else 10
        parts.append(f'<g data-node="{escape(n.id)}"><rect x="{cx - box_w / 2:.0f}" y="{cy - box_h / 2:.0f}" width="{box_w:.0f}" '
                     f'height="{box_h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        parts.append(f'<text x="{cx:.0f}" y="{cy + 6:.0f}" text-anchor="middle" font-family="{FONT}" font-size="18" '
                     f'font-weight="600" fill="#101828">{escape(n.label)}</text></g>')
    if spec.caption:
        parts.append(f'<text x="{side}" y="{height - 24}" font-family="{FONT}" font-size="14" fill="#667085">{escape(spec.caption)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def consistency(spec: DiagramSpec, post_text: str) -> dict:
    """Every component drawn must be mentioned in the post; flags drawn-but-unexplained components."""
    text = post_text.lower()

    def mentioned(term: str) -> bool:
        t = term.strip().lower()
        forms = {t, t + "s", t + "es", t[:-1] if t.endswith("s") else t}          # singular / plural
        return any(re.search(r"(?<![\w$])" + re.escape(f) + r"(?!\w)", text) for f in forms if f)

    # A combined label such as "$rankFusion / $scoreFusion" or "BM25 + vector" counts when every part is mentioned.
    missing = [n.label for n in spec.nodes
               if not mentioned(n.label)
               and not all(mentioned(part) for part in re.split(r"\s+[/+&]\s+|\s+and\s+", n.label) if part.strip())]
    return {"components": len(spec.nodes), "not_mentioned_in_post": missing, "passed": not missing}
