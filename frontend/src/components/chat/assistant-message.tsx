import type { ChatMessage } from '@/types/api';
import { formatDate } from '@/lib/utils';
import ReactMarkdown from 'react-markdown';
import { SourceCitations } from './source-citations';
import { Bot } from 'lucide-react';

interface AssistantMessageProps {
  message: ChatMessage;
}

export function AssistantMessage({ message }: AssistantMessageProps) {
  return (
    <div className="flex gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
        <Bot className="h-4 w-4" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="rounded-2xl rounded-tl-sm bg-muted px-4 py-3">
          <article className="prose prose-sm max-w-none dark:prose-invert">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </article>
        </div>

        {message.agentContext && (
          <div className="mt-2">
            <SourceCitations
              sources={message.agentContext.sources}
              agents={message.agentContext.agentsInvoked}
              confidence={message.agentContext.confidence}
            />
          </div>
        )}

        <p className="mt-1 text-xs text-muted-foreground">
          {formatDate(message.createdAt)}
        </p>
      </div>
    </div>
  );
}
