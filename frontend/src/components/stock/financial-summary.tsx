'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { formatKRW, formatNumber } from '@/lib/utils';
import type { FinancialSummary as FinancialSummaryType } from '@/types/api';

interface FinancialSummaryProps {
  symbol: string;
}

export function FinancialSummary({ symbol }: FinancialSummaryProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['financials', symbol],
    queryFn: () => apiClient.get<FinancialSummaryType[]>(`/stocks/${symbol}/financials`),
    enabled: !!symbol,
  });

  const latest = data?.[0];

  const rows = latest
    ? [
        { label: '매출액', value: latest.revenue ? formatKRW(latest.revenue) : '-' },
        { label: '영업이익', value: latest.operatingProfit ? formatKRW(latest.operatingProfit) : '-' },
        { label: '당기순이익', value: latest.netIncome ? formatKRW(latest.netIncome) : '-' },
        { label: 'PER', value: latest.per ? `${latest.per.toFixed(2)}배` : '-' },
        { label: 'PBR', value: latest.pbr ? `${latest.pbr.toFixed(2)}배` : '-' },
        { label: 'ROE', value: latest.roe ? `${latest.roe.toFixed(2)}%` : '-' },
        { label: '부채비율', value: latest.debtRatio ? `${latest.debtRatio.toFixed(2)}%` : '-' },
      ]
    : [];

  return (
    <div>
      {latest && (
        <p className="mb-3 text-xs text-muted-foreground">
          {latest.fiscalYear}년 {latest.fiscalQuarter}분기 기준
        </p>
      )}

      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 7 }).map((_, i) => (
            <div key={i} className="flex justify-between">
              <div className="h-4 w-20 animate-pulse rounded bg-muted" />
              <div className="h-4 w-24 animate-pulse rounded bg-muted" />
            </div>
          ))}
        </div>
      ) : rows.length > 0 ? (
        <table className="w-full text-sm">
          <tbody className="divide-y">
            {rows.map(({ label, value }) => (
              <tr key={label}>
                <td className="py-2 text-muted-foreground">{label}</td>
                <td className="py-2 text-right font-medium">{value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="text-sm text-muted-foreground">재무 데이터가 없습니다</p>
      )}
    </div>
  );
}
