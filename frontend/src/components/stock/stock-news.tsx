'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { formatDate } from '@/lib/utils';
import { ExternalLink } from 'lucide-react';

interface NewsItem {
  id: string;
  title: string;
  source: string;
  publishedAt: string;
  sourceUrl: string;
  sentimentLabel?: string;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

interface StockNewsProps {
  symbol: string;
}

const SENTIMENT_COLORS: Record<string, string> = {
  positive: 'text-red-500',
  negative: 'text-blue-500',
  neutral: 'text-muted-foreground',
};

export function StockNews({ symbol }: StockNewsProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['stockNews', symbol],
    queryFn: () => apiClient.get<PaginatedResponse<NewsItem>>(`/stocks/${symbol}/news?size=10`),
    enabled: !!symbol,
  });

  return (
    <div className="rounded-xl border bg-card">
      <div className="border-b px-4 py-3">
        <h3 className="text-sm font-semibold">관련 뉴스</h3>
      </div>
      <div className="divide-y max-h-80 overflow-y-auto">
        {isLoading
          ? Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="px-4 py-3 space-y-1">
                <div className="h-4 w-full animate-pulse rounded bg-muted" />
                <div className="h-3 w-32 animate-pulse rounded bg-muted" />
              </div>
            ))
          : (data?.items ?? []).map((news) => (
              <a
                key={news.id}
                href={news.sourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-start gap-2 px-4 py-3 hover:bg-muted/50 transition-colors group"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium line-clamp-2 group-hover:text-primary transition-colors">
                    {news.title}
                  </p>
                  <p className="text-xs text-muted-foreground mt-0.5 flex items-center gap-2">
                    <span>{news.source}</span>
                    <span>·</span>
                    <span>{formatDate(news.publishedAt)}</span>
                    {news.sentimentLabel && (
                      <span className={`font-medium ${SENTIMENT_COLORS[news.sentimentLabel] ?? ''}`}>
                        {news.sentimentLabel === 'positive' ? '긍정' : news.sentimentLabel === 'negative' ? '부정' : '중립'}
                      </span>
                    )}
                  </p>
                </div>
                <ExternalLink className="h-3 w-3 shrink-0 text-muted-foreground mt-0.5 opacity-0 group-hover:opacity-100 transition-opacity" />
              </a>
            ))}
        {!isLoading && !data?.items?.length && (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            관련 뉴스가 없습니다
          </div>
        )}
      </div>
    </div>
  );
}
