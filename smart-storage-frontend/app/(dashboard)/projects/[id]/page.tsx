"use client";
import React, { useEffect } from 'react';
import { useParams } from 'next/navigation';
import { useFileStore } from '@/store/fileStore';
import { FileUpload } from '@/components/features/files/FileUpload';
import { FileList } from '@/components/features/files/FileList';
import Link from 'next/link';
import { ArrowLeft, MessageSquare } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export default function ProjectDetailPage() {
  const params = useParams();
  const projectId = params.id as string;
  const { fetchFiles, pollFileStatus } = useFileStore();

  useEffect(() => {
    fetchFiles(projectId);
    // Start polling for status updates
    const cleanup = pollFileStatus(projectId);
    return cleanup;
  }, [projectId, fetchFiles, pollFileStatus]);

  return (
    <div className="flex h-full flex-col space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link href="/dashboard" className="rounded-full p-2 hover:bg-gray-100">
            <ArrowLeft className="h-5 w-5 text-gray-600" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Project Vault</h1>
            <p className="text-sm text-muted-foreground">ID: {projectId}</p>
          </div>
        </div>
        
        {/* Chat Toggle Button (For future iteration) */}
        <Link href={`/projects/${projectId}/chat`}>
           <Button variant="secondary">
             <MessageSquare className="mr-2 h-4 w-4" />
             Open Chat
           </Button>
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left Column: File Management */}
        <div className="space-y-6 lg:col-span-3">
          <FileUpload projectId={projectId} />
          <FileList />
        </div>
      </div>
    </div>
  );
}