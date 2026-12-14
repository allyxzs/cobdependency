"""API do CobDependency.

Cada análise ganha um ``analysis_id`` próprio (loja em memória limitada,
com TTL): impacto e exportação usam esse id, então sessões simultâneas
não se sobrescrevem como acontecia com o cache global da 0.2.0.
"""
import os
import time
import uuid
from collections import OrderedDict
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from . import __version__
from .analyzer import DependencyAnalyzer
from .exporter import render
from .models import AnalysisResult, AnalyzeResponse, ImpactResult

MAX_FILES = int(os.environ.get("COBDEPENDENCY_MAX_FILES", "200"))
MAX_FILE_BYTES = int(os.environ.get("COBDEPENDENCY_MAX_FILE_BYTES", str(2 * 1024 * 1024)))
MAX_TOTAL_BYTES = int(os.environ.get("COBDEPENDENCY_MAX_TOTAL_BYTES", str(20 * 1024 * 1024)))
STORE_MAX = 32
STORE_TTL_SECONDS = 3600
EXTENSIONS = (".cob", ".cbl", ".cpy", ".copy", ".cobol", ".txt")

app = FastAPI(title="CobDependency API", version=__version__)
_origins = os.environ.get(
    "COBDEPENDENCY_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(
    CORSMiddleware, allow_origins=[o.strip() for o in _origins if o.strip()],
    allow_methods=["GET", "POST"], allow_headers=["*"])
analyzer = DependencyAnalyzer()
_store: "OrderedDict[str, tuple[float, AnalysisResult]]" = OrderedDict()


def _save(analysis: AnalysisResult) -> str:
    analysis_id = uuid.uuid4().hex
    _store[analysis_id] = (time.time(), analysis)
    while len(_store) > STORE_MAX:
        _store.popitem(last=False)
    return analysis_id


def _load(analysis_id: str | None) -> AnalysisResult:
    now = time.time()
    for key in [k for k, (ts, _) in _store.items() if now - ts > STORE_TTL_SECONDS]:
        del _store[key]
    if analysis_id:
        entry = _store.get(analysis_id)
        if entry is None:
            raise HTTPException(404, "Análise não encontrada ou expirada; analise novamente.")
        _store.move_to_end(analysis_id)
        return entry[1]
    if not _store:  # compatibilidade com clientes antigos sem id
        raise HTTPException(409, "Analise arquivos primeiro.")
    return next(reversed(_store.values()))[1]


@app.get("/api/health")
def health():
    return {"status": "ok", "version": __version__}


async def read_sources(files: list[UploadFile]) -> dict[str, str]:
    if len(files) > MAX_FILES:
        raise HTTPException(413, f"Máximo de {MAX_FILES} arquivos por análise.")
    sources: dict[str, str] = {}
    total = 0
    for file in files:
        name = file.filename or "unnamed.cob"
        if not name.lower().endswith(EXTENSIONS):
            raise HTTPException(400, f"Arquivo não suportado: {name}")
        if name in sources:
            raise HTTPException(400, f"Arquivo duplicado no envio: {name}")
        data = await file.read()
        total += len(data)
        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(413, f"{name} passa de {MAX_FILE_BYTES // 1024} KiB.")
        if total > MAX_TOTAL_BYTES:
            raise HTTPException(413, "Envio total passa do limite permitido.")
        sources[name] = data.decode("utf-8", errors="replace")
    if not sources:
        raise HTTPException(400, "Envie pelo menos um arquivo fonte.")
    return sources


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(files: list[UploadFile] = File(...)):
    analysis = analyzer.analyze(await read_sources(files))
    return {"analysis": analysis, "analysis_id": _save(analysis)}


@app.post("/api/impact/{program}", response_model=ImpactResult)
async def impact(program: str, analysis_id: str | None = Query(default=None)):
    try:
        return analyzer.impact(_load(analysis_id), program)
    except KeyError:
        raise HTTPException(404, f"Programa ou copybook não encontrado: {program.upper()}")


@app.post("/api/export/{fmt}")
async def export(fmt: str, analysis_id: str | None = Query(default=None)):
    if fmt not in {"dot", "png", "svg", "pdf"}:
        raise HTTPException(400, "Formato deve ser dot, png, svg ou pdf.")
    try:
        data, mime = render(_load(analysis_id), fmt)
    except FileNotFoundError:
        raise HTTPException(503, "Executável do Graphviz (dot) não instalado.")
    except TimeoutError:
        raise HTTPException(504, "Graphviz demorou demais para renderizar.")
    except RuntimeError as exc:
        raise HTTPException(502, f"Graphviz falhou: {exc}")
    return Response(data, media_type=mime, headers={
        "Content-Disposition": f"attachment; filename=cobdependency.{fmt}"})


# Frontend compilado (Docker): a 0.2.0 copiava o dist mas nunca servia.
_static = Path(os.environ.get("COBDEPENDENCY_STATIC_DIR", "static"))
if _static.is_dir():
    app.mount("/", StaticFiles(directory=_static, html=True), name="static")
