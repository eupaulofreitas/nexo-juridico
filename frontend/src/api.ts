export type Case = {
  id: string; title: string; practice_area: string; client_name: string | null;
  process_number: string | null; created_at: string; updated_at: string
}
export type Message = {
  id: string; conversation_id: string; role: 'user' | 'assistant';
  content: string; created_at: string; tools_used: string[]
}
export type Decision = {
  source: string; official: boolean; official_identifier: string | null; official_url: string | null; retrieved_at: string;
  process_number: string | null; case_class: string | null; court: string | null;
  chamber: string | null; rapporteur: string | null; judgment_date: string | null;
  publication_date: string | null; decision_type: string | null; summary: string | null;
  full_text_url: string | null; process_url: string | null; original_query: string; executed_query: string
  export_id: string | null
}
export type Coverage = {
  requested_court_bodies: string[]; available_court_bodies: string[];
  consulted_court_bodies: string[]; requested_date_from: string | null;
  requested_date_to: string | null; requested_months: string[]; consulted_months: string[];
  processed_resources: number; planned_resources: number; skipped_counts: Record<string, number>;
  undated_matches: number; transferred_bytes: number; elapsed_seconds: number
}
export type SourceStatus = { source: string; status: string; message: string | null; coverage?: Coverage | null }
export type SearchResult = { decisions: Decision[]; sources: SourceStatus[] }
export type Capabilities = { sources: string[]; source_details?: Record<string, string>; process_queries?: Record<string, string>; advisor: string; persistent_jurisprudence: boolean }
export type ProcessMovement = { date: string | null; description: string; event: string | null; additional_info: string | null }
export type ProcessSubject = { description: string; principal: boolean | null }
export type PublicProcess = {
  process_number: string; official_identifier: string; official_url: string; source: string;
  system: string; instance: string | null; case_class: string | null; subjects: ProcessSubject[];
  district: string | null; judicial_body: string | null; judge: string | null;
  distribution_date: string | null; phase: string | null; active_parties: string[];
  passive_parties: string[]; movements: ProcessMovement[]; last_movement_date: string | null;
  retrieved_at: string
}
export type ProcessQueryResult = {
  process_number: string; source: string; status: string; processes: PublicProcess[];
  coverage: { reported_total: number | null; returned_count: number; systems: string[];
    movement_limit_per_process: number; partial: boolean; note: string | null };
  message: string | null
}
export type STJFilters = {
  date_from?: string | null; date_to?: string | null; court_bodies?: string[];
  max_resources?: number; max_total_bytes?: number; global_timeout?: number
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers } })
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { detail?: string }
    throw new Error(body.detail || 'Não foi possível concluir a operação.')
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  capabilities: () => request<Capabilities>('/v1/capabilities'),
  stjCourtBodies: () => request<{ court_bodies: string[]; note: string }>('/v1/stj/court-bodies'),
  cases: () => request<Case[]>('/v1/cases'),
  createCase: (body: Pick<Case, 'title' | 'practice_area' | 'client_name' | 'process_number'>) =>
    request<Case>('/v1/cases', { method: 'POST', body: JSON.stringify(body) }),
  updateCase: (id: string, body: Partial<Case>) =>
    request<Case>(`/v1/cases/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  refreshCaseProcessData: (id: string) =>
    request<ProcessQueryResult>(`/v1/cases/${encodeURIComponent(id)}/refresh-process-data`, { method: 'POST' }),
  conversation: (id: string) => request<Message[]>(`/v1/cases/${id}/conversation`),
  send: (id: string, content: string) => request<Message[]>(`/v1/cases/${id}/messages`, {
    method: 'POST', body: JSON.stringify({ content }),
  }),
  search: (query: string, sources: string[], stj?: STJFilters) => request<SearchResult>('/v1/search', {
    method: 'POST', body: JSON.stringify({ query, sources, ...(stj ? { stj } : {}) }),
  }),
  queryTJMGProcess: (processNumber: string) => request<ProcessQueryResult>('/v1/processes/query', {
    method: 'POST', body: JSON.stringify({ process_number: processNumber }),
  }),
  downloadDecisionPdf: async (exportId: string) => {
    if (!/^[A-Za-z0-9_-]{24}$/.test(exportId)) throw new Error('Exportação inválida. Faça a pesquisa novamente.')
    const response = await fetch(`/v1/decisions/${exportId}/pdf`)
    if (!response.ok) {
      const body = await response.json().catch(() => ({})) as { detail?: string }
      throw new Error(body.detail || 'Não foi possível baixar o PDF.')
    }
    if (!response.headers.get('Content-Type')?.startsWith('application/pdf')) throw new Error('Resposta de PDF inválida.')
    const filename = response.headers.get('Content-Disposition')?.match(/filename="([A-Za-z0-9_.-]+\.pdf)"/)?.[1] || 'STJ_decisao.pdf'
    const url = URL.createObjectURL(await response.blob())
    try {
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      document.body.appendChild(link)
      link.click()
      link.remove()
    } finally { window.setTimeout(() => URL.revokeObjectURL(url), 1000) }
  },
}
