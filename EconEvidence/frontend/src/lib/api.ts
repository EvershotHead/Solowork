const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function apiFetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: { message: response.statusText } }));
    throw new Error(error.error?.message || 'API request failed');
  }
  return response.json();
}

// Typed API functions for each endpoint
export const api = {
  // Health
  health: () => apiFetch<{ status: string; version: string }>('/health'),

  // Dashboard
  dashboard: {
    summary: () => apiFetch<any>('/dashboard/summary'),
  },

  // Sources
  sources: {
    list: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/sources${query}`);
    },
    get: (id: string) => apiFetch<any>(`/sources/${id}`),
    create: (data: any) => apiFetch<any>('/sources', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: string, data: any) => apiFetch<any>(`/sources/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    test: (id: string) => apiFetch<any>(`/sources/${id}/test`, { method: 'POST' }),
  },

  // Documents
  documents: {
    list: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/documents${query}`);
    },
    get: (id: string) => apiFetch<any>(`/documents/${id}`),
    versions: (id: string) => apiFetch<any>(`/documents/${id}/versions`),
    sections: (id: string) => apiFetch<any>(`/documents/${id}/sections`),
    chunks: (id: string) => apiFetch<any>(`/documents/${id}/chunks`),
    entities: (id: string) => apiFetch<any>(`/documents/${id}/entities`),
    delete: (id: string) => apiFetch<any>(`/documents/${id}`, { method: 'DELETE' }),
    reprocess: (id: string) => apiFetch<any>(`/documents/${id}/reprocess`, { method: 'POST' }),
  },

  // Ingestion
  ingestion: {
    uploadFile: async (file: File, data: Record<string, string>) => {
      const formData = new FormData();
      formData.append('file', file);
      Object.entries(data).forEach(([key, value]) => {
        if (value) formData.append(key, value);
      });
      const response = await fetch(`${API_BASE_URL}/ingestion/files`, {
        method: 'POST',
        body: formData,
      });
      if (!response.ok) throw new Error('Upload failed');
      return response.json();
    },
    importUrl: (data: any) => apiFetch<any>('/ingestion/url', { method: 'POST', body: JSON.stringify(data) }),
    importSamples: (data: any) => apiFetch<any>('/ingestion/samples', { method: 'POST', body: JSON.stringify(data) }),
    listJobs: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/ingestion/jobs${query}`);
    },
    getJob: (id: string) => apiFetch<any>(`/ingestion/jobs/${id}`),
  },

  // Search
  search: {
    query: (data: any) => apiFetch<any>('/search', { method: 'POST', body: JSON.stringify(data) }),
    suggestions: (q: string) => apiFetch<any>(`/search/suggestions?q=${encodeURIComponent(q)}`),
  },

  // Evidence
  evidence: {
    get: (id: string) => apiFetch<any>(`/evidence/${id}`),
    create: (data: any) => apiFetch<any>('/evidence', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: string, data: any) => apiFetch<any>(`/evidence/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  },

  // Entities
  entities: {
    list: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/entities${query}`);
    },
    get: (id: string) => apiFetch<any>(`/entities/${id}`),
    mentions: (id: string) => apiFetch<any>(`/entities/${id}/mentions`),
  },

  // Policy
  policy: {
    dashboard: () => apiFetch<any>('/policies/dashboard'),
    list: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/policies${query}`);
    },
    get: (id: string) => apiFetch<any>(`/policies/${id}`),
    extract: (id: string, data: any) => apiFetch<any>(`/policies/${id}/extract`, { method: 'POST', body: JSON.stringify(data) }),
    review: (id: string, data: any) => apiFetch<any>(`/policies/${id}/review`, { method: 'PATCH', body: JSON.stringify(data) }),
    timeline: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/policies/timeline${query}`);
    },
    compare: (data: any) => apiFetch<any>('/policies/compare', { method: 'POST', body: JSON.stringify(data) }),
    export: (data: any) => apiFetch<any>('/policies/export', { method: 'POST', body: JSON.stringify(data) }),
    taxonomies: (type?: string) => apiFetch<any>(type ? `/policies/taxonomies/${type}` : '/policies/taxonomies'),
  },
  policySources: {
    adapters: () => apiFetch<any>('/policy-sources/adapters'),
    testAdapter: (name: string) => apiFetch<any>(`/policy-sources/adapters/${name}/test`, { method: 'POST' }),
    sync: (sourceId: string, data: any) => apiFetch<any>(`/policy-sources/${sourceId}/sync`, { method: 'POST', body: JSON.stringify(data) }),
  },
  policySync: {
    runs: (params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/policy-sync/runs${query}`);
    },
    getRun: (id: string) => apiFetch<any>(`/policy-sync/runs/${id}`),
    runItems: (id: string, params?: Record<string, string>) => {
      const query = params ? '?' + new URLSearchParams(params).toString() : '';
      return apiFetch<any>(`/policy-sync/runs/${id}/items${query}`);
    },
  },
};
