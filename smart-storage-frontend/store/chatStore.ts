import { create } from 'zustand';
import { supabase } from '@/lib/supabase'; // Or use api client for getting token
import { ChatState, Message } from '@/types/chat';

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  isLoading: false,
  streamingId: null,

  clearChat: () => set({ messages: [] }),

  sendMessage: async (projectId: string, content: string) => {
    const { messages } = get();
    
    // 1. Add User Message immediately
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: Date.now(),
    };

    set({ 
      messages: [...messages, userMsg], 
      isLoading: true 
    });

    try {
      // 2. Prepare for Assistant Response
      const assistantMsgId = (Date.now() + 1).toString();
      const initialAssistantMsg: Message = {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        timestamp: Date.now(),
      };

      set((state) => ({
        messages: [...state.messages, initialAssistantMsg],
        streamingId: assistantMsgId
      }));

      // 3. Initiate Stream (Using fetch for POST + Stream support)
      // We need the raw token to pass in Authorization header manually for fetch
      const { data: { session } } = await supabase.auth.getSession();
      const token = session?.access_token;

      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/chats/${projectId}/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ query: content }),
      });

      if (!response.ok) throw new Error("Network response was not ok");
      if (!response.body) throw new Error("No response body");

      // 4. Read the Stream
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let done = false;
      let buffer = "";

      while (!done) {
        const { value, done: doneReading } = await reader.read();
        done = doneReading;
        const chunkValue = decoder.decode(value, { stream: true });
        
        // Handle Sources Header Protocol
        // Format: "__SOURCES__:['file.pdf']\n"
        let textToAppend = chunkValue;
        
        if (textToAppend.includes("__SOURCES__:")) {
          const parts = textToAppend.split("\n");
          for (const part of parts) {
            if (part.startsWith("__SOURCES__:")) {
              // Parse Sources
              try {
                // Remove prefix using simple string slice or regex
                const rawSources = part.replace("__SOURCES__:", "").replace(/'/g, '"');
                const sources = JSON.parse(rawSources);
                
                // Update Message with Sources
                set((state) => ({
                  messages: state.messages.map(m => 
                    m.id === assistantMsgId ? { ...m, sources } : m
                  )
                }));
              } catch (e) {
                console.warn("Failed to parse sources header", e);
              }
              // Don't append this line to content
              continue; 
            }
            // Append normal tokens
            buffer += part;
          }
          textToAppend = ""; // Handled via buffer logic above roughly, strictly needs buffer management
        } else {
          buffer += textToAppend;
        }

        // Update Store with new Content
        // (In real app, clean up the buffer logic to be robust against split chunks)
        // For MVP: simple append
        set((state) => ({
          messages: state.messages.map(m => 
            m.id === assistantMsgId 
            ? { ...m, content: m.content + textToAppend.replace(/__SOURCES__:.*?\n/, "") } 
            : m
          )
        }));
      }

    } catch (error) {
      console.error("Stream failed", error);
      set((state) => ({
        messages: [...state.messages, {
          id: Date.now().toString(),
          role: 'system',
          content: "Error: Failed to connect to AI service.",
          timestamp: Date.now()
        }]
      }));
    } finally {
      set({ isLoading: false, streamingId: null });
    }
  },
}));