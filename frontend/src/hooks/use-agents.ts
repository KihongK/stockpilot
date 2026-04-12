import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type {
  AgentConfig,
  AgentSkillMatrix,
  AgentSkillBinding,
  AgentSkillBindingUpdate,
} from '@/types/agent';

export function useAgents() {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.get<AgentConfig[]>('/agents'),
    enabled: !!accessToken,
  });
}

export function useAgent(name: string) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['agent', name],
    queryFn: () => apiClient.get<AgentConfig>(`/agents/${name}`),
    enabled: !!accessToken && !!name,
  });
}

export function useAgentSkills(name: string) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['agent-skills', name],
    queryFn: () => apiClient.get<AgentSkillMatrix>(`/agents/${name}/skills`),
    enabled: !!accessToken && !!name,
  });
}

export function useUpdateAgentSkillBinding() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      agentName,
      skillName,
      data,
    }: {
      agentName: string;
      skillName: string;
      data: AgentSkillBindingUpdate;
    }) =>
      apiClient.patch<AgentSkillBinding>(
        `/agents/${agentName}/skills/${skillName}`,
        data,
      ),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ['agent-skills', vars.agentName] });
    },
  });
}
