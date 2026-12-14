import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';

vi.mock('./Graph', () => ({
  default: ({ onSelect }: { onSelect: (p: string) => void }) => (
    <button type="button" onClick={() => onSelect('BETA')}>grafo-fake</button>
  ),
}));

const analysis = {
  programs: ['ALPHA', 'BETA'], copybooks: [], calls: [],
  copybook_references: [], nodes: [], edges: [],
  cycles: [['ALPHA', 'BETA']], orphans: ['ALPHA'],
  unresolved_dynamic_calls: [{
    caller: 'ALPHA', target: null, line: 9, kind: 'dynamic',
    resolved: false, raw: 'CALL WS-X', identifier: 'WS-X', via: null,
  }],
  metrics: { programs: 2, calls: 3, dynamic_resolved: 1, cycles: 1, orphans: 1,
             missing_programs: 1, missing_copybooks: 0 },
  missing_programs: ['PAYMENT-SVC'], missing_copybooks: [],
  duplicate_programs: [], warnings: ['Programas chamados mas não enviados: PAYMENT-SVC'],
};

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('App', () => {
  it('renders the upload action and empty state', () => {
    render(<App />);
    expect(screen.getByText('Adicionar fontes')).toBeInTheDocument();
    expect(screen.getByText('Seu mapa começa aqui')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Analisar projeto' })).toBeDisabled();
  });

  it('analyzes selected files and shows metrics, warnings and unresolved calls', async () => {
    const fetchMock = vi.fn(async (url: string) => {
      if (String(url).includes('/api/analyze')) {
        return { ok: true, json: async () => ({ analysis, analysis_id: 'abc123' }) };
      }
      return { ok: true, json: async () => ({ target: 'BETA', affected: ['ALPHA'], total: 1, by_depth: { 1: ['ALPHA'] } }) };
    });
    vi.stubGlobal('fetch', fetchMock);
    const user = userEvent.setup();
    const { container } = render(<App />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(input, new File(['PROGRAM-ID. ALPHA.'], 'ALPHA.cob'));
    expect(screen.getByText('ALPHA.cob')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Analisar projeto' }));
    await waitFor(() => expect(screen.getByText('Dinâmicas resolvidas')).toBeInTheDocument());
    expect(screen.getByText(/PAYMENT-SVC/)).toBeInTheDocument();
    expect(screen.getByText(/CALL WS-X/)).toBeInTheDocument();
    await user.click(screen.getByText('grafo-fake'));
    await waitFor(() => expect(screen.getByText(/Impacto transitivo/)).toBeInTheDocument());
    expect(fetchMock.mock.calls.some(([u]) =>
      String(u).includes('/api/impact/BETA?analysis_id=abc123'))).toBe(true);
  });

  it('shows the API error detail in Portuguese', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({
      ok: false, status: 400,
      json: async () => ({ detail: 'Arquivo duplicado no envio: A.cob' }),
    })));
    const user = userEvent.setup();
    const { container } = render(<App />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(input, new File(['x'], 'A.cob'));
    await user.click(screen.getByRole('button', { name: 'Analisar projeto' }));
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Arquivo duplicado'));
  });

  it('removes a selected file', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(input, new File(['x'], 'A.cob'));
    await user.click(screen.getByRole('button', { name: 'Remover A.cob' }));
    expect(screen.queryByText('A.cob')).not.toBeInTheDocument();
  });
});
