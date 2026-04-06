'use client';

import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { wsManager } from '@/lib/websocket';
import type { RealtimePriceUpdate } from '@/types/api';

export function useRealtimePrices(symbols: string[]) {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (symbols.length === 0) return;

    wsManager.subscribe(symbols);

    const unsubscribe = wsManager.onMessage((update: RealtimePriceUpdate) => {
      // Merge realtime price into cached stock data
      queryClient.setQueryData(['stock', update.symbol], (old: Record<string, unknown> | undefined) => {
        if (!old) return old;
        return {
          ...old,
          currentPrice: update.currentPrice,
          changeRate: update.changeRate,
          volume: update.volume,
        };
      });

      // Also update in watchlist cache
      queryClient.invalidateQueries({ queryKey: ['watchlists'], exact: false });
    });

    return () => {
      unsubscribe();
      wsManager.unsubscribe(symbols);
    };
  }, [symbols.join(','), queryClient]); // eslint-disable-line react-hooks/exhaustive-deps
}
