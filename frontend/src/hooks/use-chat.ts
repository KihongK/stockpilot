import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import type { ChatSession, ChatMessage, Stock } from '@/types/api';

interface BackendStock {
  id: string;
  symbol: string;
  name_ko: string;
  name_en: string | null;
  market: 'KOSPI' | 'KOSDAQ';
  sector: string | null;
  current_price: number | null;
  change_rate: number | null;
  volume: number | null;
}

interface BackendChatSession {
  id: string;
  title: string | null;
  stock_context: BackendStock | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

interface BackendChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent_context: {
    agents_invoked: string[];
    sources: string[];
    confidence: number;
  } | null;
  created_at: string;
}

interface BackendChatSessionDetail {
  session: BackendChatSession;
  messages: BackendChatMessage[];
}

function mapStock(stock: BackendStock): Stock {
  return {
    id: stock.id,
    symbol: stock.symbol,
    nameKo: stock.name_ko,
    nameEn: stock.name_en,
    market: stock.market,
    sector: stock.sector,
    currentPrice: stock.current_price,
    changeRate: stock.change_rate,
    volume: stock.volume,
  };
}

function mapChatSession(session: BackendChatSession): ChatSession {
  return {
    id: session.id,
    title: session.title,
    stockContext: session.stock_context ? mapStock(session.stock_context) : null,
    messageCount: session.message_count,
    createdAt: session.created_at,
    updatedAt: session.updated_at,
  };
}

function mapChatMessage(message: BackendChatMessage): ChatMessage {
  return {
    id: message.id,
    role: message.role,
    content: message.content,
    agentContext: message.agent_context
      ? {
          agentsInvoked: message.agent_context.agents_invoked,
          sources: message.agent_context.sources,
          confidence: message.agent_context.confidence,
        }
      : null,
    createdAt: message.created_at,
  };
}

export function useChatSessions() {
  return useQuery({
    queryKey: ['chatSessions'],
    queryFn: async () => {
      const sessions = await apiClient.get<BackendChatSession[]>('/chat/sessions');
      return sessions.map(mapChatSession);
    },
  });
}

export function useChatMessages(sessionId: string) {
  return useQuery({
    queryKey: ['chatMessages', sessionId],
    queryFn: async () => {
      const detail = await apiClient.get<BackendChatSessionDetail>(
        `/chat/sessions/${sessionId}`,
      );
      return {
        session: mapChatSession(detail.session),
        messages: detail.messages.map(mapChatMessage),
      };
    },
    enabled: !!sessionId,
  });
}

export function useCreateChatSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: { stockSymbol?: string; title?: string } | undefined) => {
      const session = await apiClient.post<BackendChatSession>('/chat/sessions', {
        stock_symbol: data?.stockSymbol,
        title: data?.title,
      });
      return mapChatSession(session);
    },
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
    mutationFn: async (content: string) => {
      const message = await apiClient.post<BackendChatMessage>(
        `/chat/sessions/${sessionId}/messages`,
        {
          content,
        },
      );
      return mapChatMessage(message);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatMessages', sessionId] });
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
}
