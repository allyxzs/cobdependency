export type GraphNodeData = {
  id: string; label: string; type: 'program' | 'copybook'; orphan: boolean;
  missing: boolean; in_cycle: boolean; fan_in: number; fan_out: number;
};
export type GraphEdgeData = {
  id: string; source: string; target: string; type: 'call' | 'copy';
  dynamic: boolean; count: number;
};
export type CallReference = {
  caller: string; target: string | null; line: number;
  kind: 'static' | 'dynamic'; resolved: boolean; raw: string;
  identifier: string | null; via: 'move' | 'value' | null;
};
export type Analysis = {
  programs: string[]; copybooks: string[]; calls: CallReference[];
  copybook_references: { program: string; copybook: string; line: number; resolved: boolean; library: string | null }[];
  nodes: GraphNodeData[]; edges: GraphEdgeData[]; cycles: string[][];
  orphans: string[]; unresolved_dynamic_calls: CallReference[];
  metrics: Record<string, number>; missing_programs: string[];
  missing_copybooks: string[]; duplicate_programs: string[]; warnings: string[];
};
export type Impact = {
  target: string; affected: string[]; total: number;
  by_depth: Record<string, string[]>;
};

// Mesma origem por padrão (Docker serve o frontend; no dev o Vite faz
// proxy de /api). VITE_API_URL permite apontar para outra API.
const base = (import.meta.env.VITE_API_URL as string | undefined) ?? '';

async function fail(response: Response): Promise<never> {
  let detail = '';
  try {
    const body = await response.json();
    detail = typeof body?.detail === 'string' ? body.detail : '';
  } catch { /* corpo não-JSON */ }
  throw new Error(detail || `A API respondeu ${response.status}.`);
}

export async function analyze(files: File[]): Promise<{ analysis: Analysis; analysisId: string }> {
  const body = new FormData();
  files.forEach((f) => body.append('files', f));
  const r = await fetch(`${base}/api/analyze`, { method: 'POST', body });
  if (!r.ok) return fail(r);
  const data = await r.json();
  return { analysis: data.analysis as Analysis, analysisId: data.analysis_id as string };
}

export async function impact(program: string, analysisId: string): Promise<Impact> {
  const r = await fetch(
    `${base}/api/impact/${encodeURIComponent(program)}?analysis_id=${encodeURIComponent(analysisId)}`,
    { method: 'POST' });
  if (!r.ok) return fail(r);
  return r.json() as Promise<Impact>;
}

export async function download(format: string, analysisId: string): Promise<void> {
  const r = await fetch(
    `${base}/api/export/${format}?analysis_id=${encodeURIComponent(analysisId)}`,
    { method: 'POST' });
  if (!r.ok) return fail(r);
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `cobdependency.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
