import { Suspense } from 'react';
import { ReportFilters } from '@/components/report/report-filters';
import { ReportList } from '@/components/report/report-card';
import Link from 'next/link';

export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight">AI 분석 리포트</h1>
        <Link
          href="/reports/new"
          className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          새 리포트 생성
        </Link>
      </div>
      <Suspense fallback={<div className="h-10 animate-pulse rounded-lg bg-muted" />}>
        <ReportFilters />
      </Suspense>
      <ReportList />
    </div>
  );
}
