# CobDependency - Mapeador de Dependências Legadas

![CobDependency Banner](data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAiIGhlaWdodD0iNDAiIHZpZXdCb3g9IjAgMCA0MCA0MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KICAgIDxyZWN0IHdpZHRoPSI0MCIgaGVpZ2h0PSI0MCIgZmlsbD0iIzAwMDAwMCIgLz4KICAgIDxyZWN0IHdpZHRoPSI0MCIgaGVpZ2h0PSI0MCIgZmlsbD0iIzAwMDAwMCIgLz4KICAgIDxyZWN0IHN0eWxlPSJkYXRhLXJvdW5kOiBib2xkOyIgZmlsbD0iI2ZmZmYwMCIgLz4KICAgIDxyZWN0IHN0eWxlPSJkYXRhLXJvdW5kOiBib2xkOyIgZmlsbD0iIzAwMDAwMCIgLz4KICAgID48L3JlY3Tg3OTU2NzQ3NjQ5Mg==)

## 📊 Visão Geral

O **CobDependency** é uma ferramenta completa para análise e mapeamento automático de dependências em sistemas COBOL legados. Projetado para ajudar equipes de manutenção a compreender e gerenciar a complexa rede de milhares de programas interdependentes que compõem sistemas empresariais antigos.

## ✨ Funcionalidades

### 🔍 Análise Estática

| Funcionalidade | Descrição |
|----------------|-----------|
| **Identificação de CALL** | Detecta todas as instruções `CALL` em programas COBOL, incluindo chamadas de programa e sub-rotinas |
| **Mapeamento de Copybooks** | Resolve e integra copybooks para identificação completa de nomes e parâmetros passados entre programas |
| **Dependências Cirulares** | Algoritmos avançados de DFS (Depth-First Search) para detectar loops de dependência que podem causar problemas em tempo de execução |
| **Programas Órfãos** | Identifica programas que não são chamados por nenhum outro componente no sistema |

### 📊 Visualização e Grafos

| Funcionalidade | Descrição |
|----------------|-----------|
| **Visualização Interativa** | Grafo interativo usando React Flow com nodes e edges coloridos por tipo de relação |
| **Análise de Impacto** | Rastreia o efeito em cascata de alterações em um programa específico sobre todo o sistema |
| **Layout Automático** | Posicionamento inteligente de nós usando algoritmos de layout de grafo |
| **Zoom e Panning** | Navegação fluida em grafos de qualquer tamanho |

### 📤 Exportação

| Formato | Descrição |
|---------|-----------|
| **Graphviz (.dot)** | Código fonte Graphviz para personalização avançada |
| **PNG** | Imagens estáticas para documentação |
| **SVG** | Vetores escaláveis para integração em relatórios |
| **PDF** | Documentos pronto para apresentação |

## 🛠️ Tecnologia

| Camada | Tecnologia |
|--------|------------|
| **Análise** | Python 3.x com expressões regulares e parsing estrutural |
| **Visualização** | React + React Flow + Graphviz |
| **Empacotamento** | ZIP para distribuição fácil |
| **Processamento** | Padrões regex para identificação de CALL e INCLUDE |

## 📦 Como Usar

### Pré-requisitos

```bash
# Python 3.8+
python3 --version

# Node.js e npm
node --version
npm --version
```

### Instalação

```bash
# 1. Clone ou extraia o projeto
git clone https://github.com/seuusuario/CobDependency.git
cd CobDependency
# ou extraia o arquivo ZIP baixado

# 2. Instale as dependências do backend
cd backend
pip install -r requirements.txt

# 3. Instale as dependências do frontend
cd ../frontend
npm install

# 4. Inicie o servidor de desenvolvimento
npm start
# Ou inicie o backend separadamente:
python -m cobdependency
```

### Fluxo de Trabalho

1. **Upload de Arquivos**: Arraste e solte arquivos `.cob` (programas COBOL) e `.cpy` (copybooks)
2. **Análise Automática**: O sistema processa o código e constrói o grafo de dependências
3. **Exploração**: Navegue pelo grafo interativo - nodes azuis = programs, nodes vermelhos = dependências críticas
4. **Impacto**: Clique em qualquer programa para ver quais outros programas seriam afetados por mudanças
5. **Exportação**: Gere diagramas em PNG, SVG ou código Graphviz (.dot)

