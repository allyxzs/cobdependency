# CobDependency

> Mapeie o risco escondido em sistemas COBOL legados.

CobDependency é uma aplicação web para análise estática de programas COBOL. Ela identifica chamadas estáticas e dinâmicas, resolve copybooks, encontra ciclos e programas órfãos, calcula impacto transitivo e transforma tudo em um grafo navegável.

## O que está implementado

O backend FastAPI expõe análise por upload múltiplo em `POST /api/analyze`, impacto em `POST /api/impact/{program}`, exportação em `POST /api/export/{dot|png|svg|pdf}` e health check em `GET /api/health`. O parser reconhece `PROGRAM-ID`, `CALL 'PROGRAMA'`, `CALL "PROGRAMA"`, `CALL IDENTIFICADOR` e `COPY COPYBOOK`, preservando linha, tipo e texto bruto. Chamadas dinâmicas ficam explicitamente marcadas como não resolvidas. A análise constrói nós e arestas de programas e copybooks, detecta ciclos por DFS e calcula órfãos pelo grafo reverso.

O frontend React + TypeScript + Vite permite selecionar múltiplos arquivos, executar a análise, explorar o grafo React Flow com layout Dagre, clicar em um programa para visualizar o impacto e baixar DOT, PNG, SVG ou PDF. A interface é responsiva e não depende de dados simulados.

## Executar com Docker

```bash
docker compose up --build
```

A API ficará disponível em `http://localhost:8000`. A documentação OpenAPI fica em `http://localhost:8000/docs`. O container usa Python 3.12 e instala o Graphviz para exportações rasterizadas e vetoriais.

## Executar em desenvolvimento

Backend:

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend, em outro terminal:

```bash
cd frontend
npm install
npm run dev
```

O frontend utiliza `VITE_API_URL` quando definida; por padrão, chama `http://localhost:8000`.

## Testes

Os testes de backend estão em `backend/tests` e cobrem ciclos, órfãos, impacto, copybooks, upload e health check. O frontend possui o script Vitest configurado no `package.json`; testes de componentes podem ser adicionados em `frontend/src` conforme a evolução da interface.

```bash
cd backend && pytest
cd frontend && npm test
```

## Estrutura

```text
CobDependency/
├── backend/
│   ├── app/
│   │   ├── analyzer.py
│   │   ├── cobol_parser.py
│   │   ├── exporter.py
│   │   ├── main.py
│   │   └── models.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── Graph.tsx
│   │   ├── api.ts
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.ts
├── examples/
├── Dockerfile
├── docker-compose.yml
├── LICENSE
└── README.md
```

Repositório de referência: https://github.com/allyxzs/cobdependency

## Licença

MIT. Consulte `LICENSE`.
