export interface User {
  id: string;
  email: string;
  role: string;
}

export interface Project {
  id: string;
  name: string;
  description?: string;
  is_private: boolean;
  owner_id: string;
  created_at: string;
}

export interface CreateProjectDTO {
  name: string;
  description?: string;
  is_private: boolean;
}

export type FileStatus = 'queued' | 'processing' | 'finished' | 'failed';

export interface FileDocument {
  id: string;
  filename: string;
  s3_key: string;
  mime_type: string;
  file_size: string;
  status: FileStatus;
  meta_data?: {
    page_count?: number;
    ocr_confidence?: number;
  };
  created_at: string;
}

export interface UploadResponse {
  upload_url: string;
  file_id: string;
  s3_key: string;
}