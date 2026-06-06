// ============================================================
// Common Types
// ============================================================

export interface PaginationParams {
  page?: number;
  page_size?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ============================================================
// Health & Dashboard
// ============================================================

export interface HealthResponse {
  status: string;
  version: string;
}

export interface DashboardSummary {
  total_documents: number;
  total_sources: number;
  total_entities: number;
  total_evidence: number;
  recent_documents: DocumentResponse[];
  recent_jobs: IngestionJobResponse[];
  documents_by_type: Record<string, number>;
  documents_by_status: Record<string, number>;
}

// ============================================================
// Source Types
// ============================================================

export type SourceType = 'rss' | 'web' | 'api' | 'file' | 'manual';
export type AccessPolicy = 'public' | 'private' | 'restricted';

export interface SourceCreate {
  name: string;
  type: SourceType;
  url?: string;
  config?: Record<string, unknown>;
  access_policy?: AccessPolicy;
  description?: string;
}

export interface SourceResponse {
  id: string;
  name: string;
  type: SourceType;
  url: string | null;
  config: Record<string, unknown> | null;
  access_policy: AccessPolicy;
  description: string | null;
  status: string;
  last_synced_at: string | null;
  document_count: number;
  created_at: string;
  updated_at: string;
}

export interface SourceTestResult {
  success: boolean;
  message: string;
  document_count?: number;
}

// ============================================================
// Document Types
// ============================================================

export type DocumentType =
  | 'policy' | 'regulation' | 'annual_report'
  | 'company_announcement' | 'prospectus'
  | 'academic_paper' | 'news' | 'research_report'
  | 'meeting_minutes' | 'webpage' | 'dataset'
  | 'user_note' | 'other';

export type DocumentStatus = 'pending' | 'processing' | 'parsed' | 'failed';

export interface DocumentResponse {
  id: string;
  title: string;
  source_id: string | null;
  source_name: string | null;
  document_type: DocumentType;
  access_policy: AccessPolicy;
  status: DocumentStatus;
  file_url: string | null;
  file_size: number | null;
  content_hash: string | null;
  language: string | null;
  published_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentVersionResponse {
  id: string;
  document_id: string;
  version: number;
  content_hash: string;
  file_url: string | null;
  change_summary: string | null;
  created_at: string;
}

export interface DocumentSectionResponse {
  id: string;
  document_id: string;
  parent_section_id: string | null;
  title: string;
  section_type: string;
  content: string;
  order: number;
  page_number: number | null;
}

export interface DocumentChunkResponse {
  id: string;
  document_id: string;
  section_id: string | null;
  content: string;
  chunk_index: number;
  token_count: number;
  embedding_id: string | null;
}

export interface DocumentDetailResponse extends DocumentResponse {
  versions: DocumentVersionResponse[];
  sections: DocumentSectionResponse[];
  entities: EntityMentionResponse[];
}

// ============================================================
// Ingestion Types
// ============================================================

export type JobStatus = 'pending' | 'running' | 'completed' | 'failed';

export interface FileUploadResponse {
  document_id: string;
  job_id: string;
  message: string;
}

export interface UrlImportRequest {
  url: string;
  document_type?: DocumentType;
  access_policy?: AccessPolicy;
  source_id?: string;
  metadata?: Record<string, string>;
}

export interface IngestionJobResponse {
  id: string;
  job_type: string;
  status: JobStatus;
  document_id: string | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

// ============================================================
// Search Types
// ============================================================

export type SearchMode = 'semantic' | 'keyword' | 'hybrid';

export interface SearchRequest {
  query: string;
  mode?: SearchMode;
  document_types?: DocumentType[];
  source_ids?: string[];
  access_policies?: AccessPolicy[];
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}

export interface SearchResultItem {
  document_id: string;
  title: string;
  document_type: DocumentType;
  source_name: string | null;
  content: string;
  score: number;
  highlights: string[];
  published_date: string | null;
  access_policy: AccessPolicy;
}

export interface SearchResponse {
  results: SearchResultItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  query: string;
  mode: SearchMode;
}

// ============================================================
// Evidence Types
// ============================================================

export type EvidenceType = 'statistic' | 'trend' | 'comparison' | 'causal' | 'correlation' | 'fact';

export interface EvidenceCreate {
  document_id: string;
  section_id?: string;
  content: string;
  evidence_type: EvidenceType;
  confidence?: number;
  metadata?: Record<string, unknown>;
}

export interface EvidenceResponse {
  id: string;
  document_id: string;
  section_id: string | null;
  content: string;
  evidence_type: EvidenceType;
  confidence: number;
  metadata: Record<string, unknown> | null;
  entities: EntityResponse[];
  created_at: string;
  updated_at: string;
}

// ============================================================
// Entity Types
// ============================================================

export type EntityType = 'company' | 'person' | 'location' | 'product' | 'indicator' | 'policy' | 'event' | 'concept';

export interface EntityResponse {
  id: string;
  name: string;
  entity_type: EntityType;
  description: string | null;
  aliases: string[];
  metadata: Record<string, unknown> | null;
  document_count: number;
  mention_count: number;
  created_at: string;
  updated_at: string;
}

export interface EntityMentionResponse {
  id: string;
  entity_id: string;
  entity_name: string;
  entity_type: EntityType;
  document_id: string;
  document_title: string;
  section_id: string | null;
  context: string;
  confidence: number;
  start_offset: number;
  end_offset: number;
}
