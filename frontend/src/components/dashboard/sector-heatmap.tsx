'use client';

import { cn } from '@/lib/utils';

const SECTORS = [
  { name: '반도체', change: 1.24 },
  { name: '자동차', change: -0.87 },
  { name: '화학', change: 0.43 },
  { name: '바이오', change: 2.15 },
  { name: '금융', change: -0.32 },
  { name: '철강', change: 0.67 },
  { name: '에너지', change: -1.45 },
  { name: 'IT', change: 0.98 },
  { name: '통신', change: 0.12 },
  { name: '유통', change: -0.55 },
  { name: '건설', change: 1.78 },
  { name: '식품', change: 0.33 },
];

function getHeatmapColor(change: number): string {
  if (change >= 2) return 'bg-red-600 text-white';
  if (change >= 1) return 'bg-red-500 text-white';
  if (change >= 0) return 'bg-red-200 text-red-900';
  if (change >= -1) return 'bg-blue-200 text-blue-900';
  if (change >= -2) return 'bg-blue-500 text-white';
  return 'bg-blue-600 text-white';
}

export function SectorHeatmap() {
  return (
    <div>
      <p className="mb-2 text-xs font-medium text-muted-foreground">섹터별 등락</p>
      <div className="grid grid-cols-4 gap-1.5">
        {SECTORS.map((sector) => (
          <div
            key={sector.name}
            className={cn(
              'rounded-md p-2 text-center transition-opacity hover:opacity-80',
              getHeatmapColor(sector.change),
            )}
          >
            <p className="text-xs font-medium leading-tight">{sector.name}</p>
            <p className="text-xs font-semibold">
              {sector.change > 0 ? '+' : ''}{sector.change.toFixed(2)}%
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
