export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: string[]; // List of filenames
  timestamp: number;
}

export interface ChatState {
  messages: Message[];
  isLoading: boolean;
  streamingId: string | null; // ID of message currently streaming
  
  sendMessage: (projectId: string, content: string) => Promise<void>;
  clearChat: () => void;
}