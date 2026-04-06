'use client';

import Link from 'next/link';
import { useWatchlists, useRemoveFromWatchlist } from '@/hooks/use-watchlist';
import { useRealtimePrices } from '@/hooks/use-realtime-prices';
import { useUIStore } from '@/stores/ui-store';
import { formatKRW, formatPercent, formatNumber, getChangeColor } from '@/lib/utils';
import { Trash2 } from 'lucide-react';
import type { Stock } from '@/types/api';

export function WatchlistTable() {
  const { data: watchlists, isLoading } = useWatchlists();
  const { activeWatchlistId, setActiveWatchlist } = useUIStore();
  const removeStock = useRemoveFromWatchlist();

  const activeList =
    watchlists?.find((w) => w.id === activeWatchlistId) ?? watchlists?.[0];

  const symbols = activeList?.stocks.map((s) => s.symbol) ?? [];
  useRealtimePrices(symbols);

  if (isLoading) {
    return (
      <div className="rounded-xl border bg-card">
        <div className="p-4 space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-10 animate-pulse rounded bg-muted" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border bg-card">
      {/* Watchlist tabs */}
      {watchlists && watchlists.length > 1 && (
        <div className="flex gap-1 border-b px-4 pt-3">
          {watchlists.map((wl) => (
            <button
              key={wl.id}
              onClick={() => setActiveWatchlist(wl.id)}
              className={`rounded-t-lg px-4 py-2 text-sm font-medium transition-colors ${
                activeList?.id === wl.id
                  ? 'border-b-2 border-primary text-primary'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {wl.name}
            </button>
          ))}
        </div>
      )}

      {activeList?.stocks.length === 0 ? (
        <div className="py-12 text-center text-sm text-muted-foreground">
          종목을 추가해주세요
        </div>
      ) : (
        <table className="w-full">
          <thead>
            <tr className="border-b">
              {['종목', '현재가', '등락률', '거래량', ''].map((col) => (
                <th key={col} className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y">
            {activeList?.stocks.map((stock: Stock) => (
              <tr key={stock.id} className="hover:bg-muted/50 transition-colors group">
                <td className="px-4 py-3">
                  <Link href={`/stocks/${stock.symbol}`} className="hover:text-primary">
                    <p className="text-sm font-medium">{stock.nameKo}</p>
                    <p className="text-xs text-muted-foreground">{stock.symbol}</p>
                  </Link>
                </td>
                <td className="px-4 py-3 text-sm font-medium">
                  {stock.currentPrice ? formatKRW(stock.currentPrice) : '-'}
                </td>
                <td className={`px-4 py-3 text-sm font-semibold ${getChangeColor(stock.changeRate ?? 0)}`}>
                  {stock.changeRate != null ? formatPercent(stock.changeRate) : '-'}
                </td>
                <td className="px-4 py-3 text-sm text-muted-foreground">
                  {stock.volume != null ? formatNumber(stock.volume) : '-'}
                </td>
                <td className="px-4 py-3">
                  <button
                    onClick={() =>
                      activeList &&
                      removeStock.mutate({
                        watchlistId: activeList.id,
                        stockId: stock.id,
                      })
                    }
                    className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
