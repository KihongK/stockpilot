import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '@/stores/auth-store';
import { apiClient } from '@/lib/api-client';
import type { ChatSession, ChatMessage, PaginatedResponse } from '@/types/api';

export function useChatSessions() {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['chatSessions'],
    queryFn: () => apiClient.get<PaginatedResponse<ChatSession>>('/chat/sessions'),
    enabled: !!accessToken,
  });
}

export function useChatMessages(sessionId: string) {
  const accessToken = useAuthStore((s) => s.tokens?.accessToken);
  return useQuery({
    queryKey: ['chatMessages', sessionId],
    queryFn: () =>
      apiClient.get<{ messages: ChatMessage[]; session: ChatSession }>(
        `/chat/sessions/${sessionId}`,
      ),
    enabled: !!accessToken && !!sessionId,
  });
}

export function useCreateChatSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { stockSymbol?: string; title?: string } | undefined) =>
      apiClient.post<ChatSession>('/chat/sessions', {
        stock_symbol: data?.stockSymbol,
        title: data?.title,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
}

export function useDeleteChatSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) =>
      apiClient.delete(`/chat/sessions/${sessionId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
}

export function useSendMessage(sessionId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (content: string) =>
      apiClient.post<ChatMessage>(`/chat/sessions/${sessionId}/messages`, {
        content,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatMessages', sessionId] });
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
}
