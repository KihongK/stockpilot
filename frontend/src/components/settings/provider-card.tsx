'use client';

import { Server, CheckCircle2, Clock, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { KNOWN_PROVIDERS, type ProviderCredential } from '@/types/provider';

interface ProviderCardProps {
  credential: ProviderCredential;
  onDelete: (credential: ProviderCredential) => void;
  onTest: (provider: string) => void;
  testing?: boolean;
}

function providerLabel(slug: string): string {
  return KNOWN_PROVIDERS.find((p) => p.slug === slug)?.label ?? slug;
}

function formatDate(iso: string | null): string {
  if (!iso) return '미검증';
  return new Date(iso).toLocaleDateString('ko-KR', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function ProviderCard({ credential, onDelete, onTest, testing }: ProviderCardProps) {
  return (
    <div className="rounded-xl border bg-card p-5 space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
            <Server className="h-4 w-4 text-primary" />
          </div>
          <div className="min-w-0">
            <p className="font-semibold truncate">{providerLabel(credential.provider)}</p>
            <p className="text-xs text-muted-foreground font-mono">{credential.provider}</p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1.5 text-xs text-muted-foreground">
          {credential.lastValidatedAt ? (
            <CheckCircle2 className="h-3.5 w-3.5 text-green-500" />
          ) : (
            <Clock className="h-3.5 w-3.5" />
          )}
          <span>{formatDate(credential.lastValidatedAt)}</span>
        </div>
      </div>

      <div className="flex items-center gap-2 pt-1">
        <Button
          size="sm"
          variant="outline"
          onClick={() => onTest(credential.provider)}
          disabled={testing}
        >
          {testing ? '테스트 중...' : '연결 테스트'}
        </Button>
        <Button size="sm" variant="destructive" onClick={() => onDelete(credential)}>
          <Trash2 className="h-3.5 w-3.5" />
          삭제
        </Button>
      </div>
    </div>
  );
}
