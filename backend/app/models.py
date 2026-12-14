"""Modelos da API do CobDependency (todos os campos novos têm padrão,
então respostas antigas continuam válidas)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class CallReference(BaseModel):
    caller: str
    target: Optional[str] = None
    line: int
    kind: Literal["static", "dynamic"]
    resolved: bool
    raw: str
    # Para CALL dinâmico: identificador usado e como o alvo foi descoberto
    # ("move" = MOVE literal, "value" = cláusula VALUE, None = não descoberto).
    identifier: Optional[str] = None
    via: Optional[Literal["move", "value"]] = None


class CopybookReference(BaseModel):
    program: str
    copybook: str
    line: int
    resolved: bool
    library: Optional[str] = None


class GraphNode(BaseModel):
    id: str
    label: str
    type: Literal["program", "copybook"] = "program"
    orphan: bool = False
    missing: bool = False
    in_cycle: bool = False
    fan_in: int = 0
    fan_out: int = 0


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: Literal["call", "copy"]
    dynamic: bool = False
    count: int = 1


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
    missing_programs: list[str] = Field(default_factory=list)
    missing_copybooks: list[str] = Field(default_factory=list)
    duplicate_programs: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ImpactResult(BaseModel):
    target: str
    affected: list[str]
    total: int
    by_depth: dict[int, list[str]] = Field(default_factory=dict)


class AnalyzeResponse(BaseModel):
    analysis: AnalysisResult
    analysis_id: str
