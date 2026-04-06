import type { ChatMessage } from '@/types/api';
import { formatDate } from '@/lib/utils';

interface UserMessageProps {
  message: ChatMessage;
}

export function UserMessage({ message }: UserMessageProps) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[80%]">
        <div className="rounded-2xl rounded-tr-sm bg-primary px-4 py-3 text-primary-foreground">
          <p className="text-sm whitespace-pre-wrap">{message.content}</p>
        </div>
        <p className="mt-1 text-right text-xs text-muted-foreground">
          {formatDate(message.createdAt)}
        </p>
      </div>
    </div>
  );
}
