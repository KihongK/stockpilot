'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useChatSessions, useCreateChatSession, useDeleteChatSession } from '@/hooks/use-chat';
import { formatDate } from '@/lib/utils';
import { Plus, Trash2, MessageSquare } from 'lucide-react';

interface ChatSidebarProps {
  activeSessionId: string | null;
}

export function ChatSidebar({ activeSessionId }: ChatSidebarProps) {
  const router = useRouter();
  const { data, isLoading } = useChatSessions();
  const createSession = useCreateChatSession();
  const deleteSession = useDeleteChatSession();

  const handleNew = async () => {
    const session = await createSession.mutateAsync(undefined);
    router.push(`/chat/${session.id}`);
  };

  const handleDelete = (e: React.MouseEvent, sessionId: string) => {
    e.preventDefault();
    if (confirm('대화를 삭제하시겠습니까?')) {
      deleteSession.mutate(sessionId);
      if (activeSessionId === sessionId) {
        router.push('/chat');
      }
    }
  };

  return (
    <aside className="w-64 border-r bg-card flex flex-col">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <span className="text-sm font-semibold">대화 목록</span>
        <button
          onClick={handleNew}
          disabled={createSession.isPending}
          className="flex items-center gap-1 rounded-md bg-primary px-2.5 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          <Plus className="h-3 w-3" />
          새 대화
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
        {isLoading
          ? Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-10 animate-pulse rounded-md bg-muted" />
            ))
          : data?.items.map((session) => (
              <Link
                key={session.id}
                href={`/chat/${session.id}`}
                className={`flex items-center justify-between rounded-md px-3 py-2 text-sm transition-colors group ${
                  activeSessionId === session.id
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MessageSquare className="h-3.5 w-3.5 shrink-0" />
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium">
                      {session.title ?? '새 대화'}
                    </p>
                    <p className="text-xs text-muted-foreground/70">
                      {formatDate(session.updatedAt)}
                    </p>
                  </div>
                </div>
                <button
                  onClick={(e) => handleDelete(e, session.id)}
                  className="shrink-0 opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </Link>
            ))}
      </nav>
    </aside>
  );
}
