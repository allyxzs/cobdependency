# Changelog

## 0.3.0 — 2026-12-14

### Corrigido
- A análise quebrava com `TypeError` (kwarg `resolved` duplicado): 2 dos
  4 testes da 0.2.0 já falhavam no código publicado.
- Arquivo `.cpy` era contado também como programa (órfão fantasma).
- Cache global compartilhado: impacto/exportação de uma sessão podiam
  usar a análise de outra. Agora cada análise tem `analysis_id` próprio.
- Docker copiava o frontend compilado mas nunca o servia; agora API e
  interface respondem na mesma porta.
- Exportação sem timeout e com erro do Graphviz virando 500 genérico.

### Novo
- Resolução de `CALL` dinâmico por `MOVE` literal, cláusula `VALUE` e
  propagação entre identificadores, na ordem do fonte.
- Comentários (`*>`, coluna 7) e literais não geram chamadas falsas;
  programas aninhados; `COPY ... IN/OF biblioteca`; copybook entre aspas.
- Ciclos por SCC de Tarjan (inclui laço próprio), fan-in/fan-out,
  arestas agregadas com contagem, avisos de duplicados/ausentes,
  impacto de copybook e por profundidade.
- Limites de envio (arquivos/tamanho), CORS restrito configurável,
  erros em pt-BR, `/api/health` com versão.
- Interface “planta do mainframe”: arrastar-e-soltar, remover arquivos,
  busca, legenda, avisos, não resolvidas, acessibilidade (foco 3px,
  aria-live), sem fontes externas.
- `package-lock.json` + `npm ci`, dependências atualizadas
  (React 19, @xyflow/react 13, Vite 8, FastAPI 0.168, Pydantic 2.14),
  `requirements-dev.txt` separado, imagem não-root com healthcheck.
- 18 testes de backend + 4 de frontend; CI com auditoria `pip-audit`
  e smoke test do Docker.

## 0.2.0

- Primeira versão pública: upload múltiplo, grafo React Flow + Dagre,
  ciclos por DFS, órfãos, impacto transitivo e exportação
  DOT/PNG/SVG/PDF via Graphviz.
