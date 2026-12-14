import { useMemo, useState } from 'react';
import { analyze, download, impact, type Analysis, type Impact } from './api';
import Graph from './Graph';

const ACCEPT = '.cob,.cbl,.cpy,.copy,.cobol,.txt';

function mergeFiles(current: File[], incoming: File[]): File[] {
  const seen = new Set(current.map((f) => `${f.name}:${f.size}`));
  return [...current, ...incoming.filter((f) => !seen.has(`${f.name}:${f.size}`))];
}

export default function App() {
  const [files, setFiles] = useState<File[]>([]);
  const [data, setData] = useState<Analysis>();
  const [analysisId, setAnalysisId] = useState('');
  const [selected, setSelected] = useState('');
  const [impactData, setImpact] = useState<Impact>();
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState('');
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('');
  const [dragging, setDragging] = useState(false);

  const affected = useMemo(
    () => new Set(impactData?.affected ?? []), [impactData]);

  async function run() {
    setLoading(true); setError(''); setSelected(''); setImpact(undefined);
    try {
      const result = await analyze(files);
      setData(result.analysis);
      setAnalysisId(result.analysisId);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally { setLoading(false); }
  }

  async function select(program: string) {
    setSelected(program);
    try {
      setImpact(await impact(program, analysisId));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  async function exportAs(format: string) {
    setExporting(format); setError('');
    try {
      await download(format, analysisId);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally { setExporting(''); }
  }

  const metrics: [string, number][] = data ? [
    ['Programas', data.metrics.programs],
    ['Chamadas', data.metrics.calls],
    ['Dinâmicas resolvidas', data.metrics.dynamic_resolved ?? 0],
    ['Ciclos', data.metrics.cycles],
    ['Órfãos', data.metrics.orphans],
    ['Ausentes', (data.metrics.missing_programs ?? 0) + (data.metrics.missing_copybooks ?? 0)],
  ] : [];

  return (
    <main>
      <div className="punch" aria-hidden="true" />
      <header>
        <div>
          <span className="eyebrow">PLANTA DO MAINFRAME · FOLHA 01</span>
          <h1>Cob<span>Dependency</span></h1>
          <p>Mapeie o risco escondido em seus sistemas COBOL: chamadas,
            ciclos, órfãos, ausentes e o impacto de cada alteração.</p>
        </div>
        <div className="actions">
          <label className="upload">
            Adicionar fontes
            <input type="file" multiple accept={ACCEPT}
              onChange={(e) => setFiles((cur) =>
                mergeFiles(cur, Array.from(e.target.files || [])))} />
          </label>
          <button type="button" onClick={run} disabled={!files.length || loading}>
            {loading ? 'Analisando…' : 'Analisar projeto'}
          </button>
        </div>
      </header>

      <section
        className={`dropzone${dragging ? ' dragging' : ''}`}
        aria-label="Área para soltar arquivos COBOL"
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault(); setDragging(false);
          setFiles((cur) => mergeFiles(cur, Array.from(e.dataTransfer.files)));
        }}>
        {files.length === 0
          ? <p>Arraste programas <code>.cob</code>/<code>.cbl</code> e copybooks
              <code>.cpy</code> para cá — ou use “Adicionar fontes”.</p>
          : <>
              <ul className="filelist">
                {files.map((f) => (
                  <li key={`${f.name}:${f.size}`}>
                    <span>{f.name}</span>
                    <button type="button" className="ghost"
                      aria-label={`Remover ${f.name}`}
                      onClick={() => setFiles(files.filter((x) => x !== f))}>×</button>
                  </li>
                ))}
              </ul>
              <button type="button" className="ghost" onClick={() => setFiles([])}>
                Limpar tudo
              </button>
            </>}
      </section>

      <div aria-live="polite">
        {error && <div className="error" role="alert">{error}</div>}
      </div>

      {data ? <>
        <section className="metrics" aria-label="Métricas da análise">
          {metrics.map(([label, value]) => (
            <div className="metric" key={label}><small>{label}</small><strong>{value}</strong></div>
          ))}
        </section>

        {data.warnings.length > 0 && (
          <section className="warnings" aria-label="Avisos da análise">
            {data.warnings.map((w) => <p key={w}>⚠ {w}</p>)}
          </section>
        )}

        <section className="toolbar">
          <label className="search">
            Buscar no grafo
            <input type="search" value={filter} placeholder="ex.: CUSTOMER"
              onChange={(e) => setFilter(e.target.value)} />
          </label>
          <div className="legend" aria-label="Legenda">
            <span><i className="sw program" />programa</span>
            <span><i className="sw cycle" />em ciclo</span>
            <span><i className="sw orphan" />órfão</span>
            <span><i className="sw copybook" />copybook</span>
            <span><i className="sw dynamic" />chamada dinâmica</span>
          </div>
          <div className="exports" aria-label="Exportar grafo">
            {['dot', 'png', 'svg', 'pdf'].map((f) => (
              <button key={f} type="button" className="secondary"
                disabled={exporting !== ''} onClick={() => exportAs(f)}>
                {exporting === f ? '…' : f.toUpperCase()}
              </button>
            ))}
          </div>
        </section>

        <section className="workspace">
          <Graph analysis={data} selected={selected} affected={affected}
            filter={filter} onSelect={select} />
          <aside>
            <h2>{selected || 'Selecione um nó'}</h2>
            {selected && impactData ? <>
              <p className="muted">Impacto transitivo de alterar {selected}</p>
              <div className="impact-number">{impactData.total}</div>
              <p>{impactData.total === 1 ? 'programa depende' : 'programas dependem'} dele</p>
              {Object.entries(impactData.by_depth).map(([depth, names]) => (
                <div key={depth}>
                  <h3>Profundidade {depth}</h3>
                  <div className="chips">
                    {names.map((x) => (
                      <button key={x} type="button" className="chip"
                        onClick={() => select(x)}>{x}</button>
                    ))}
                  </div>
                </div>
              ))}
            </> : <p className="muted">Clique em um programa ou copybook para
              ver quem depende dele, por profundidade.</p>}

            {data.cycles.length > 0 && <>
              <h3>Ciclos detectados</h3>
              {data.cycles.map((c) => (
                <p className="cycle" key={c.join()}>{c.join(' → ')} → {c[0]}</p>
              ))}
            </>}
            {data.orphans.length > 0 && <>
              <h3>Órfãos (ninguém chama)</h3>
              <div className="chips">
                {data.orphans.map((x) => (
                  <button key={x} type="button" className="chip"
                    onClick={() => select(x)}>{x}</button>
                ))}
              </div>
            </>}
            {data.unresolved_dynamic_calls.length > 0 && <>
              <h3>Chamadas não resolvidas</h3>
              <ul className="unresolved">
                {data.unresolved_dynamic_calls.map((c, i) => (
                  <li key={i}>
                    {c.caller}:{c.line} → {c.target
                      ?? `CALL ${c.identifier ?? '?'} (valor desconhecido)`}
                  </li>
                ))}
              </ul>
            </>}
          </aside>
        </section>
      </> : (
        <section className="empty">
          <div className="orb" aria-hidden="true">⌘</div>
          <h2>Seu mapa começa aqui</h2>
          <p>Envie programas COBOL e copybooks para revelar chamadas
            (inclusive dinâmicas resolvidas por MOVE/VALUE), ciclos,
            órfãos, ausentes e impacto de alterações.</p>
        </section>
      )}
      <footer>CobDependency 0.3.0 · análise estática local, sem enviar
        seu código para terceiros.</footer>
    </main>
  );
}
