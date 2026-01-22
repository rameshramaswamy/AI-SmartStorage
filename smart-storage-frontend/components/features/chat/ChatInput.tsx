import React, { useState, useRef, useEffect } from 'react';
import { Send, StopCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface Props {
  onSend: (text: string) => void;
  isLoading: boolean;
}

export const ChatInput: React.FC<Props> = ({ onSend, isLoading }) => {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || isLoading) return;
    onSend(input);
    setInput('');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  // Auto-resize
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'inherit';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [input]);

  return (
    <div className="border-t bg-white p-4">
      <div className="mx-auto max-w-3xl">
        <div className="relative flex items-end rounded-xl border bg-white p-2 shadow-sm focus-within:ring-2 focus-within:ring-primary">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about your documents..."
            className="max-h-48 w-full resize-none border-0 bg-transparent py-3 pl-2 pr-10 focus:ring-0"
            disabled={isLoading}
          />
          <div className="absolute bottom-2 right-2">
            <Button 
              size="icon" 
              onClick={() => handleSubmit()} 
              disabled={!input.trim() || isLoading}
              className="h-8 w-8 rounded-lg p-0"
            >
              {isLoading ? <StopCircle className="h-4 w-4 animate-pulse" /> : <Send className="h-4 w-4" />}
            </Button>
          </div>
        </div>
        <p className="mt-2 text-center text-xs text-gray-400">
          AI can make mistakes. Verify information from the source documents.
        </p>
      </div>
    </div>
  );
};