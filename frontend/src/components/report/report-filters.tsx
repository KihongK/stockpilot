'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { REPORT_TYPES, REPORT_STATUS_LABELS } from '@/lib/constants';

export function ReportFilters() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const update = (key: string, value: string) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value) {
      params.set(key, value);
    } else {
      params.delete(key);
    }
    router.replace(`/reports?${params.toString()}`);
  };

  return (
    <div className="flex flex-wrap gap-3">
      <select
        value={searchParams.get('status') ?? ''}
        onChange={(e) => update('status', e.target.value)}
        className="rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
      >
        <option value="">전체 상태</option>
        {Object.entries(REPORT_STATUS_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>

      <select
        value={searchParams.get('report_type') ?? ''}
        onChange={(e) => update('report_type', e.target.value)}
        className="rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
      >
        <option value="">전체 유형</option>
        {REPORT_TYPES.map(({ value, label }) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>

      <input
        type="text"
        placeholder="종목 코드로 필터..."
        value={searchParams.get('stock_symbol') ?? ''}
        onChange={(e) => update('stock_symbol', e.target.value)}
        className="rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
      />
    </div>
  );
}
