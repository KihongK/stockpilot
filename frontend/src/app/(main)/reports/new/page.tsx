'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useCreateReport } from '@/hooks/use-reports';
import { REPORT_TYPES } from '@/lib/constants';

export default function NewReportPage() {
  const router = useRouter();
  const createReport = useCreateReport();
  const [symbolInput, setSymbolInput] = useState('');
  const [symbols, setSymbols] = useState<string[]>([]);
  const [reportType, setReportType] = useState('comprehensive');
  const [includeCommunity, setIncludeCommunity] = useState(false);

  const addSymbol = () => {
    const s = symbolInput.trim().toUpperCase();
    if (s && !symbols.includes(s) && symbols.length < 5) {
      setSymbols([...symbols, s]);
      setSymbolInput('');
    }
  };

  const removeSymbol = (s: string) => {
    setSymbols(symbols.filter((sym) => sym !== s));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (symbols.length === 0) return;

    const report = await createReport.mutateAsync({
      stockSymbols: symbols,
      reportType,
      includeCommunity,
    });
    router.push(`/reports/${report.id}`);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">새 AI 리포트 생성</h1>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold">종목 선택 (최대 5개)</h2>
          <div className="flex gap-2">
            <input
              type="text"
              value={symbolInput}
              onChange={(e) => setSymbolInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSymbol())}
              placeholder="종목코드 입력 (예: 005930)"
              className="flex-1 rounded-md border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
            <button
              type="button"
              onClick={addSymbol}
              className="rounded-md border px-4 py-2 text-sm hover:bg-muted"
            >
              추가
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            {symbols.map((s) => (
              <span
                key={s}
                className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-3 py-1 text-sm font-medium text-primary"
              >
                {s}
                <button
                  type="button"
                  onClick={() => removeSymbol(s)}
                  className="ml-1 text-primary/60 hover:text-primary"
                >
                  ×
                </button>
              </span>
            ))}
            {symbols.length === 0 && (
              <p className="text-sm text-muted-foreground">종목을 추가해주세요</p>
            )}
          </div>
        </div>

        <div className="rounded-xl border bg-card p-6 space-y-4">
          <h2 className="font-semibold">리포트 유형</h2>
          <div className="grid grid-cols-2 gap-3">
            {REPORT_TYPES.map(({ value, label }) => (
              <label
                key={value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-4 transition-colors ${
                  reportType === value ? 'border-primary bg-primary/5' : 'hover:bg-muted/50'
                }`}
              >
                <input
                  type="radio"
                  name="reportType"
                  value={value}
                  checked={reportType === value}
                  onChange={() => setReportType(value)}
                  className="accent-primary"
                />
                <span className="text-sm font-medium">{label}</span>
              </label>
            ))}
          </div>

          <label className="flex cursor-pointer items-center gap-3">
            <input
              type="checkbox"
              checked={includeCommunity}
              onChange={(e) => setIncludeCommunity(e.target.checked)}
              className="accent-primary"
            />
            <span className="text-sm">커뮤니티 감성 분석 포함</span>
          </label>
        </div>

        {createReport.error && (
          <p className="text-sm text-destructive">리포트 생성에 실패했습니다. 다시 시도해주세요.</p>
        )}

        <button
          type="submit"
          disabled={symbols.length === 0 || createReport.isPending}
          className="w-full rounded-md bg-primary px-4 py-3 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          {createReport.isPending ? 'AI 분석 시작 중...' : 'AI 리포트 생성'}
        </button>
      </form>
    </div>
  );
}
