'use client';

import { SectorHeatmap } from './sector-heatmap';

export function MarketOverview() {
  return (
    <div className="rounded-xl border bg-card">
      <div className="border-b px-4 py-3">
        <h2 className="text-sm font-semibold">시장 개요</h2>
      </div>
      <div className="p-4 space-y-4">
        <div className="grid grid-cols-2 gap-4">
          {['KOSPI', 'KOSDAQ'].map((market) => (
            <div key={market} className="rounded-lg bg-muted/50 p-3">
              <p className="text-xs font-medium text-muted-foreground">{market}</p>
              <p className="mt-1 text-xl font-bold">-</p>
              <p className="text-xs text-muted-foreground">데이터 로딩 중</p>
            </div>
          ))}
        </div>
        <SectorHeatmap />
      </div>
    </div>
  );
}
