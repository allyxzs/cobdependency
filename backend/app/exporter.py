"""Exportação DOT/PNG/SVG/PDF via Graphviz (com timeout e escape)."""
import subprocess

from .models import AnalysisResult

_MIME = {"png": "image/png", "svg": "image/svg+xml", "pdf": "application/pdf"}


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("\"", "\\\"")


def dot_graph(analysis: AnalysisResult) -> str:
    lines = [
        "digraph CobDependency {",
        "  rankdir=LR;",
        '  graph [bgcolor="transparent", labelloc="t", '
        'label="CobDependency — mapa de dependências COBOL"];',
        '  node [shape=box, style="rounded,filled", fontname="Courier"];',
    ]
    for n in analysis.nodes:
        if n.type == "copybook":
            color, shape = "#7c4a03", "note"
        elif n.in_cycle:
            color, shape = "#7f1d2d", "box"
        elif n.orphan:
            color, shape = "#334155", "box"
        else:
            color, shape = "#0b3d66", "box"
        extra = ""
        if n.missing:
            extra = ', style="rounded,filled,dashed", color="#f59e0b"'
        label = n.label + ("\n(ausente)" if n.missing else "")
        lines.append(
            f'  "{_esc(n.id)}" [label="{_esc(label)}", shape={shape}, '
            f'fillcolor="{color}", fontcolor="white"{extra}];')
    for e in analysis.edges:
        if e.type == "copy":
            color, style, label = "#f59e0b", "dashed", "COPY"
        elif e.dynamic:
            color, style, label = "#e879f9", "dashed", "dinâmica"
        else:
            color, style, label = "#38bdf8", "solid", ""
        if e.count > 1:
            label = f"{label} ×{e.count}".strip()
        lines.append(
            f'  "{_esc(e.source)}" -> "{_esc(e.target)}" '
            f'[color="{color}", style="{style}", label="{_esc(label)}", '
            f'fontcolor="{color}", fontsize=9];')
    lines.append("}")
    return "\n".join(lines)


def render(analysis: AnalysisResult, fmt: str) -> tuple[bytes, str]:
    if fmt == "dot":
        return dot_graph(analysis).encode(), "text/vnd.graphviz"
    proc = subprocess.run(
        ["dot", f"-T{fmt}"], input=dot_graph(analysis).encode(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode(errors="replace")[:300])
    return proc.stdout, _MIME[fmt]
