interface SourceCitationsProps {
  sources: string[];
  agents: string[];
  confidence?: number;
}

const AGENT_LABELS: Record<string, string> = {
  financial: '재무',
  news: '뉴스',
  research: '리서치',
  community: '커뮤니티',
  analyst: '분석',
  report: '리포트',
};

export function SourceCitations({ sources, agents, confidence }: SourceCitationsProps) {
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {agents.map((agent) => (
        <span
          key={agent}
          className="inline-flex items-center rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary"
        >
          {AGENT_LABELS[agent] ?? agent}
        </span>
      ))}
      {sources.map((source, i) => (
        <span
          key={i}
          className="inline-flex items-center rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground"
        >
          {source}
        </span>
      ))}
      {confidence !== undefined && (
        <span className="text-xs text-muted-foreground">
          신뢰도 {Math.round(confidence * 100)}%
        </span>
      )}
    </div>
  );
}
