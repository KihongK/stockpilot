'use client';

import { useState, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { Search } from 'lucide-react';
import { useStocks } from '@/hooks/use-stocks';

export function SearchBar() {
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  const { data } = useStocks({ q: query, size: 8 });

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setOpen(true);
      }
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, []);

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  return (
    <div ref={ref} className="relative w-64">
      <div
        className="flex cursor-pointer items-center gap-2 rounded-lg border bg-muted/50 px-3 py-2 text-sm text-muted-foreground hover:bg-muted"
        onClick={() => setOpen(true)}
      >
        <Search className="h-4 w-4" />
        <span className="flex-1">종목 검색...</span>
        <kbd className="rounded border bg-background px-1.5 py-0.5 text-xs">⌘K</kbd>
      </div>

      {open && (
        <div className="absolute right-0 top-full z-50 mt-1 w-80 rounded-xl border bg-card shadow-lg">
          <div className="flex items-center gap-2 border-b px-3 py-2">
            <Search className="h-4 w-4 text-muted-foreground" />
            <input
              autoFocus
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="종목명 또는 코드 입력"
              className="flex-1 bg-transparent text-sm outline-none"
            />
          </div>
          <ul className="max-h-64 overflow-y-auto p-1">
            {data?.items.map((stock) => (
              <li key={stock.id}>
                <button
                  onClick={() => {
                    router.push(`/stocks/${stock.symbol}`);
                    setOpen(false);
                    setQuery('');
                  }}
                  className="flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-left text-sm hover:bg-muted"
                >
                  <div>
                    <p className="font-medium">{stock.nameKo}</p>
                    <p className="text-xs text-muted-foreground">
                      {stock.symbol} · {stock.market}
                    </p>
                  </div>
                </button>
              </li>
            ))}
            {query && !data?.items.length && (
              <li className="px-3 py-4 text-center text-sm text-muted-foreground">
                검색 결과가 없습니다
              </li>
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
