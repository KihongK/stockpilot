'use client';

import { useEffect, useRef } from 'react';
import { useChatMessages } from '@/hooks/use-chat';
import { UserMessage } from './user-message';
import { AssistantMessage } from './assistant-message';
import { Loader2 } from 'lucide-react';

interface ChatMessagesProps {
  sessionId: string;
}

export function ChatMessages({ sessionId }: ChatMessagesProps) {
  const { data, isLoading } = useChatMessages(sessionId);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [data?.messages]);

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const messages = data?.messages ?? [];

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
      {messages.length === 0 ? (
        <div className="flex h-full items-center justify-center">
          <div className="text-center space-y-2">
            <p className="text-sm text-muted-foreground">대화를 시작하세요</p>
          </div>
        </div>
      ) : (
        messages.map((message) =>
          message.role === 'user' ? (
            <UserMessage key={message.id} message={message} />
          ) : message.role === 'assistant' ? (
            <AssistantMessage key={message.id} message={message} />
          ) : null,
        )
      )}
      <div ref={bottomRef} />
    </div>
  );
}
