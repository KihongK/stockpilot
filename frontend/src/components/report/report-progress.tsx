'use client';

import { useReportProgress } from '@/hooks/use-report-progress';
import { useReport } from '@/hooks/use-reports';
import { Loader2, CheckCircle, XCircle } from 'lucide-react';

const AGENT_LABELS: Record<string, string> = {
  financial: '재무 데이터 분석',
  news: '뉴스 감성 분석',
  research: '증권사 리포트 조사',
  community: '커뮤니티 분석',
  analyst: 'AI 종합 분석',
  report: '리포트 생성',
};

interface ReportProgressViewProps {
  reportId: string;
}

export function ReportProgressView({ reportId }: ReportProgressViewProps) {
  const { data: report } = useReport(reportId);
  const progress = useReportProgress(
    report?.status === 'generating' || report?.status === 'pending' ? reportId : null,
  );

  if (!report) return null;
  if (report.status !== 'generating' && report.status !== 'pending' && !progress) return null;

  return (
    <div className="rounded-xl border bg-card p-6">
      <div className="flex items-center gap-3 mb-4">
        {report.status === 'failed' ? (
          <XCircle className="h-5 w-5 text-destructive" />
        ) : report.status === 'completed' ? (
          <CheckCircle className="h-5 w-5 text-green-500" />
        ) : (
          <Loader2 className="h-5 w-5 animate-spin text-primary" />
        )}
        <div>
          <h3 className="font-semibold">
            {report.status === 'failed'
              ? '리포트 생성 실패'
              : report.status === 'completed'
              ? '리포트 생성 완료'
              : 'AI 리포트 생성 중...'}
          </h3>
          {progress?.currentAgent && (
            <p className="text-sm text-muted-foreground">
              {AGENT_LABELS[progress.currentAgent] ?? progress.currentAgent} 진행 중
            </p>
          )}
        </div>
      </div>

      {progress && (
        <div className="space-y-3">
          <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
            <div
              className="h-full rounded-full bg-primary transition-all duration-500"
              style={{ width: `${Math.round(progress.progress * 100)}%` }}
            />
          </div>
          <p className="text-xs text-muted-foreground text-right">
            {Math.round(progress.progress * 100)}%
          </p>
        </div>
      )}

      {report.status === 'failed' && (
        <p className="mt-2 text-sm text-destructive">
          오류가 발생했습니다. 나중에 다시 시도해주세요.
        </p>
      )}
    </div>
  );
}
