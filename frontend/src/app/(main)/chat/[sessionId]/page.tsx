import { ChatSidebar } from '@/components/chat/chat-sidebar';
import { ChatMessages } from '@/components/chat/chat-messages';
import { ChatInput } from '@/components/chat/chat-input';

export default async function ChatSessionPage({
  params,
}: {
  params: Promise<{ sessionId: string }>;
}) {
  const { sessionId } = await params;

  return (
    <div className="flex h-full gap-0 -m-6">
      <ChatSidebar activeSessionId={sessionId} />
      <div className="flex flex-1 flex-col overflow-hidden">
        <ChatMessages sessionId={sessionId} />
        <div className="border-t p-4">
          <ChatInput sessionId={sessionId} />
        </div>
      </div>
    </div>
  );
}
