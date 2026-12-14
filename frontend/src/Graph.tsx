import { useMemo } from 'react';
import {
  Background, Controls, MarkerType, MiniMap, ReactFlow,
  type Edge, type Node,
} from '@xyflow/react';
import dagre from '@dagrejs/dagre';
import type { Analysis } from './api';

type Props = {
  analysis: Analysis;
  selected: string;
  affected: Set<string>;
  filter: string;
  onSelect: (program: string) => void;
};

export default function Graph({ analysis, selected, affected, filter, onSelect }: Props) {
  const { nodes, edges } = useMemo(() => {
    const g = new dagre.graphlib.Graph().setDefaultEdgeLabel(() => ({}));
    g.setGraph({ rankdir: 'LR', nodesep: 56, ranksep: 130 });
    analysis.nodes.forEach((n) => g.setNode(n.id, { width: 180, height: 52 }));
    analysis.edges.forEach((e) => g.setEdge(e.source, e.target));
    dagre.layout(g);
    const term = filter.trim().toUpperCase();
    const ns: Node[] = analysis.nodes.map((n) => {
      const p = g.node(n.id);
      const isSelected = n.id === selected;
      const isAffected = affected.has(n.label);
      const dimmed = term !== '' && !n.label.includes(term);
      const background = n.type === 'copybook' ? '#7c4a03'
        : n.in_cycle ? '#7f1d2d' : n.orphan ? '#334155' : '#0b3d66';
      return {
        id: n.id,
        data: { label: n.missing ? `${n.label} (ausente)` : n.label },
        position: { x: p.x - 90, y: p.y - 26 },
        style: {
          background, color: '#fff', width: 180,
          border: `${isSelected ? 3 : 1}px ${n.missing ? 'dashed' : 'solid'} ${
            isSelected ? '#fbbf24' : isAffected ? '#e879f9' : '#7dd3fc'}`,
          borderRadius: n.type === 'copybook' ? 2 : 10,
          padding: 12, fontFamily: 'ui-monospace, monospace', fontSize: 12,
          opacity: dimmed ? 0.25 : 1,
        },
      };
    });
    const es: Edge[] = analysis.edges.map((e) => ({
      id: e.id, source: e.source, target: e.target,
      animated: e.dynamic,
      label: e.type === 'copy' ? 'COPY' : e.dynamic ? 'dinâmica' : undefined,
      markerEnd: { type: MarkerType.ArrowClosed },
      style: {
        stroke: e.type === 'copy' ? '#f59e0b' : e.dynamic ? '#e879f9' : '#38bdf8',
        strokeDasharray: e.type === 'copy' || e.dynamic ? '5 5' : undefined,
      },
      labelStyle: { fill: '#bae6fd', fontSize: 10, fontFamily: 'ui-monospace, monospace' },
      labelBgStyle: { fill: '#06263f' },
    }));
    return { nodes: ns, edges: es };
  }, [analysis, selected, affected, filter]);

  return (
    <div className="graph" role="img"
      aria-label={`Grafo com ${analysis.nodes.length} nós e ${analysis.edges.length} arestas`}>
      <ReactFlow
        nodes={nodes} edges={edges} fitView
        onNodeClick={(_, n) => onSelect(n.id.replace(/^copy:/, ''))}
        proOptions={{ hideAttribution: true }}>
        <Background color="#155e86" gap={24} />
        <Controls />
        <MiniMap pannable zoomable
          nodeColor={(n) => (n.style?.background as string) || '#0b3d66'} />
      </ReactFlow>
    </div>
  );
}
