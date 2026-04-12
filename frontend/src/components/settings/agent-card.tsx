'use client';

import Link from 'next/link';
import { Bot, Zap } from 'lucide-react';
import { buttonVariants } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { AgentConfig } from '@/types/agent';

interface AgentCardProps {
  agent: AgentConfig;
}

export function AgentCard({ agent }: AgentCardProps) {
  return (
    <div className="rounded-xl border bg-card p-5 space-y-3">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
            <Bot className="h-4 w-4 text-primary" />
          </div>
          <div className="min-w-0">
            <p className="font-semibold truncate">{agent.displayName}</p>
            <p className="text-xs text-muted-foreground font-mono">{agent.name}</p>
          </div>
        </div>
        <span className="shrink-0 rounded-full border px-2 py-0.5 text-xs font-medium text-muted-foreground font-mono">
          {agent.defaultModel}
        </span>
      </div>

      {agent.systemPromptPreview && (
        <p className="text-sm text-muted-foreground line-clamp-2">{agent.systemPromptPreview}</p>
      )}

      {agent.defaultSkills.length > 0 && (
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <Zap className="h-3 w-3" />
          <span>기본 스킬 {agent.defaultSkills.length}개</span>
        </div>
      )}

      <div className="flex items-center gap-2 pt-1">
        <Link
          href={`/settings/agents/${agent.name}`}
          className={cn(buttonVariants({ variant: 'outline', size: 'sm' }))}
        >
          스킬 관리
        </Link>
      </div>
    </div>
  );
}
