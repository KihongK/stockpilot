'use client';

import Link from 'next/link';
import { Zap, GitBranch } from 'lucide-react';
import { Button, buttonVariants } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { Skill } from '@/types/skill';
import { SOURCE_LABELS } from '@/types/skill';

interface SkillCardProps {
  skill: Skill;
  onDelete: (skill: Skill) => void;
}

export function SkillCard({ skill, onDelete }: SkillCardProps) {
  const isCustom = skill.source === 'custom';

  return (
    <div className="rounded-xl border bg-card p-5 space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
            <Zap className="h-4 w-4 text-primary" />
          </div>
          <div className="min-w-0">
            <p className="font-semibold truncate">{skill.name}</p>
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <GitBranch className="h-3 w-3" />
              <span>v{skill.version}</span>
            </div>
          </div>
        </div>
        <span className={cn(
          'shrink-0 rounded-full border px-2 py-0.5 text-xs font-medium',
          isCustom ? 'border-primary/30 text-primary bg-primary/5' : 'text-muted-foreground',
        )}>
          {SOURCE_LABELS[skill.source]}
        </span>
      </div>

      {skill.agentTypes.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {skill.agentTypes.map((type) => (
            <span
              key={type}
              className="rounded-md bg-muted px-2 py-0.5 text-xs text-muted-foreground font-mono"
            >
              {type}
            </span>
          ))}
        </div>
      )}

      <div className="flex items-center gap-2 pt-1">
        {isCustom && (
          <>
            <Link
              href={`/settings/skills/${skill.id}`}
              className={cn(buttonVariants({ variant: 'outline', size: 'sm' }))}
            >
              편집
            </Link>
            <Button size="sm" variant="destructive" onClick={() => onDelete(skill)}>
              삭제
            </Button>
          </>
        )}
        {!isCustom && (
          <span className="text-xs text-muted-foreground">시스템 스킬 — 읽기 전용</span>
        )}
      </div>
    </div>
  );
}
