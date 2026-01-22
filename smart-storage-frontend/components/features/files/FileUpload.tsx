"use client";
import React, { useCallback } from 'react';
import { UploadCloud, File as FileIcon, Loader2 } from 'lucide-react';
import { useFileStore } from '@/store/fileStore';
import { clsx } from 'clsx';

interface Props {
  projectId: string;
}

export const FileUpload: React.FC<Props> = ({ projectId }) => {
  const uploadFile = useFileStore((state) => state.uploadFile);
  const uploadingFiles = useFileStore((state) => state.uploadingFiles);
  const [isDragging, setIsDragging] = React.useState(false);

  const onDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const files = Array.from(e.dataTransfer.files);
    for (const file of files) {
      if (file.type === 'application/pdf' || file.type.startsWith('image/')) {
        await uploadFile(projectId, file);
      } else {
        alert(`Skipped ${file.name}: Only PDF and Images allowed.`);
      }
    }
  }, [projectId, uploadFile]);

  const onFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      for (const file of files) {
        await uploadFile(projectId, file);
      }
    }
  };

  const uploadKeys = Object.keys(uploadingFiles);

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        className={clsx(
          "relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-10 transition-colors",
          isDragging ? "border-primary bg-blue-50" : "border-gray-300 bg-white hover:bg-gray-50"
        )}
      >
        <UploadCloud className={clsx("h-10 w-10 mb-4", isDragging ? "text-primary" : "text-gray-400")} />
        <h3 className="text-sm font-medium text-gray-900">
          Drag & Drop files here or
          <label className="ml-1 cursor-pointer text-primary hover:underline">
            browse
            <input type="file" multiple className="hidden" onChange={onFileSelect} accept=".pdf,.png,.jpg,.jpeg" />
          </label>
        </h3>
        <p className="mt-1 text-xs text-gray-500">PDF, PNG, JPG up to 50MB</p>
      </div>

      {/* Progress Indicators */}
      {uploadKeys.length > 0 && (
        <div className="space-y-2">
          {uploadKeys.map((fileName) => (
            <div key={fileName} className="flex items-center justify-between rounded-md border bg-white p-3 text-sm">
              <div className="flex items-center space-x-3">
                <FileIcon className="h-4 w-4 text-blue-500" />
                <span className="truncate max-w-[200px]">{fileName}</span>
              </div>
              <div className="flex items-center space-x-3">
                <div className="h-2 w-24 rounded-full bg-gray-100">
                  <div 
                    className="h-2 rounded-full bg-primary transition-all duration-300" 
                    style={{ width: `${uploadingFiles[fileName]}%` }}
                  />
                </div>
                <span className="text-xs text-gray-500">{uploadingFiles[fileName]}%</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};