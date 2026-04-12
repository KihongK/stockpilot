export interface AgentConfig {
  name: string;
  displayName: string;
  defaultSkills: string[];
  allowedSkills: string[];
  defaultModel: string;
  systemPromptPreview: string;
}

export interface AgentSkillBinding {
  id: string;
  userId: string;
  agentName: string;
  skillName: string;
  enabled: boolean;
  modelOverride: string | null;
  createdAt: string;
}

export interface AgentSkillMatrix {
  agentName: string;
  bindings: AgentSkillBinding[];
}

export interface AgentSkillBindingUpdate {
  enabled: boolean;
  modelOverride?: string;
}
