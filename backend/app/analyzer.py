"""Construção do grafo de dependências, ciclos (SCC de Tarjan),
órfãos, ausentes e impacto transitivo com profundidade."""
from collections import Counter, defaultdict, deque

from .cobol_parser import CobolParser
from .models import (
    AnalysisResult, CallReference, CopybookReference, GraphEdge,
    GraphNode, ImpactResult,
)


class DependencyAnalyzer:
    def analyze(self, sources: dict[str, str]) -> AnalysisResult:
        parser = CobolParser()
        parsed = []
        uploaded_copybooks = set()
        for filename, source in sources.items():
            if filename.lower().endswith((".cpy", ".copy")):
                uploaded_copybooks.add(
                    filename.rsplit("/", 1)[-1].rsplit(".", 1)[0].upper())
            parsed.extend(parser.parse_file(filename, source))

        program_defs = [p for p in parsed if not p.is_copybook_file]
        counts = Counter(p.name for p in program_defs)
        duplicates = sorted(n for n, c in counts.items() if c > 1)
        programs = sorted(counts)
        program_set = set(programs)

        referenced_copybooks = {c["copybook"] for p in parsed for c in p.copybooks}
        copybooks = sorted(uploaded_copybooks | referenced_copybooks)
        missing_copybooks = sorted(referenced_copybooks - uploaded_copybooks)

        calls = []
        for p in parsed:
            for c in p.calls:
                calls.append(CallReference(
                    **c, resolved=bool(c["target"] and c["target"] in program_set)))
        copies = []
        for p in parsed:
            for c in p.copybooks:
                copies.append(CopybookReference(
                    **c, resolved=c["copybook"] in uploaded_copybooks))

        missing_programs = sorted(
            {c.target for c in calls if c.target and c.target not in program_set})

        # Arestas agregadas (mesmo par conta uma vez, com count).
        edge_counts: Counter = Counter()
        edge_dynamic: dict = {}
        adjacency: dict[str, set[str]] = defaultdict(set)
        reverse: dict[str, set[str]] = defaultdict(set)
        for c in calls:
            if c.target and c.target in program_set and c.caller in program_set:
                key = ("call", c.caller, c.target)
                edge_counts[key] += 1
                edge_dynamic[key] = edge_dynamic.get(key, False) or c.kind == "dynamic"
                adjacency[c.caller].add(c.target)
                reverse[c.target].add(c.caller)
        for c in copies:
            source = c.program if c.program in program_set else f"copy:{c.program}"
            edge_counts[("copy", source, f"copy:{c.copybook}")] += 1

        cycles = self._cycles(programs, adjacency)
        in_cycle = {n for cycle in cycles for n in cycle}
        fan_out = {p: len(adjacency.get(p, ())) for p in programs}
        fan_in = {p: len(reverse.get(p, ())) for p in programs}
        orphans = sorted(p for p in programs if fan_in[p] == 0)

        nodes = [GraphNode(
            id=p, label=p, orphan=fan_in[p] == 0, in_cycle=p in in_cycle,
            fan_in=fan_in[p], fan_out=fan_out[p]) for p in programs]
        nodes += [GraphNode(
            id=f"copy:{c}", label=c, type="copybook",
            missing=c in missing_copybooks) for c in copybooks]
        edges = [GraphEdge(
            id=f"{kind}:{src}->{dst}", source=src, target=dst, type=kind,
            dynamic=edge_dynamic.get((kind, src, dst), False), count=n)
            for (kind, src, dst), n in sorted(edge_counts.items())]

        unresolved = [c for c in calls if not c.resolved]
        warnings = []
        if duplicates:
            warnings.append(
                "Programas definidos mais de uma vez (chamadas somadas): "
                + ", ".join(duplicates))
        if missing_programs:
            warnings.append(
                "Programas chamados mas não enviados: "
                + ", ".join(missing_programs))
        if missing_copybooks:
            warnings.append(
                "Copybooks referenciados mas não enviados: "
                + ", ".join(missing_copybooks))

        metrics = {
            "programs": len(programs),
            "copybooks": len(copybooks),
            "calls": len(calls),
            "resolved_calls": sum(c.resolved for c in calls),
            "dynamic_calls": sum(c.kind == "dynamic" for c in calls),
            "dynamic_resolved": sum(
                c.kind == "dynamic" and c.resolved for c in calls),
            "copybook_references": len(copies),
            "edges": len(edges),
            "cycles": len(cycles),
            "orphans": len(orphans),
            "missing_programs": len(missing_programs),
            "missing_copybooks": len(missing_copybooks),
        }
        return AnalysisResult(
            programs=programs, copybooks=copybooks, calls=calls,
            copybook_references=copies, nodes=nodes, edges=edges,
            cycles=cycles, orphans=orphans,
            unresolved_dynamic_calls=unresolved, metrics=metrics,
            missing_programs=missing_programs,
            missing_copybooks=missing_copybooks,
            duplicate_programs=duplicates, warnings=warnings)

    def impact(self, analysis: AnalysisResult, target: str) -> ImpactResult:
        """Quem depende (transitivamente) do alvo. Aceita programa ou
        copybook; profundidade 1 = dependente direto."""
        target = target.upper()
        node_id = target
        if target not in analysis.programs:
            if target in analysis.copybooks:
                node_id = f"copy:{target}"
            else:
                raise KeyError(target)
        reverse: dict[str, set[str]] = defaultdict(set)
        for e in analysis.edges:
            reverse[e.target].add(e.source)
        depth = {node_id: 0}
        queue = deque([node_id])
        while queue:
            node = queue.popleft()
            for parent in reverse.get(node, ()):
                if parent not in depth:
                    depth[parent] = depth[node] + 1
                    queue.append(parent)
        by_depth: dict[int, list[str]] = defaultdict(list)
        for node, d in depth.items():
            if d:
                by_depth[d].append(node.removeprefix("copy:"))
        affected = sorted(n for group in by_depth.values() for n in group)
        return ImpactResult(
            target=target, affected=affected, total=len(affected),
            by_depth={d: sorted(v) for d, v in sorted(by_depth.items())})

    @staticmethod
    def _cycles(nodes, graph):
        """Componentes fortemente conexos (Tarjan iterativo): cada SCC com
        mais de um nó — ou um laço próprio — é um ciclo."""
        index, low, on_stack, stack, result = {}, {}, set(), [], []
        counter = 0
        for root in nodes:
            if root in index:
                continue
            work = [(root, iter(sorted(graph.get(root, ()))))]
            index[root] = low[root] = counter
            counter += 1
            stack.append(root)
            on_stack.add(root)
            while work:
                node, it = work[-1]
                advanced = False
                for nxt in it:
                    if nxt not in index:
                        index[nxt] = low[nxt] = counter
                        counter += 1
                        stack.append(nxt)
                        on_stack.add(nxt)
                        work.append((nxt, iter(sorted(graph.get(nxt, ())))))
                        advanced = True
                        break
                    if nxt in on_stack:
                        low[node] = min(low[node], index[nxt])
                if advanced:
                    continue
                work.pop()
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    scc = []
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        scc.append(member)
                        if member == node:
                            break
                    if len(scc) > 1 or node in graph.get(node, ()):
                        result.append(sorted(scc))
        return sorted(result)
