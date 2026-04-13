import { useQuery } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type { Stock, StockDetail, PricePoint, PaginatedResponse } from '@/types/api';

interface StockListParams {
  q?: string;
  market?: 'KOSPI' | 'KOSDAQ';
  sector?: string;
  page?: number;
  size?: number;
}

interface PriceHistoryParams {
  startDate?: string;
  endDate?: string;
  interval?: 'day' | 'week' | 'month';
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const qs = Object.entries(params)
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`)
    .join('&');
  return qs ? `?${qs}` : '';
}

export function useStocks(params: StockListParams = {}) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  const query = buildQuery({
    q: params.q,
    market: params.market,
    sector: params.sector,
    page: params.page ?? 1,
    size: params.size ?? 20,
  });

  return useQuery({
    queryKey: ['stocks', params],
    queryFn: () => apiClient.get<PaginatedResponse<Stock>>(`/stocks${query}`),
    enabled: !!accessToken,
  });
}

export function useStock(symbol: string) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['stock', symbol],
    queryFn: () => apiClient.get<StockDetail>(`/stocks/${symbol}`),
    enabled: !!accessToken && !!symbol,
  });
}

export function usePriceHistory(symbol: string, params: PriceHistoryParams = {}) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  const query = buildQuery({
    start_date: params.startDate,
    end_date: params.endDate,
    interval: params.interval ?? 'day',
  });

  return useQuery({
    queryKey: ['priceHistory', symbol, params],
    queryFn: () => apiClient.get<PricePoint[]>(`/stocks/${symbol}/prices${query}`),
    enabled: !!accessToken && !!symbol,
  });
}
