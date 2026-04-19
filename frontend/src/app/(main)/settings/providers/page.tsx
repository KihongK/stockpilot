'use client';

import { useState } from 'react';
import { Plus, Key } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ProviderCard } from '@/components/settings/provider-card';
import { ConfirmDialog } from '@/components/settings/confirm-dialog';
import { useProviders, useDeleteProvider, useTestProvider, useCreateProvider } from '@/hooks/use-providers';
import { KNOWN_PROVIDERS, type ProviderCredential } from '@/types/provider';

export default function ProvidersPage() {
  const { data: credentials, isLoading } = useProviders();
  const deleteProvider = useDeleteProvider();
  const testProvider = useTestProvider();
  const createProvider = useCreateProvider();

  const [deleteTarget, setDeleteTarget] = useState<ProviderCredential | null>(null);
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [newProvider, setNewProvider] = useState('openai');
  const [newToken, setNewToken] = useState('');

  const handleTest = (provider: string) => {
    setTestingProvider(provider);
    testProvider.mutate(provider, {
      onSettled: () => setTestingProvider(null),
    });
  };

  const handleAdd = () => {
    if (!newProvider || !newToken) return;
    createProvider.mutate(
      { provider: newProvider, token: newToken },
      {
        onSuccess: () => {
          setShowAdd(false);
          setNewToken('');
        },
      },
    );
  };

  if (isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2">
        {[1, 2].map((i) => (
          <div key={i} className="h-32 animate-pulse rounded-xl bg-muted" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          OpenAI/Codex-first V1 자격증명을 안전하게 저장합니다. Claude는 보조 경로이며 로컬 프로바이더는 별도 엔드포인트 설정을 사용합니다. (Fernet 암호화)
        </p>
        <Button size="sm" onClick={() => setShowAdd(true)}>
          <Plus className="h-4 w-4" />
          API 키 추가
        </Button>
      </div>

      {showAdd && (
        <div className="rounded-xl border bg-card p-5 space-y-4">
          <h3 className="font-medium text-sm">새 API 키 등록</h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">프로바이더</label>
              <select
                value={newProvider}
                onChange={(e) => setNewProvider(e.target.value)}
                className="w-full rounded-lg border bg-background px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-ring/50"
              >
                {KNOWN_PROVIDERS.map((p) => (
                  <option key={p.slug} value={p.slug}>{p.label}</option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">API 키</label>
              <div className="flex items-center gap-2">
                <Key className="h-4 w-4 shrink-0 text-muted-foreground" />
                <input
                  type="password"
                  value={newToken}
                  onChange={(e) => setNewToken(e.target.value)}
                  placeholder="sk-..."
                  className="w-full rounded-lg border bg-background px-3 py-2 text-sm font-mono outline-none focus:ring-2 focus:ring-ring/50"
                />
              </div>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" size="sm" onClick={() => { setShowAdd(false); setNewToken(''); }}>
              취소
            </Button>
            <Button size="sm" onClick={handleAdd} disabled={!newToken || createProvider.isPending}>
              {createProvider.isPending ? '저장 중...' : '저장'}
            </Button>
          </div>
        </div>
      )}

      {!credentials?.length ? (
        <div className="rounded-xl border border-dashed bg-card p-12 text-center text-sm text-muted-foreground">
          등록된 API 키가 없습니다.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {credentials.map((cred) => (
            <ProviderCard
              key={cred.id}
              credential={cred}
              onDelete={setDeleteTarget}
              onTest={handleTest}
              testing={testingProvider === cred.provider}
            />
          ))}
        </div>
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        title="API 키 삭제"
        description={`"${deleteTarget?.provider}" API 키를 삭제하시겠습니까?`}
        confirmLabel="삭제"
        destructive
        onConfirm={() => {
          if (deleteTarget) {
            deleteProvider.mutate(deleteTarget.provider);
            setDeleteTarget(null);
          }
        }}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