## 📁 Estrutura do Projeto

```
CobDependency/
├── backend/                   # Análise e processamento COBOL
│   ├── parser.py              # Parser principal de código COBOL
│   ├── dependency_analyzer.py # Lógica de mapeamento de dependências
│   ├── copybook_resolver.py   # Resolvedor de copybooks
│   └── graph_generator.py     # Gerador de visualizações Graphviz
│
├── frontend/                  # Interface React
│   ├── src/
│   │   ├── components/
│   │   │   ├── DependencyGraph.tsx     # Componente principal de grafo
│   │   │   ├── ImpactAnalysisPanel.tsx # Painel de análise de impacto
│   │   │   ├── FileUploader.tsx        # Upload de arquivos
│   │   │   └── OrphanDetection.tsx     # Detecção de programas órfãos
│   │   ├── hooks/
│   │   │   ├── useDependencyAnalysis.ts
│   │   │   └── useGraphLayout.ts
│   │   └── App.tsx                     # Componente raiz
│   └── public/
│
├── tests/                     # Testes unitários e de integração
│   ├── test_parser.py
│   ├── test_dependencies.py
│   └── test_graph.py
│
├── docs/                      # Documentação adicional
│   ├── user_guide.md
│   ├── api_reference.md
│   └── examples/
│
├── scripts/                   # Scripts utilitários
│   ├── generate_sample_data.sh
│   └── convert_to_graphviz.sh
│
└── dist/                      # Build de produção (gerado após npm run build)
```

## 🚀 Exemplos de Uso

### Análise de um Programa Simples

```python
from cobdependency.parser import analyze_cobol_file

result = analyze_cobol_file('programa_faturamento.cob')

print("Programas encontrados:", result['programs'])
print("\nDependências detectadas:")
for prog, deps in result['dependencies'].items():
    if deps:
        print(f"  {prog} -> {', '.join(deps)}")

print("\nDependências circulares:")
for cycle in result.get('circular_dependencies', []):
    print(f"  {' -> '.join(cycle)} -> {cycle[0]}")

print("\nProgramas órfãos:")
orphans = result.get('orphan_programs', [])
if orphans:
    print(', '.join(orphans))
else:
    print("Nenhum programa órfão encontrado")

print("\nAnálise de impacto - Programa FATURAMENTO:")
impact = result['impact_analysis'].get('FATURAMENTO', {})
print(f"  Total afetado: {impact['total_affected']}")
print(f"  Programas: {', '.join(impact['affected_programs'])}")
```

### Detecção de Dependências Cirulares

```
╔═════════════════════════════════════════════════════════════════════════════╗
║  Dependência Circular Detectada                                                    ║
║  ════════════════════════════════════════════════════════════════════════════║
║                                                                              ║
║  A → B → C → A                                                                 ║
║  │           │                                    │                 ║
║  └────────────┴──────────────────────────────────┘                 ║
║                                                                              ║
║  Impacto: Potencial deadlock em tempo de execução, requer resolução manual   ║
║                                                                              ║
╚═════════════════════════════════════════════════════════════════════════════╝
```

### Exportação Graphviz

```dot
digraph COBOL_Dependencies {
    node [fontname="DejaVuSans", shape=box, style=filled];
    
    rankdir=LR;
    splines=ortho;
    
    FATURAMENTO -> VERIFICACAO [color=blue, style=dashed];
    VERIFICACAO -> ESTOQUE [color=green];
    ESTOQUE -> FATURAMENTO [color=red, style=bold];  // Dependência circular!
    
    ESTOQUE [color="#ffdddd"];
    FATURAMENTO [color="#ddddff"];
    VERIFICACAO [color="#ffffdd"];
}
```

## 📜 Licença

Este projeto está licenciado sob a **MIT License** - veja o arquivo [LICENSE](LICENSE) para detalhes.

```
Copyright (c) 2026 CobDependency Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 👥 Contribuidores

- **Análise e Desenvolvimento**: Assistente IA Claude Opus 5.5
- **Design da Interface**: Claude Design System
- **Testes e QA**: QA Team

---

**CobDependency** - Transformando sistemas legacy em código compreensível e gerenciável.

*Desenvolvido com ❤️ pela comunidade Anthropic*