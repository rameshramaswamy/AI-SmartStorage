"use client";
import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { Plus, Folder } from 'lucide-react';
import { useProjectStore } from '@/store/projectStore';
import { Button } from '@/components/ui/Button';
import { CreateProjectModal } from '@/components/features/projects/CreateProjectModal';

export default function DashboardPage() {
  const { projects, fetchProjects, isLoading } = useProjectStore();
  const [isModalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Projects</h1>
          <p className="text-muted-foreground">Manage your knowledge vaults</p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="mr-2 h-4 w-4" /> New Project
        </Button>
      </div>

      {isLoading && projects.length === 0 ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-32 animate-pulse rounded-lg bg-gray-200" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {projects.map((project) => (
            <Link 
              key={project.id} 
              href={`/projects/${project.id}`}
              className="group relative flex flex-col justify-between overflow-hidden rounded-xl border bg-white p-6 transition-all hover:border-primary hover:shadow-md"
            >
              <div className="space-y-2">
                <div className="flex items-center space-x-2">
                  <div className="rounded-lg bg-blue-50 p-2 text-primary">
                    <Folder className="h-5 w-5" />
                  </div>
                  <h3 className="font-semibold text-gray-900 group-hover:text-primary">
                    {project.name}
                  </h3>
                </div>
                <p className="line-clamp-2 text-sm text-gray-500">
                  {project.description || "No description provided."}
                </p>
              </div>
              <div className="mt-4 flex items-center justify-between text-xs text-gray-400">
                <span>{new Date(project.created_at).toLocaleDateString()}</span>
                {project.is_private && <span>Private Vault</span>}
              </div>
            </Link>
          ))}
          
          {projects.length === 0 && (
            <div className="col-span-full flex h-64 flex-col items-center justify-center rounded-lg border border-dashed bg-gray-50">
              <p className="text-gray-500">No projects yet. Create one to get started.</p>
            </div>
          )}
        </div>
      )}

      <CreateProjectModal 
        isOpen={isModalOpen} 
        onClose={() => setModalOpen(false)} 
      />
    </div>
  );
}