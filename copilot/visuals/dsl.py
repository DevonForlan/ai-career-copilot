"""A tiny text DSL for technical diagrams, so the user can edit a figure as text in the browser.

    title: Change streams to search index
    direction: LR
    caption: Resume tokens make the consumer restartable
    app[Application](service) -> mongo[MongoDB replica set](store): writes
    mongo -> cs[Change stream](stream): oplog events
    cs -> idx[Search indexer](service)

Node syntax: id, id[Label] or id[Label](kind); edges: a -> b or a -> b: label.
Kinds map to PALETTE in diagram.py: source, stream, store, service, ai.
"""
from __future__ import annotations

import json
import re

from copilot.visuals.diagram import PALETTE, DiagramSpec, Edge, Node, consistency, to_mermaid, to_svg

_NODE = r"([A-Za-z_][\w-]*)(?:\[([^\]]+)\])?(?:\(([\w-]+)\))?"
_EDGE_RX = re.compile(rf"^\s*{_NODE}\s*-+>\s*{_NODE}\s*(?::\s*(.+))?$")
_NODE_RX = re.compile(rf"^\s*{_NODE}\s*$")


class DslError(ValueError):
    pass


def parse(text: str) -> DiagramSpec:
    meta = {"title": "", "direction": "LR", "caption": ""}
    nodes: dict[str, Node] = {}
    edges: list[Edge] = []
    errors = []

    def node(nid, label, kind):
        if nid not in nodes:
            nodes[nid] = Node(nid, label or nid, kind or "service")
        else:
            if label:
                nodes[nid].label = label
            if kind:
                nodes[nid].kind = kind

    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(title|direction|caption)\s*:\s*(.*)$", line, re.I)
        if m:
            meta[m.group(1).lower()] = m.group(2).strip()
            continue
        m = _EDGE_RX.match(line)
        if m:
            node(m.group(1), m.group(2), m.group(3))
            node(m.group(4), m.group(5), m.group(6))
            edges.append(Edge(m.group(1), m.group(4), (m.group(7) or "").strip()))
            continue
        m = _NODE_RX.match(line)
        if m:
            node(m.group(1), m.group(2), m.group(3))
            continue
        errors.append(f"line {i}: cannot parse '{line}'")
    if errors:
        raise DslError("; ".join(errors))
    unknown = sorted({n.kind for n in nodes.values()} - set(PALETTE))
    if unknown:
        raise DslError(f"unknown kind(s) {unknown}; use one of {sorted(PALETTE)}")
    direction = meta["direction"].upper() if meta["direction"].upper() in ("LR", "TB") else "LR"
    spec = DiagramSpec(meta["title"] or "Diagram", list(nodes.values()), edges, direction, meta["caption"])
    errs = spec.validate()
    if errs:
        raise DslError("; ".join(errs))
    return spec


def to_json(spec: DiagramSpec, source: str) -> str:
    return json.dumps({"dsl": source, "title": spec.title, "nodes": len(spec.nodes), "edges": len(spec.edges)},
                      ensure_ascii=False)


def render(source: str) -> dict:
    """Returns {svg, mermaid, error}. Never raises for user input."""
    try:
        spec = parse(source)
    except DslError as e:
        return {"svg": "", "mermaid": "", "error": str(e)}
    return {"svg": to_svg(spec), "mermaid": to_mermaid(spec), "error": ""}


def consistency_for(visual_spec_json: str, post_text: str) -> dict:
    try:
        spec = parse(json.loads(visual_spec_json)["dsl"])
    except (DslError, KeyError, json.JSONDecodeError) as e:
        return {"error": str(e)}
    return consistency(spec, post_text)
