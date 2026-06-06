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

// ============================================================
// Policy Types
// ============================================================

export interface PolicyProfile {
  policy_id: string;
  document_id: string;
  policy_title: string;
  short_title?: string;
  document_number?: string;
  document_type: string;
  legal_level: string;
  validity_status: string;
  policy_orientation: string;
  policy_intensity_score?: number;
  primary_issuer_id?: string;
  publish_date?: string;
  issue_date?: string;
  effective_date?: string;
  expiry_date?: string;
  is_jointly_issued: boolean;
  is_draft: boolean;
  is_sample: boolean;
  manual_review_status: string;
  source_id?: string;
  created_at: string;
  updated_at?: string;
}

export interface PolicyDetail extends PolicyProfile {
  issuers: PolicyIssuerLink[];
  classifications: PolicyClassification[];
  relations: PolicyRelation[];
  intensity?: PolicyIntensity;
  attachments: PolicyAttachment[];
  document_title?: string;
  source_url?: string;
}

export interface PolicyIssuerLink {
  issuer_id: string;
  role: string;
  confidence: number;
  extraction_method: string;
  verified: boolean;
  canonical_name?: string;
  short_name?: string;
}

export interface PolicyClassification {
  classification_id: string;
  classification_type: string;
  classification_code: string;
  classification_label: string;
  confidence: number;
  score: number;
  extraction_method: string;
  verified: boolean;
}

export interface PolicyRelation {
  relation_id: string;
  source_policy_id: string;
  target_policy_id?: string;
  relation_type: string;
  confidence: number;
  verified: boolean;
  referenced_title?: string;
  resolution_status: string;
}

export interface PolicyIntensity {
  score: number;
  score_version: string;
  feature_values_json?: Record<string, any>;
  explanation_json?: Record<string, any>;
}

export interface PolicyAttachment {
  attachment_id: string;
  file_name?: string;
  mime_type?: string;
  file_size?: number;
  attachment_type: string;
  processing_status: string;
  source_url?: string;
}

export interface PolicyTimelineEvent {
  event_id: string;
  event_type: string;
  event_date: string;
  policy_id: string;
  title: string;
  issuer_names: string[];
  topics: string[];
  industries: string[];
}

export interface SyncRun {
  sync_run_id: string;
  source_id: string;
  adapter_name: string;
  status: string;
  discovered_count: number;
  created_count: number;
  updated_count: number;
  failed_count: number;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
}

export interface AdapterInfo {
  adapter_name: string;
  display_name: string;
  version: string;
  enabled: boolean;
  supports_incremental_sync: boolean;
  supports_attachments: boolean;
}
