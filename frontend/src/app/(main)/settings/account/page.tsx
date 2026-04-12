'use client';

import { useAuthStore } from '@/stores/auth-store';

export default function AccountPage() {
  const user = useAuthStore((s) => s.user);

  return (
    <div className="space-y-6 max-w-lg">
      <div className="rounded-xl border bg-card p-6 space-y-4">
        <h2 className="font-semibold">계정 정보</h2>
        <div className="space-y-3">
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">이름</p>
            <p className="text-sm">{user?.name ?? '—'}</p>
          </div>
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">이메일</p>
            <p className="text-sm">{user?.email ?? '—'}</p>
          </div>
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">플랜</p>
            <p className="text-sm capitalize">{user?.role ?? '—'}</p>
          </div>
        </div>
      </div>
      <p className="text-xs text-muted-foreground">계정 편집 기능은 준비 중입니다.</p>
    </div>
  );
}
