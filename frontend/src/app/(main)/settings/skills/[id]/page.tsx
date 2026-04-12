'use client';

import { useState, use } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, Save } from 'lucide-react';
import { Button, buttonVariants } from '@/components/ui/button';
import { SkillEditor } from '@/components/settings/skill-editor';
import { useSkill, useUpdateSkill } from '@/hooks/use-skills';
import { cn } from '@/lib/utils';

const AGENT_OPTIONS = ['financial', 'news', 'research', 'community', 'analyst', 'report'];

interface Props {
  params: Promise<{ id: string }>;
}

export default function SkillDetailPage({ params }: Props) {
  const { id } = use(params);
  const router = useRouter();
  const { data: skill, isLoading } = useSkill(id);
  const updateSkill = useUpdateSkill();

  const [body, setBody] = useState('');
  const [agentTypes, setAgentTypes] = useState<string[]>([]);
  const [initialized, setInitialized] = useState(false);

  if (!initialized && skill) {
    setBody(skill.body);
    setAgentTypes(skill.agentTypes);
    setInitialized(true);
  }

  const toggleAgent = (agent: string) => {
    setAgentTypes((prev) =>
      prev.includes(agent) ? prev.filter((a) => a !== agent) : [...prev, agent],
    );
  };

  const handleSave = () => {
    if (!skill) return;
    updateSkill.mutate(
      { id: skill.id, data: { body, agentTypes } },
      { onSuccess: () => router.push('/settings/skills') },
    );
  };

  if (isLoading) {
    return <div className="h-96 animate-pulse rounded-xl bg-muted" />;
  }

  if (!skill) {
    return (
      <div className="rounded-xl border border-dashed bg-card p-12 text-center text-sm text-muted-foreground">
        스킬을 찾을 수 없습니다.
      </div>
    );
  }

  const isSystem = skill.source === 'system';

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center gap-3">
        <Link
          href="/settings/skills"
          className={cn(buttonVariants({ variant: 'ghost', size: 'icon-sm' }))}
        >
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div>
          <h2 className="font-semibold">{skill.name}</h2>
          <p className="text-xs text-muted-foreground">
            {skill.source} · v{skill.version}
          </p>
        </div>
      </div>

      {!isSystem && (
        <div className="rounded-xl border bg-card p-5 space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-muted-foreground">사용 에이전트</label>
            <div className="flex flex-wrap gap-2">
              {AGENT_OPTIONS.map((agent) => (
                <button
                  key={agent}
                  onClick={() => toggleAgent(agent)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium font-mono transition-colors ${
                    agentTypes.includes(agent)
                      ? 'border-primary bg-primary/10 text-primary'
                      : 'border-border text-muted-foreground hover:border-foreground/30'
                  }`}
                >
                  {agent}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="space-y-2">
        <p className="text-sm font-medium">스킬 내용 (Markdown)</p>
        <SkillEditor
          value={body}
          onChange={isSystem ? () => {} : setBody}
          language="markdown"
        />
        {isSystem && (
          <p className="text-xs text-muted-foreground">시스템 스킬은 읽기 전용입니다.</p>
        )}
      </div>

      {!isSystem && (
        <div className="flex justify-end gap-2">
          <Link href="/settings/skills" className={cn(buttonVariants({ variant: 'outline' }))}>
            취소
          </Link>
          <Button onClick={handleSave} disabled={updateSkill.isPending}>
            <Save className="h-4 w-4" />
            {updateSkill.isPending ? '저장 중...' : '저장'}
          </Button>
        </div>
      )}
    </div>
  );
}
