from collections import defaultdict, deque
from .cobol_parser import CobolParser
from .models import *

class DependencyAnalyzer:
    def analyze(self, sources: dict[str, str]) -> AnalysisResult:
        parser = CobolParser(); parsed = []
        for filename, source in sources.items():
            parsed.append(parser.parse(filename, source))
        programs = sorted({p.name for p in parsed})
        copybooks = sorted({c['copybook'] for p in parsed for c in p.copybooks} | {n.rsplit('/',1)[-1].rsplit('.',1)[0].upper() for n in sources if n.lower().endswith(('.cpy','.copy'))})
        calls = [CallReference(**c, resolved=c['target'] in programs if c['target'] else False) for p in parsed for c in p.calls]
        calls = [c.model_copy(update={'resolved': bool(c.target and c.target in programs)}) for c in calls]
        copies = [CopybookReference(**c, resolved=c['copybook'] in copybooks) for p in parsed for c in p.copybooks]
        adjacency = defaultdict(set); reverse = defaultdict(set)
        for c in calls:
            if c.target and c.target in programs:
                adjacency[c.caller].add(c.target); reverse[c.target].add(c.caller)
        nodes = [GraphNode(id=p, label=p, orphan=p not in reverse) for p in programs]
        nodes += [GraphNode(id=f'copy:{c}', label=c, type='copybook') for c in copybooks]
        edges = [GraphEdge(id=f'call:{i}', source=c.caller, target=c.target, type='call', dynamic=c.kind=='dynamic') for i,c in enumerate(calls) if c.target and c.target in programs]
        edges += [GraphEdge(id=f'copy:{i}', source=c.program, target=f'copy:{c.copybook}', type='copy') for i,c in enumerate(copies)]
        cycles = self._cycles(programs, adjacency)
        orphans = sorted({n.id for n in nodes if n.type=='program' and n.orphan})
        unresolved = [c for c in calls if not c.resolved]
        return AnalysisResult(programs=programs, copybooks=copybooks, calls=calls, copybook_references=copies, nodes=nodes, edges=edges, cycles=cycles, orphans=orphans, unresolved_dynamic_calls=unresolved, metrics={'programs':len(programs),'copybooks':len(copybooks),'calls':len(calls),'resolved_calls':sum(c.resolved for c in calls),'cycles':len(cycles),'orphans':len(orphans)})

    def impact(self, analysis: AnalysisResult, target: str) -> ImpactResult:
        reverse=defaultdict(set)
        for e in analysis.edges:
            if e.type=='call': reverse[e.target].add(e.source)
        seen={target}; queue=deque([target])
        while queue:
            for parent in reverse[queue.popleft()]:
                if parent not in seen: seen.add(parent); queue.append(parent)
        affected=sorted(seen-{target})
        return ImpactResult(target=target, affected=affected, total=len(affected))

    def _cycles(self, nodes, graph):
        found=[]; visiting=set(); visited=set(); stack=[]
        def dfs(node):
            visiting.add(node); stack.append(node)
            for nxt in graph[node]:
                if nxt in visiting:
                    cycle=stack[stack.index(nxt):]
                    if cycle not in found: found.append(cycle)
                elif nxt not in visited: dfs(nxt)
            stack.pop(); visiting.remove(node); visited.add(node)
        for node in nodes:
            if node not in visited: dfs(node)
        return found
