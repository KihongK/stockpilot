'use client';

import { use } from 'react';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';
import { buttonVariants } from '@/components/ui/button';
import { Button } from '@/components/ui/button';
import { useAgent, useAgentSkills, useUpdateAgentSkillBinding } from '@/hooks/use-agents';
import { useSkills } from '@/hooks/use-skills';
import { cn } from '@/lib/utils';

interface Props {
  params: Promise<{ name: string }>;
}

export default function AgentDetailPage({ params }: Props) {
  const { name } = use(params);
  const { data: agent, isLoading: agentLoading } = useAgent(name);
  const { data: matrix, isLoading: matrixLoading } = useAgentSkills(name);
  const { data: allSkills } = useSkills();
  const updateBinding = useUpdateAgentSkillBinding();

  if (agentLoading || matrixLoading) {
    return <div className="h-96 animate-pulse rounded-xl bg-muted" />;
  }

  if (!agent) {
    return (
      <div className="rounded-xl border border-dashed bg-card p-12 text-center text-sm text-muted-foreground">
        에이전트를 찾을 수 없습니다.
      </div>
    );
  }

  const bindingMap = new Map(
    (matrix?.bindings ?? []).map((b) => [b.skillName, b]),
  );

  const skills = allSkills ?? [];

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="flex items-center gap-3">
        <Link
          href="/settings/agents"
          className={cn(buttonVariants({ variant: 'ghost', size: 'icon-sm' }))}
        >
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <div>
          <h2 className="font-semibold">{agent.displayName}</h2>
          <p className="text-xs text-muted-foreground font-mono">{agent.name} · {agent.defaultModel}</p>
        </div>
      </div>

      <div className="rounded-xl border bg-card p-5 space-y-1">
        <p className="text-xs font-medium text-muted-foreground mb-3">스킬 활성화</p>
        {skills.length === 0 && (
          <p className="text-sm text-muted-foreground">등록된 스킬이 없습니다.</p>
        )}
        {skills.map((skill) => {
          const binding = bindingMap.get(skill.name);
          const enabled = binding?.enabled ?? false;
          return (
            <div
              key={skill.id}
              className="flex items-center justify-between gap-4 py-2 border-b last:border-0"
            >
              <div className="min-w-0">
                <p className="text-sm font-medium">{skill.name}</p>
                <p className="text-xs text-muted-foreground">{skill.source}</p>
              </div>
              <Button
                size="sm"
                variant={enabled ? 'default' : 'outline'}
                disabled={updateBinding.isPending}
                onClick={() =>
                  updateBinding.mutate({
                    agentName: name,
                    skillName: skill.name,
                    data: { enabled: !enabled },
                  })
                }
              >
                {enabled ? '활성' : '비활성'}
              </Button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
