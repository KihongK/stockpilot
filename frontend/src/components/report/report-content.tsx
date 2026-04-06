'use client';

import { useReport } from '@/hooks/use-reports';
import ReactMarkdown from 'react-markdown';
import { Loader2 } from 'lucide-react';

interface ReportContentProps {
  reportId: string;
}

export function ReportContent({ reportId }: ReportContentProps) {
  const { data: report, isLoading } = useReport(reportId);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!report || report.status !== 'completed') return null;

  const sections = report.contentMarkdown
    ? [{ title: '', content: report.contentMarkdown }]
    : report.content
    ? [
        { title: '핵심 요약', content: report.content.executiveSummary },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="rounded-xl border bg-card p-6">
        <h2 className="text-xl font-bold mb-1">{report.title}</h2>
        <p className="text-sm text-muted-foreground">
          {report.stocks.map((s) => s.nameKo).join(', ')}
        </p>

        {report.content?.metadata && (
          <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted-foreground">
            <span>사용된 AI: {report.content.metadata.agentsUsed.join(', ')}</span>
            <span>·</span>
            <span>생성 시간: {report.content.metadata.generationTimeSec}초</span>
            <span>·</span>
            <span>토큰 사용: {report.content.metadata.totalTokens.toLocaleString()}</span>
          </div>
        )}
      </div>

      <div className="rounded-xl border bg-card p-6">
        <article className="prose prose-sm max-w-none dark:prose-invert">
          {report.contentMarkdown ? (
            <ReactMarkdown>{report.contentMarkdown}</ReactMarkdown>
          ) : report.content ? (
            <div className="space-y-6">
              {report.content.executiveSummary && (
                <section>
                  <h3 className="text-base font-semibold mb-2">핵심 요약</h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    {report.content.executiveSummary}
                  </p>
                </section>
              )}
              {Object.entries(report.content).map(([key, value]) => {
                if (['executiveSummary', 'metadata'].includes(key)) return null;
                const titles: Record<string, string> = {
                  financialAnalysis: '재무 분석',
                  newsSentiment: '뉴스 감성 분석',
                  brokerageConsensus: '증권사 컨센서스',
                  communitySentiment: '커뮤니티 반응',
                  riskAssessment: '리스크 평가',
                  recommendation: '투자 의견',
                };
                return (
                  <section key={key}>
                    <h3 className="text-base font-semibold mb-2">{titles[key] ?? key}</h3>
                    <pre className="text-xs text-muted-foreground whitespace-pre-wrap">
                      {JSON.stringify(value, null, 2)}
                    </pre>
                  </section>
                );
              })}
            </div>
          ) : null}
        </article>
      </div>
    </div>
  );
}
