import subprocess
from .models import AnalysisResult

def dot_graph(analysis: AnalysisResult) -> str:
    lines=['digraph CobDependency {','  rankdir=LR;','  graph [bgcolor="transparent"];','  node [shape=box, style="rounded,filled", fontname="Arial"];']
    for n in analysis.nodes:
        color='#172554' if n.type=='program' else '#164e63'
        if n.orphan: color='#78350f'
        lines.append(f'  "{n.id}" [label="{n.label}", fillcolor="{color}", fontcolor="white"];')
    for e in analysis.edges:
        style='dashed' if e.dynamic else 'solid'; color='#f59e0b' if e.type=='copy' else '#38bdf8'
        lines.append(f'  "{e.source}" -> "{e.target}" [color="{color}", style="{style}"];')
    lines.append('}'); return '\n'.join(lines)

def render(analysis: AnalysisResult, fmt: str) -> tuple[bytes,str]:
    if fmt=='dot': return dot_graph(analysis).encode(), 'text/vnd.graphviz'
    proc=subprocess.run(['dot', f'-T{fmt}'], input=dot_graph(analysis).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    mime={'png':'image/png','svg':'image/svg+xml','pdf':'application/pdf'}[fmt]
    return proc.stdout,mime
