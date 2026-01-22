import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, User, FileText } from 'lucide-react';
import { clsx } from 'clsx';
import { Message } from '@/types/chat';

export const MessageBubble: React.FC<{ message: Message }> = ({ message }) => {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  if (isSystem) {
    return (
      <div className="flex justify-center py-4">
        <span className="rounded-full bg-red-100 px-3 py-1 text-xs text-red-600">
          {message.content}
        </span>
      </div>
    );
  }

  return (
    <div className={clsx("flex w-full gap-4 p-6", isUser ? "bg-white" : "bg-gray-50")}>
      <div className="flex-shrink-0">
        <div className={clsx(
          "flex h-8 w-8 items-center justify-center rounded-md",
          isUser ? "bg-gray-200" : "bg-primary"
        )}>
          {isUser ? <User className="h-5 w-5 text-gray-500" /> : <Bot className="h-5 w-5 text-white" />}
        </div>
      </div>

      <div className="flex-1 space-y-2 overflow-hidden">
        <div className="prose prose-sm max-w-none dark:prose-invert">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content || (message.sources ? "" : "Thinking...")}
          </ReactMarkdown>
        </div>

        {/* Citations / Sources */}
        {message.sources && message.sources.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {message.sources.map((source, idx) => (
              <span key={idx} className="inline-flex items-center rounded-md bg-blue-50 px-2 py-1 text-xs font-medium text-blue-700 ring-1 ring-inset ring-blue-700/10">
                <FileText className="mr-1 h-3 w-3" />
                {source}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};