from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from .analyzer import DependencyAnalyzer
from .exporter import render
from .models import AnalyzeResponse, AnalysisResult, ImpactResult

app=FastAPI(title='CobDependency API', version='1.0.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
analyzer=DependencyAnalyzer(); cache: AnalysisResult|None=None

@app.get('/api/health')
def health(): return {'status':'ok'}

async def read_sources(files):
    sources={}
    for file in files:
        name=file.filename or 'unnamed.cob'; data=await file.read()
        if not name.lower().endswith(('.cob','.cbl','.cpy','.copy','.cobol','.txt')): raise HTTPException(400, f'Unsupported file: {name}')
        sources[name]=data.decode('utf-8', errors='replace')
    if not sources: raise HTTPException(400,'At least one source file is required')
    return sources

@app.post('/api/analyze', response_model=AnalyzeResponse)
async def analyze(files: list[UploadFile]=File(...)):
    global cache
    cache=analyzer.analyze(await read_sources(files)); return {'analysis':cache}

@app.post('/api/impact/{program}', response_model=ImpactResult)
async def impact(program: str):
    if cache is None: raise HTTPException(409,'Analyze files first')
    return analyzer.impact(cache, program.upper())

@app.post('/api/export/{fmt}')
async def export(fmt: str):
    if cache is None: raise HTTPException(409,'Analyze files first')
    if fmt not in {'dot','png','svg','pdf'}: raise HTTPException(400,'Format must be dot, png, svg or pdf')
    try: data,mime=render(cache,fmt)
    except FileNotFoundError: raise HTTPException(503,'Graphviz executable is not installed')
    return Response(data, media_type=mime, headers={'Content-Disposition':f'attachment; filename=cobdependency.{fmt}'})
