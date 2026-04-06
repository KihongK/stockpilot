'use client';

import { useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { useSendMessage, useCreateChatSession } from '@/hooks/use-chat';
import { Send } from 'lucide-react';

interface ChatInputProps {
  sessionId: string | null;
}

export function ChatInput({ sessionId }: ChatInputProps) {
  const router = useRouter();
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const sendMessage = useSendMessage(sessionId ?? '');
  const createSession = useCreateChatSession();

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const content = text.trim();
    if (!content) return;

    setText('');

    if (!sessionId) {
      // Create session first, then send
      const session = await createSession.mutateAsync(undefined);
      router.push(`/chat/${session.id}`);
      return;
    }

    sendMessage.mutate(content);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const isLoading = sendMessage.isPending || createSession.isPending;

  return (
    <form onSubmit={handleSubmit} className="flex items-end gap-2">
      <textarea
        ref={textareaRef}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="주식에 대해 질문하세요... (Enter로 전송, Shift+Enter로 줄바꿈)"
        rows={1}
        className="flex-1 resize-none rounded-xl border bg-background px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring max-h-40 overflow-y-auto"
        style={{ lineHeight: '1.5' }}
      />
      <button
        type="submit"
        disabled={!text.trim() || isLoading}
        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
      >
        <Send className="h-4 w-4" />
      </button>
    </form>
  );
}
