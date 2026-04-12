'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, Save } from 'lucide-react';
import { Button, buttonVariants } from '@/components/ui/button';
import { SkillEditor } from '@/components/settings/skill-editor';
import { useCreateSkill } from '@/hooks/use-skills';
import { cn } from '@/lib/utils';

const AGENT_OPTIONS = ['financial', 'news', 'research', 'community', 'analyst', 'report'];

export default function NewSkillPage() {
  const router = useRouter();
  const createSkill = useCreateSkill();

  const [name, setName] = useState('');
  const [agentTypes, setAgentTypes] = useState<string[]>([]);
  const [body, setBody] = useState('# 스킬 이름\n\n스킬 설명을 여기에 작성합니다.');

  const toggleAgent = (agent: string) => {
    setAgentTypes((prev) =>
      prev.includes(agent) ? prev.filter((a) => a !== agent) : [...prev, agent],
    );
  };

  const handleSave = () => {
    if (!name || !body) return;
    createSkill.mutate(
      { name, agentTypes, body },
      { onSuccess: () => router.push('/settings/skills') },
    );
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center gap-3">
        <Link
          href="/settings/skills"
          className={cn(buttonVariants({ variant: 'ghost', size: 'icon-sm' }))}
        >
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <h2 className="font-semibold">새 스킬 만들기</h2>
      </div>

      <div className="rounded-xl border bg-card p-5 space-y-4">
        <div className="space-y-1.5">
          <label className="text-xs font-medium text-muted-foreground">이름</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="my-skill"
            className="w-full rounded-lg border bg-background px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-ring/50"
          />
        </div>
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

      <div className="space-y-2">
        <p className="text-sm font-medium">스킬 내용 (Markdown)</p>
        <SkillEditor value={body} onChange={setBody} language="markdown" />
      </div>

      <div className="flex justify-end gap-2">
        <Link href="/settings/skills" className={cn(buttonVariants({ variant: 'outline' }))}>
          취소
        </Link>
        <Button onClick={handleSave} disabled={createSkill.isPending || !name}>
          <Save className="h-4 w-4" />
          {createSkill.isPending ? '저장 중...' : '저장'}
        </Button>
      </div>
    </div>
  );
}
