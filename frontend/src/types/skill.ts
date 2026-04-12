export type SkillSource = 'system' | 'custom';

export interface Skill {
  id: string;
  name: string;
  source: SkillSource;
  agentTypes: string[];
  body: string;
  frontmatter: Record<string, unknown>;
  ownerUserId: string | null;
  version: number;
  createdAt: string;
  updatedAt: string;
}

export interface SkillCreate {
  name: string;
  agentTypes?: string[];
  body?: string;
  frontmatter?: Record<string, unknown>;
}

export interface SkillUpdate {
  name?: string;
  agentTypes?: string[];
  body?: string;
  frontmatter?: Record<string, unknown>;
}

export const SOURCE_LABELS: Record<SkillSource, string> = {
  system: '시스템',
  custom: '커스텀',
};
