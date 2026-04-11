'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { formatKRW, formatDate } from '@/lib/utils';
import { ExternalLink } from 'lucide-react';

interface BrokerageReport {
  id: string;
  title: string;
  brokerageFirm: string;
  analystName?: string;
  targetPrice?: number;
  opinion?: string;
  publishedAt: string;
  sourceUrl: string;
  summary?: string;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

interface BrokerageReportsProps {
  symbol: string;
}

const OPINION_COLORS: Record<string, string> = {
  '매수': 'bg-red-100 text-red-700',
  '중립': 'bg-gray-100 text-gray-700',
  '매도': 'bg-blue-100 text-blue-700',
};

export function BrokerageReports({ symbol }: BrokerageReportsProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['brokerageReports', symbol],
    queryFn: () => apiClient.get<PaginatedResponse<BrokerageReport>>(`/stocks/${symbol}/reports?size=10`),
    enabled: !!symbol,
  });

  return (
    <div className="rounded-xl border bg-card">
      <div className="border-b px-4 py-3">
        <h3 className="text-sm font-semibold">증권사 리포트</h3>
      </div>
      <div className="divide-y max-h-80 overflow-y-auto">
        {isLoading
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="px-4 py-3 space-y-1">
                <div className="h-4 w-full animate-pulse rounded bg-muted" />
                <div className="h-3 w-40 animate-pulse rounded bg-muted" />
              </div>
            ))
          : (data?.items ?? []).map((report) => (
              <a
                key={report.id}
                href={report.sourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="block px-4 py-3 hover:bg-muted/50 transition-colors group"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-medium line-clamp-2 flex-1 group-hover:text-primary transition-colors">
                    {report.title}
                  </p>
                  <ExternalLink className="h-3 w-3 shrink-0 text-muted-foreground mt-0.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
                <div className="mt-1 flex items-center gap-2 flex-wrap">
                  <span className="text-xs text-muted-foreground">{report.brokerageFirm}</span>
                  {report.opinion && (
                    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${OPINION_COLORS[report.opinion] ?? 'bg-gray-100 text-gray-700'}`}>
                      {report.opinion}
                    </span>
                  )}
                  {report.targetPrice && (
                    <span className="text-xs font-medium">
                      목표가 {formatKRW(report.targetPrice)}
                    </span>
                  )}
                  <span className="text-xs text-muted-foreground ml-auto">
                    {formatDate(report.publishedAt)}
                  </span>
                </div>
              </a>
            ))}
        {!isLoading && !data?.items?.length && (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            증권사 리포트가 없습니다
          </div>
        )}
      </div>
    </div>
  );
}
