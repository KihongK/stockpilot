'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { formatNumber, formatPercent, getChangeColor } from '@/lib/utils';
import { TrendingUp, TrendingDown } from 'lucide-react';

interface MarketIndex {
  name: string;
  value: number;
  changeRate: number;
}

export function MarketSummary() {
  const { data } = useQuery({
    queryKey: ['marketSummary'],
    queryFn: () => apiClient.get<MarketIndex[]>('/stocks/market/summary'),
    refetchInterval: 60_000,
  });

  const indices = data ?? [
    { name: 'KOSPI', value: 2680.32, changeRate: 0.45 },
    { name: 'KOSDAQ', value: 892.14, changeRate: -0.23 },
  ];

  return (
    <div className="flex items-center gap-6">
      {indices.map((idx) => (
        <div key={idx.name} className="flex items-center gap-2">
          <span className="text-xs font-semibold text-muted-foreground">{idx.name}</span>
          <span className="text-sm font-semibold">{formatNumber(idx.value)}</span>
          <span className={`flex items-center gap-0.5 text-xs font-medium ${getChangeColor(idx.changeRate)}`}>
            {idx.changeRate >= 0 ? (
              <TrendingUp className="h-3 w-3" />
            ) : (
              <TrendingDown className="h-3 w-3" />
            )}
            {formatPercent(idx.changeRate)}
          </span>
        </div>
      ))}
    </div>
  );
}
