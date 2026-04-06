'use client';

import Link from 'next/link';
import { useWatchlists } from '@/hooks/use-watchlist';
import { formatKRW, formatPercent, getChangeColor } from '@/lib/utils';
import { Star } from 'lucide-react';

export function WatchlistWidget() {
  const { data, isLoading } = useWatchlists();
  const watchlist = data?.[0];

  return (
    <div className="rounded-xl border bg-card">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <div className="flex items-center gap-2">
          <Star className="h-4 w-4 text-yellow-500" />
          <span className="text-sm font-semibold">{watchlist?.name ?? '관심종목'}</span>
        </div>
        <Link href="/watchlist" className="text-xs text-primary hover:underline">
          전체보기
        </Link>
      </div>

      <div className="divide-y">
        {isLoading
          ? Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center justify-between px-4 py-3">
                <div className="h-4 w-24 animate-pulse rounded bg-muted" />
                <div className="h-4 w-16 animate-pulse rounded bg-muted" />
              </div>
            ))
          : watchlist?.stocks.slice(0, 8).map((stock) => (
              <Link
                key={stock.id}
                href={`/stocks/${stock.symbol}`}
                className="flex items-center justify-between px-4 py-2.5 hover:bg-muted/50 transition-colors"
              >
                <div>
                  <p className="text-sm font-medium">{stock.nameKo}</p>
                  <p className="text-xs text-muted-foreground">{stock.symbol}</p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium">
                    {stock.currentPrice ? formatKRW(stock.currentPrice) : '-'}
                  </p>
                  <p className={`text-xs font-medium ${getChangeColor(stock.changeRate ?? 0)}`}>
                    {stock.changeRate != null ? formatPercent(stock.changeRate) : '-'}
                  </p>
                </div>
              </Link>
            ))}
        {!isLoading && !watchlist?.stocks.length && (
          <div className="px-4 py-6 text-center text-sm text-muted-foreground">
            <p>관심종목이 없습니다</p>
            <Link href="/watchlist" className="mt-1 text-primary hover:underline text-xs">
              종목 추가하기
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
