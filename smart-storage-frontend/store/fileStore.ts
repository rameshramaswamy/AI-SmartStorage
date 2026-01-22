import { create } from 'zustand';
import axios from 'axios';
import { api } from '@/lib/api';
import { FileDocument, UploadResponse } from '@/types';

interface FileState {
  files: FileDocument[];
  isLoading: boolean;
  uploadingFiles: Record<string, number>; // Map file name to progress %

  fetchFiles: (projectId: string) => Promise<void>;
  uploadFile: (projectId: string, file: File) => Promise<void>;
  pollFileStatus: (projectId: string) => void;
}

export const useFileStore = create<FileState>((set, get) => ({
  files: [],
  isLoading: false,
  uploadingFiles: {},

  fetchFiles: async (projectId: string) => {
    set({ isLoading: true });
    try {
      // Assuming backend has GET /files?project_id=... or /projects/{id}/files
      // Let's assume we implemented: GET /api/v1/projects/{id}/files in backend
      // Or filter list: GET /api/v1/files?project_id={id}
      const response = await api.get<FileDocument[]>(`/files`, {
        params: { project_id: projectId }
      });
      set({ files: response.data, isLoading: false });
    } catch (error) {
      console.error("Fetch failed", error);
      set({ isLoading: false });
    }
  },

  uploadFile: async (projectId: string, file: File) => {
    // 1. Request Presigned URL
    const startId = file.name;
    set((state) => ({ 
      uploadingFiles: { ...state.uploadingFiles, [startId]: 0 } 
    }));

    try {
      const { data: presigned } = await api.post<UploadResponse>('/files/upload-url', {
        filename: file.name,
        mime_type: file.type,
        file_size: file.size.toString(),
        project_id: projectId,
      });

      // 2. Upload to MinIO (Direct PUT)
      await axios.put(presigned.upload_url, file, {
        headers: { 'Content-Type': file.type },
        onUploadProgress: (progressEvent) => {
          const percent = Math.round((progressEvent.loaded * 100) / (progressEvent.total || file.size));
          set((state) => ({
            uploadingFiles: { ...state.uploadingFiles, [startId]: percent }
          }));
        },
      });

      // 3. Trigger Processing (The "Handshake")
      await api.post(`/files/${presigned.file_id}/process`);

      // 4. Update UI (Optimistic or Refresh)
      set((state) => {
        const newFileMap = { ...state.uploadingFiles };
        delete newFileMap[startId];
        return { uploadingFiles: newFileMap };
      });
      
      // Refresh list to see the new "Queued" file
      get().fetchFiles(projectId);

    } catch (error) {
      console.error("Upload failed", error);
      set((state) => {
        const newFileMap = { ...state.uploadingFiles };
        delete newFileMap[startId]; // Remove progress bar on fail
        return { uploadingFiles: newFileMap };
      });
      alert("Upload failed. Check console.");
    }
  },

  pollFileStatus: (projectId: string) => {
    // Simple polling mechanism (Refresh every 5s if files are processing)
    // In production, we'd use WebSockets
    const interval = setInterval(async () => {
      const { files, fetchFiles } = get();
      const hasProcessing = files.some(f => f.status === 'queued' || f.status === 'processing');
      
      if (hasProcessing) {
        await fetchFiles(projectId);
      }
    }, 5000);

    // Return cleanup function (not used directly in Zustand but useful for React useEffect)
    return () => clearInterval(interval);
  }
}));