from pydantic import BaseModel, Field
from typing import Literal

class CallReference(BaseModel):
    caller: str
    target: str | None = None
    line: int
    kind: Literal['static', 'dynamic']
    resolved: bool
    raw: str

class CopybookReference(BaseModel):
    program: str
    copybook: str
    line: int
    resolved: bool

class GraphNode(BaseModel):
    id: str
    label: str
    type: Literal['program', 'copybook'] = 'program'
    orphan: bool = False

class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: Literal['call', 'copy']
    dynamic: bool = False

class AnalysisResult(BaseModel):
    programs: list[str]
    copybooks: list[str]
    calls: list[CallReference]
    copybook_references: list[CopybookReference]
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    cycles: list[list[str]]
    orphans: list[str]
    unresolved_dynamic_calls: list[CallReference]
    metrics: dict[str, int]

class ImpactResult(BaseModel):
    target: str
    affected: list[str]
    total: int

class AnalyzeResponse(BaseModel):
    analysis: AnalysisResult
