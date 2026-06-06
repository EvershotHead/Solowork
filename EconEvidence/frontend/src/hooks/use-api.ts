import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { api } from "@/lib/api"
import type {
  DashboardSummary,
  HealthResponse,
  SourceResponse,
  SourceCreate,
  SourceTestResult,
  DocumentResponse,
  DocumentDetailResponse,
  FileUploadResponse,
  UrlImportRequest,
  IngestionJobResponse,
  SearchRequest,
  SearchResponse,
  EvidenceResponse,
  EvidenceCreate,
  EntityResponse,
  EntityMentionResponse,
  PaginatedResponse,
} from "@/types"

// ============================================================
// Health
// ============================================================

export function useHealth() {
  return useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: () => api.health(),
    refetchInterval: 30000,
  })
}

// ============================================================
// Dashboard
// ============================================================

export function useDashboardSummary() {
  return useQuery<DashboardSummary>({
    queryKey: ["dashboard", "summary"],
    queryFn: () => api.dashboard.summary(),
  })
}

// ============================================================
// Sources
// ============================================================

export function useSources(params?: Record<string, string>) {
  return useQuery<PaginatedResponse<SourceResponse>>({
    queryKey: ["sources", params],
    queryFn: () => api.sources.list(params),
  })
}

export function useSource(id: string) {
  return useQuery<SourceResponse>({
    queryKey: ["sources", id],
    queryFn: () => api.sources.get(id),
    enabled: !!id,
  })
}

export function useCreateSource() {
  const queryClient = useQueryClient()
  return useMutation<SourceResponse, Error, SourceCreate>({
    mutationFn: (data) => api.sources.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources"] })
    },
  })
}

export function useUpdateSource() {
  const queryClient = useQueryClient()
  return useMutation<SourceResponse, Error, { id: string; data: Partial<SourceCreate> }>({
    mutationFn: ({ id, data }) => api.sources.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ["sources"] })
      queryClient.invalidateQueries({ queryKey: ["sources", id] })
    },
  })
}

export function useTestSource() {
  return useMutation<SourceTestResult, Error, string>({
    mutationFn: (id) => api.sources.test(id),
  })
}

// ============================================================
// Documents
// ============================================================

export function useDocuments(params?: Record<string, string>) {
  return useQuery<PaginatedResponse<DocumentResponse>>({
    queryKey: ["documents", params],
    queryFn: () => api.documents.list(params),
  })
}

export function useDocument(id: string) {
  return useQuery<DocumentDetailResponse>({
    queryKey: ["documents", id],
    queryFn: () => api.documents.get(id),
    enabled: !!id,
  })
}

export function useDocumentVersions(id: string) {
  return useQuery({
    queryKey: ["documents", id, "versions"],
    queryFn: () => api.documents.versions(id),
    enabled: !!id,
  })
}

export function useDocumentSections(id: string) {
  return useQuery({
    queryKey: ["documents", id, "sections"],
    queryFn: () => api.documents.sections(id),
    enabled: !!id,
  })
}

export function useDocumentChunks(id: string) {
  return useQuery({
    queryKey: ["documents", id, "chunks"],
    queryFn: () => api.documents.chunks(id),
    enabled: !!id,
  })
}

export function useDocumentEntities(id: string) {
  return useQuery<EntityMentionResponse[]>({
    queryKey: ["documents", id, "entities"],
    queryFn: () => api.documents.entities(id),
    enabled: !!id,
  })
}

export function useDeleteDocument() {
  const queryClient = useQueryClient()
  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.documents.delete(id)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
    },
  })
}

export function useReprocessDocument() {
  const queryClient = useQueryClient()
  return useMutation<void, Error, string>({
    mutationFn: async (id) => {
      await api.documents.reprocess(id)
    },
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      queryClient.invalidateQueries({ queryKey: ["documents", id] })
    },
  })
}

// ============================================================
// Ingestion
// ============================================================

export function useUploadFile() {
  const queryClient = useQueryClient()
  return useMutation<FileUploadResponse, Error, { file: File; data: Record<string, string> }>({
    mutationFn: ({ file, data }) => api.ingestion.uploadFile(file, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      queryClient.invalidateQueries({ queryKey: ["ingestion", "jobs"] })
    },
  })
}

export function useImportUrl() {
  const queryClient = useQueryClient()
  return useMutation<FileUploadResponse, Error, UrlImportRequest>({
    mutationFn: (data) => api.ingestion.importUrl(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      queryClient.invalidateQueries({ queryKey: ["ingestion", "jobs"] })
    },
  })
}

export function useImportSamples() {
  const queryClient = useQueryClient()
  return useMutation<any, Error, any>({
    mutationFn: (data) => api.ingestion.importSamples(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] })
      queryClient.invalidateQueries({ queryKey: ["ingestion", "jobs"] })
    },
  })
}

export function useIngestionJobs(params?: Record<string, string>) {
  return useQuery<PaginatedResponse<IngestionJobResponse>>({
    queryKey: ["ingestion", "jobs", params],
    queryFn: () => api.ingestion.listJobs(params),
    refetchInterval: 5000,
  })
}

export function useIngestionJob(id: string) {
  return useQuery<IngestionJobResponse>({
    queryKey: ["ingestion", "jobs", id],
    queryFn: () => api.ingestion.getJob(id),
    enabled: !!id,
    refetchInterval: 3000,
  })
}

// ============================================================
// Search
// ============================================================

export function useSearch(data: SearchRequest | null) {
  return useQuery<SearchResponse>({
    queryKey: ["search", data],
    queryFn: () => api.search.query(data!),
    enabled: !!data && !!data.query,
  })
}

export function useSearchSuggestions(q: string) {
  return useQuery({
    queryKey: ["search", "suggestions", q],
    queryFn: () => api.search.suggestions(q),
    enabled: q.length >= 2,
  })
}

// ============================================================
// Evidence
// ============================================================

export function useEvidence(id: string) {
  return useQuery<EvidenceResponse>({
    queryKey: ["evidence", id],
    queryFn: () => api.evidence.get(id),
    enabled: !!id,
  })
}

export function useCreateEvidence() {
  const queryClient = useQueryClient()
  return useMutation<EvidenceResponse, Error, EvidenceCreate>({
    mutationFn: (data) => api.evidence.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evidence"] })
    },
  })
}

export function useUpdateEvidence() {
  const queryClient = useQueryClient()
  return useMutation<EvidenceResponse, Error, { id: string; data: Partial<EvidenceCreate> }>({
    mutationFn: ({ id, data }) => api.evidence.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ["evidence", id] })
    },
  })
}

// ============================================================
// Entities
// ============================================================

export function useEntities(params?: Record<string, string>) {
  return useQuery<PaginatedResponse<EntityResponse>>({
    queryKey: ["entities", params],
    queryFn: () => api.entities.list(params),
  })
}

export function useEntity(id: string) {
  return useQuery<EntityResponse>({
    queryKey: ["entities", id],
    queryFn: () => api.entities.get(id),
    enabled: !!id,
  })
}

export function useEntityMentions(id: string) {
  return useQuery<EntityMentionResponse[]>({
    queryKey: ["entities", id, "mentions"],
    queryFn: () => api.entities.mentions(id),
    enabled: !!id,
  })
}
