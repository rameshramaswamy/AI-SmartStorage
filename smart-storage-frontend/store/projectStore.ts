import { create } from 'zustand';
import { api } from '@/lib/api';
import { Project, CreateProjectDTO } from '@/types';

interface ProjectState {
  projects: Project[];
  isLoading: boolean;
  error: string | null;
  
  fetchProjects: () => Promise<void>;
  createProject: (data: CreateProjectDTO) => Promise<void>;
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  projects: [],
  isLoading: false,
  error: null,

  fetchProjects: async () => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.get<Project[]>('/projects/');
      set({ projects: response.data, isLoading: false });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to fetch projects', 
        isLoading: false 
      });
    }
  },

  createProject: async (data: CreateProjectDTO) => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.post<Project>('/projects/', data);
      // Optimistic update or refetch
      const currentProjects = get().projects;
      set({ 
        projects: [response.data, ...currentProjects], 
        isLoading: false 
      });
    } catch (error: any) {
      set({ 
        error: error.response?.data?.detail || 'Failed to create project', 
        isLoading: false 
      });
      throw error; // Re-throw so UI can handle success/fail actions (like closing modal)
    }
  },
}));