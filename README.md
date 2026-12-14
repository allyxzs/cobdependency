# CobDependency

![Versão](https://img.shields.io/badge/vers%C3%A3o-0.3.0-38bdf8)
![Python](https://img.shields.io/badge/Python-3.12-3776ab)
![React](https://img.shields.io/badge/React-19-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688)
![CI](https://github.com/allyxzs/cobdependency/actions/workflows/ci.yml/badge.svg)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

> **Planta do mainframe** — mapeie o risco escondido em sistemas COBOL legados.

![Grafo real dos exemplos](docs/assets/cover.png)

O CobDependency analisa estaticamente programas COBOL e copybooks e desenha
a planta das dependências: quem chama quem, onde estão os **ciclos**, quais
programas são **órfãos** (ninguém chama), o que está **ausente** do envio e
qual é o **impacto transitivo** de alterar cada nó — por profundidade.

![Demonstração](docs/assets/demo.gif)

## O que a 0.3.0 faz

- **Chamadas dinâmicas resolvidas**: `MOVE 'AUDIT-SVC' TO WS-X` + `CALL WS-X`
  e cláusula `VALUE` são rastreados na ordem do fonte (inclusive
  `MOVE identificador TO identificador`). O que não dá para saber aparece
  como não resolvido, com identificador e linha — nunca chutado.
- **Parser mais fiel**: comentários de coluna 7 e `*>`, texto dentro de
  literais não vira chamada falsa, programas aninhados no mesmo arquivo,
  `COPY nome IN/OF biblioteca`, copybook entre aspas, e arquivo `.cpy`
  não é mais contado como programa.
- **Ciclos por SCC (Tarjan)**, incluindo laço próprio; **fan-in/fan-out**
  por nó; arestas agregadas com contagem; programas duplicados, ausentes
  e copybooks ausentes viram avisos explícitos.
- **Impacto por profundidade** para programa *ou* copybook.
- **Sessões isoladas**: cada análise tem `analysis_id` próprio (loja em
  memória limitada, com TTL) — impacto/exportação não se misturam entre
  usuários, como acontecia com o cache global da 0.2.0.
- **Limites de envio** (200 arquivos, 2 MiB/arquivo, 20 MiB total,
  ajustáveis por variáveis de ambiente), CORS restrito por padrão e
  erros em pt-BR.
- **Interface “planta do mainframe”**: arrastar-e-soltar, lista de
  arquivos removível, busca no grafo, legenda, avisos, não resolvidas,
  foco visível de 3px, `aria-live`, sem fontes externas (funciona offline).
- **Docker de verdade**: a imagem serve API **e** frontend compilado na
  mesma porta (a 0.2.0 copiava o `dist` mas nunca servia), usuário
  não-root, healthcheck e `npm ci` com lockfile.

![Impacto](docs/assets/impacto.png)

## Executar com Docker

```bash
docker compose up --build
```

Abra `http://localhost:8000` (interface + API). A documentação OpenAPI
fica em `http://localhost:8000/docs`. A imagem inclui o Graphviz para
exportar PNG/SVG/PDF.

## Executar em desenvolvimento

Backend (Python 3.12):

```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload   # http://localhost:8000
```

Frontend (Node 20+), em outro terminal:

```bash
cd frontend
npm ci
npm run dev                     # http://localhost:5173 (proxy /api → :8000)
```

`VITE_API_URL` aponta o frontend para outra API, se necessário.

## API

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/health` | `{"status":"ok","version":"0.3.0"}` |
| `POST` | `/api/analyze` | multipart `files` → `{analysis, analysis_id}` |
| `POST` | `/api/impact/{programa-ou-copybook}?analysis_id=…` | dependentes por profundidade |
| `POST` | `/api/export/{dot\|png\|svg\|pdf}?analysis_id=…` | grafo via Graphviz |

Sem `analysis_id`, impacto/exportação usam a análise mais recente
(compatibilidade); o recomendado é sempre passar o id recebido.

Experimente com os exemplos de `examples/` — `MAIN` chama `CUSTOMER-SVC`,
resolve `AUDIT-SVC` por `MOVE`, usa o copybook `CUSTOMER-REC` e chama
`PAYMENT-SVC`, que não é enviado de propósito para aparecer como ausente.
`AUDIT-SVC ⇄ CUSTOMER-SVC` forma o ciclo.

## Testes

```bash
cd backend && python -m pytest -q   # 18 testes
cd frontend && npm test             # 4 testes (Vitest)
cd frontend && npm run build        # tsc + Vite
```

![Verificação](docs/assets/terminal.png)

## Limites honestos

- É análise **estática de um subconjunto pragmático** de COBOL, sem
  compilador: `CALL` montado em tempo de execução (ex.: valor vindo de
  arquivo/tela), `COPY ... REPLACING`, pré-processadores e dialetos
  exóticos podem escapar. O desconhecido é reportado, não inventado.
- A loja de análises vive **na memória do processo** (32 análises, TTL de
  1h): reiniciar o servidor apaga os `analysis_id`. Não há banco nem
  autenticação — rode em rede confiável.
- PNG/SVG/PDF dependem do executável `dot` do Graphviz (incluso no
  Docker); sem ele, a API responde 503 e o DOT continua disponível.
- Os diagramas deste README foram gerados dos dados reais da análise de
  `examples/`; prints da interface no navegador ainda serão capturados.

## Estrutura

```text
CobDependency/
├── backend/
│   ├── app/            # parser, analisador, exportador, API
│   ├── tests/          # 18 testes
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/            # React 19 + TypeScript + @xyflow/react
│   └── package-lock.json
├── examples/           # MAIN, CUSTOMER-SVC, AUDIT-SVC, CUSTOMER-REC
├── docs/assets/        # cover, demo.gif e prints
├── Dockerfile
├── docker-compose.yml
├── CHANGELOG.md
└── README.md
```

## Licença

MIT. Consulte `LICENSE`.
