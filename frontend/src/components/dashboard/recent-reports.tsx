'use client';

import Link from 'next/link';
import { useReports } from '@/hooks/use-reports';
import { formatDate } from '@/lib/utils';
import { REPORT_STATUS_LABELS } from '@/lib/constants';
import { FileText } from 'lucide-react';

const STATUS_BADGE: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-800',
  generating: 'bg-blue-100 text-blue-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
};

export function RecentReports() {
  const { data, isLoading } = useReports({ size: 5 });

  return (
    <div className="rounded-xl border bg-card">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold">최근 리포트</span>
        </div>
        <Link href="/reports" className="text-xs text-primary hover:underline">
          전체보기
        </Link>
      </div>

      <div className="divide-y">
        {isLoading
          ? Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="px-4 py-3 space-y-1">
                <div className="h-4 w-3/4 animate-pulse rounded bg-muted" />
                <div className="h-3 w-1/2 animate-pulse rounded bg-muted" />
              </div>
            ))
          : data?.items.map((report) => (
              <Link
                key={report.id}
                href={`/reports/${report.id}`}
                className="flex items-start justify-between px-4 py-3 hover:bg-muted/50 transition-colors"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{report.title}</p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {report.stocks.map((s) => s.nameKo).join(', ')} ·{' '}
                    {formatDate(report.createdAt)}
                  </p>
                </div>
                <span
                  className={`ml-2 shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[report.status] ?? ''}`}
                >
                  {REPORT_STATUS_LABELS[report.status] ?? report.status}
                </span>
              </Link>
            ))}
        {!isLoading && !data?.items.length && (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            <p>아직 생성된 리포트가 없습니다</p>
            <Link href="/reports/new" className="mt-1 text-primary hover:underline text-xs">
              첫 리포트 생성하기
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
