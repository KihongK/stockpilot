import { SettingsNav } from '@/components/settings/settings-nav';

export default function SettingsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">설정</h1>
        <p className="text-sm text-muted-foreground mt-1">프로바이더, 에이전트, 스킬을 관리합니다.</p>
      </div>
      <SettingsNav />
      <div>{children}</div>
    </div>
  );
}
