"use client";
import React, { useEffect, useRef } from 'react';
import { useParams } from 'next/navigation';
import { useChatStore } from '@/store/chatStore';
import { MessageBubble } from '@/components/features/chat/MessageBubble';
import { ChatInput } from '@/components/features/chat/ChatInput';
import { ArrowLeft } from 'lucide-react';
import Link from 'next/link';

export default function ChatPage() {
  const params = useParams();
  const projectId = params.id as string;
  const { messages, sendMessage, isLoading, clearChat } = useChatStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  // Clear chat when entering new project
  useEffect(() => {
    clearChat();
  }, [projectId, clearChat]);

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="flex h-full flex-col bg-white">
      {/* Header */}
      <div className="flex h-16 items-center border-b px-6">
        <Link href={`/projects/${projectId}`} className="mr-4 rounded-full p-2 hover:bg-gray-100">
          <ArrowLeft className="h-5 w-5 text-gray-600" />
        </Link>
        <div>
          <h1 className="text-lg font-semibold">AI Assistant</h1>
          <p className="text-xs text-gray-500">RAG Enabled • {projectId}</p>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center space-y-4 p-8 text-center text-gray-500">
            <div className="rounded-full bg-blue-50 p-4">
              <span className="text-2xl">👋</span>
            </div>
            <h3 className="text-lg font-medium text-gray-900">How can I help you today?</h3>
            <p className="max-w-sm text-sm">
              I can analyze the documents in this vault. Try asking about specific contracts, dates, or summaries.
            </p>
          </div>
        ) : (
          <div className="flex flex-col pb-4">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input Area */}
      <ChatInput 
        onSend={(text) => sendMessage(projectId, text)} 
        isLoading={isLoading} 
      />
    </div>
  );
}