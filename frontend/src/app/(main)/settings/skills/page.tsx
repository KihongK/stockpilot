'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Plus } from 'lucide-react';
import { buttonVariants } from '@/components/ui/button';
import { SkillCard } from '@/components/settings/skill-card';
import { ConfirmDialog } from '@/components/settings/confirm-dialog';
import { useSkills, useDeleteSkill } from '@/hooks/use-skills';
import type { Skill } from '@/types/skill';
import { cn } from '@/lib/utils';

export default function SkillsPage() {
  const { data: skills, isLoading } = useSkills();
  const deleteSkill = useDeleteSkill();
  const [deleteTarget, setDeleteTarget] = useState<Skill | null>(null);

  if (isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-40 animate-pulse rounded-xl bg-muted" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          커스텀 스킬을 작성하거나 시스템 스킬을 확인합니다.
        </p>
        <Link href="/settings/skills/new" className={cn(buttonVariants({ size: 'sm' }))}>
          <Plus className="h-4 w-4" />
          스킬 추가
        </Link>
      </div>

      {!skills?.length ? (
        <div className="rounded-xl border border-dashed bg-card p-12 text-center text-sm text-muted-foreground">
          등록된 스킬이 없습니다.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {skills.map((skill) => (
            <SkillCard key={skill.id} skill={skill} onDelete={setDeleteTarget} />
          ))}
        </div>
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        title="스킬 삭제"
        description={`"${deleteTarget?.name}"를 삭제하시겠습니까? 이 작업은 되돌릴 수 없습니다.`}
        confirmLabel="삭제"
        destructive
        onConfirm={() => {
          if (deleteTarget) {
            deleteSkill.mutate(deleteTarget.id);
            setDeleteTarget(null);
          }
        }}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
