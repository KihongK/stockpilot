'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { formatDate } from '@/lib/utils';
import { Newspaper, ExternalLink } from 'lucide-react';

interface NewsItem {
  id: string;
  title: string;
  source: string;
  publishedAt: string;
  sourceUrl: string;
}

export function MarketNews() {
  const { data, isLoading } = useQuery({
    queryKey: ['marketNews'],
    queryFn: () => apiClient.get<NewsItem[]>('/stocks/market/news?size=8'),
    refetchInterval: 300_000,
  });

  return (
    <div className="rounded-xl border bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-3">
        <Newspaper className="h-4 w-4 text-primary" />
        <span className="text-sm font-semibold">시장 뉴스</span>
      </div>

      <div className="divide-y">
        {isLoading
          ? Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="px-4 py-3 space-y-1">
                <div className="h-4 w-full animate-pulse rounded bg-muted" />
                <div className="h-3 w-24 animate-pulse rounded bg-muted" />
              </div>
            ))
          : (Array.isArray(data) ? data : []).map((news) => (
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
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {news.source} · {formatDate(news.publishedAt)}
                  </p>
                </div>
                <ExternalLink className="h-3 w-3 shrink-0 text-muted-foreground mt-0.5 opacity-0 group-hover:opacity-100 transition-opacity" />
              </a>
            ))}
        {!isLoading && !(Array.isArray(data) && data.length) && (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            뉴스 데이터를 불러올 수 없습니다
          </div>
        )}
      </div>
    </div>
  );
}
