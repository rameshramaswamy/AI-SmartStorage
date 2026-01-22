"use client";
import React from 'react';
import { FileText, CheckCircle2, Clock, AlertCircle } from 'lucide-react';
import { useFileStore } from '@/store/fileStore';
import { clsx } from 'clsx';
import { FileDocument } from '@/types';

const StatusBadge = ({ status }: { status: FileDocument['status'] }) => {
  const styles = {
    queued: "bg-gray-100 text-gray-600",
    processing: "bg-yellow-100 text-yellow-700 animate-pulse",
    finished: "bg-green-100 text-green-700",
    failed: "bg-red-100 text-red-700",
  };

  const icons = {
    queued: Clock,
    processing: Clock,
    finished: CheckCircle2,
    failed: AlertCircle,
  };

  const Icon = icons[status];

  return (
    <span className={clsx("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", styles[status])}>
      <Icon className="mr-1 h-3 w-3" />
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  );
};

export const FileList = () => {
  const { files, isLoading } = useFileStore();

  if (isLoading && files.length === 0) {
    return <div className="py-8 text-center text-gray-500">Loading files...</div>;
  }

  if (files.length === 0) {
    return null;
  }

  return (
    <div className="overflow-hidden rounded-lg border bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">Name</th>
            <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">Status</th>
            <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">Size</th>
            <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">Uploaded</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200 bg-white">
          {files.map((file) => (
            <tr key={file.id} className="hover:bg-gray-50">
              <td className="whitespace-nowrap px-6 py-4">
                <div className="flex items-center">
                  <FileText className="mr-3 h-5 w-5 text-gray-400" />
                  <span className="text-sm font-medium text-gray-900">{file.filename}</span>
                </div>
              </td>
              <td className="whitespace-nowrap px-6 py-4">
                <StatusBadge status={file.status} />
              </td>
              <td className="whitespace-nowrap px-6 py-4 text-sm text-gray-500">
                {(parseInt(file.file_size) / 1024 / 1024).toFixed(2)} MB
              </td>
              <td className="whitespace-nowrap px-6 py-4 text-sm text-gray-500">
                {new Date(file.created_at).toLocaleDateString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};