'use client';

import { useStock } from '@/hooks/use-stocks';
import { useRealtimePrices } from '@/hooks/use-realtime-prices';
import { formatKRW, formatPercent, getChangeColor } from '@/lib/utils';
import { TrendingUp, TrendingDown, Star, FileText, MessageSquare } from 'lucide-react';
import Link from 'next/link';

interface StockHeaderProps {
  symbol: string;
}

export function StockHeader({ symbol }: StockHeaderProps) {
  const { data: stock, isLoading } = useStock(symbol);
  useRealtimePrices([symbol]);

  if (isLoading) {
    return (
      <div className="rounded-xl border bg-card p-6">
        <div className="space-y-2">
          <div className="h-7 w-48 animate-pulse rounded bg-muted" />
          <div className="h-9 w-36 animate-pulse rounded bg-muted" />
        </div>
      </div>
    );
  }

  if (!stock) return null;

  const changeColor = getChangeColor(stock.changeRate ?? 0);
  const isPositive = (stock.changeRate ?? 0) >= 0;

  return (
    <div className="rounded-xl border bg-card p-6">
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold">{stock.nameKo}</h1>
            <span className="rounded-full bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground">
              {stock.symbol}
            </span>
            <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
              {stock.market}
            </span>
          </div>
          {stock.sector && (
            <p className="mt-1 text-sm text-muted-foreground">{stock.sector}</p>
          )}

          <div className="mt-3 flex items-end gap-3">
            <span className="text-4xl font-bold">
              {stock.currentPrice ? formatKRW(stock.currentPrice) : '-'}
            </span>
            <div className={`flex items-center gap-1 pb-1 ${changeColor}`}>
              {isPositive ? (
                <TrendingUp className="h-4 w-4" />
              ) : (
                <TrendingDown className="h-4 w-4" />
              )}
              <span className="text-sm font-semibold">
                {stock.changeRate != null ? formatPercent(stock.changeRate) : '-'}
              </span>
            </div>
          </div>
        </div>

        <div className="flex gap-2">
          <button className="flex items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-medium hover:bg-muted transition-colors">
            <Star className="h-4 w-4" />
            <span className="hidden sm:inline">관심종목 추가</span>
          </button>
          <Link
            href={`/reports/new?symbol=${symbol}`}
            className="flex items-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-medium hover:bg-muted transition-colors"
          >
            <FileText className="h-4 w-4" />
            <span className="hidden sm:inline">리포트 생성</span>
          </Link>
          <Link
            href={`/chat?stock=${symbol}`}
            className="flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            <MessageSquare className="h-4 w-4" />
            <span className="hidden sm:inline">AI에게 질문</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
