import { ChatSidebar } from '@/components/chat/chat-sidebar';
import { ChatMessages } from '@/components/chat/chat-messages';
import { ChatInput } from '@/components/chat/chat-input';

export default function ChatPage() {
  return (
    <div className="flex h-full gap-0 -m-6">
      <ChatSidebar activeSessionId={null} />
      <div className="flex flex-1 flex-col">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center space-y-3">
            <h2 className="text-xl font-semibold">AI 주식 분석 채팅</h2>
            <p className="text-muted-foreground text-sm max-w-sm">
              한국 주식에 대해 질문하세요. AI가 재무 데이터, 뉴스, 증권사 리포트를 분석해 답변합니다.
            </p>
          </div>
        </div>
        <div className="border-t p-4">
          <ChatInput sessionId={null} />
        </div>
      </div>
    </div>
  );
}
