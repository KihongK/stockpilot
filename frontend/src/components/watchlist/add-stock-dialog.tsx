'use client';

import { useState } from 'react';
import { useWatchlists, useAddToWatchlist } from '@/hooks/use-watchlist';
import { useStocks } from '@/hooks/use-stocks';
import { useUIStore } from '@/stores/ui-store';
import { Plus, Search, X } from 'lucide-react';

export function AddStockDialog() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const { data: watchlists } = useWatchlists();
  const { activeWatchlistId } = useUIStore();
  const addStock = useAddToWatchlist();
  const { data: results } = useStocks({ q: query, size: 10 });

  const watchlistId =
    activeWatchlistId ?? watchlists?.[0]?.id;

  const handleAdd = (stockId: string) => {
    if (!watchlistId) return;
    addStock.mutate({ watchlistId, stockId });
    setOpen(false);
    setQuery('');
  };

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
      >
        <Plus className="h-4 w-4" />
        종목 추가
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-xl bg-card shadow-2xl">
            <div className="flex items-center justify-between border-b px-4 py-3">
              <h3 className="font-semibold">종목 추가</h3>
              <button
                onClick={() => { setOpen(false); setQuery(''); }}
                className="text-muted-foreground hover:text-foreground"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="p-4">
              <div className="flex items-center gap-2 rounded-lg border bg-background px-3 py-2">
                <Search className="h-4 w-4 text-muted-foreground" />
                <input
                  autoFocus
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="종목명 또는 코드로 검색"
                  className="flex-1 bg-transparent text-sm outline-none"
                />
              </div>
            </div>

            <ul className="max-h-64 overflow-y-auto border-t divide-y">
              {results?.items.map((stock) => (
                <li key={stock.id}>
                  <button
                    onClick={() => handleAdd(stock.id)}
                    className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-muted transition-colors"
                  >
                    <div>
                      <p className="text-sm font-medium">{stock.nameKo}</p>
                      <p className="text-xs text-muted-foreground">
                        {stock.symbol} · {stock.market}
                        {stock.sector ? ` · ${stock.sector}` : ''}
                      </p>
                    </div>
                    <Plus className="h-4 w-4 text-primary" />
                  </button>
                </li>
              ))}
              {query && !results?.items.length && (
                <li className="py-6 text-center text-sm text-muted-foreground">
                  검색 결과가 없습니다
                </li>
              )}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
