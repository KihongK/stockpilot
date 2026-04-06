'use client';

import Link from 'next/link';
import { useReports } from '@/hooks/use-reports';
import { formatDate } from '@/lib/utils';
import { REPORT_STATUS_LABELS, REPORT_TYPES } from '@/lib/constants';
import type { Report } from '@/types/api';
import { FileText, Clock } from 'lucide-react';

const STATUS_BADGE: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-800',
  generating: 'bg-blue-100 text-blue-800 animate-pulse',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
};

interface ReportCardProps {
  report: Report;
}

export function ReportCard({ report }: ReportCardProps) {
  const typeLabel = REPORT_TYPES.find((t) => t.value === report.reportType)?.label ?? report.reportType;

  return (
    <Link
      href={`/reports/${report.id}`}
      className="block rounded-xl border bg-card p-5 hover:shadow-md transition-shadow"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <FileText className="h-5 w-5 shrink-0 text-primary mt-0.5" />
          <div className="min-w-0">
            <p className="font-semibold truncate">{report.title}</p>
            <p className="mt-1 text-sm text-muted-foreground">
              {report.stocks.map((s) => s.nameKo).join(', ')}
            </p>
          </div>
        </div>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${STATUS_BADGE[report.status] ?? ''}`}
        >
          {REPORT_STATUS_LABELS[report.status] ?? report.status}
        </span>
      </div>

      <div className="mt-3 flex items-center gap-3 text-xs text-muted-foreground">
        <span className="rounded-full bg-muted px-2 py-0.5">{typeLabel}</span>
        {report.tags.map((tag) => (
          <span key={tag} className="rounded-full bg-muted px-2 py-0.5">
            #{tag}
          </span>
        ))}
        <span className="ml-auto flex items-center gap-1">
          <Clock className="h-3 w-3" />
          {formatDate(report.createdAt)}
        </span>
      </div>
    </Link>
  );
}

export function ReportList() {
  const { data, isLoading } = useReports();

  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="rounded-xl border bg-card p-5">
            <div className="h-5 w-3/4 animate-pulse rounded bg-muted" />
            <div className="mt-2 h-4 w-1/2 animate-pulse rounded bg-muted" />
          </div>
        ))}
      </div>
    );
  }

  if (!data?.items.length) {
    return (
      <div className="rounded-xl border bg-card p-12 text-center">
        <FileText className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium">아직 생성된 리포트가 없습니다</p>
        <p className="mt-1 text-sm text-muted-foreground">
          AI 리포트를 생성해 주식을 분석해보세요
        </p>
        <Link
          href="/reports/new"
          className="mt-4 inline-block rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          첫 리포트 생성하기
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {data.items.map((report) => (
        <ReportCard key={report.id} report={report} />
      ))}
    </div>
  );
}
