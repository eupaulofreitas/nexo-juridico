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
}
export type SourceStatus = { source: string; status: string; message: string | null }
export type SearchResult = { decisions: Decision[]; sources: SourceStatus[] }
export type Capabilities = { sources: string[]; source_details?: Record<string, string>; advisor: string; persistent_jurisprudence: boolean }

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
  cases: () => request<Case[]>('/v1/cases'),
  createCase: (body: Pick<Case, 'title' | 'practice_area' | 'client_name' | 'process_number'>) =>
    request<Case>('/v1/cases', { method: 'POST', body: JSON.stringify(body) }),
  updateCase: (id: string, body: Partial<Case>) =>
    request<Case>(`/v1/cases/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  conversation: (id: string) => request<Message[]>(`/v1/cases/${id}/conversation`),
  send: (id: string, content: string) => request<Message[]>(`/v1/cases/${id}/messages`, {
    method: 'POST', body: JSON.stringify({ content }),
  }),
  search: (query: string, sources: string[]) => request<SearchResult>('/v1/search', {
    method: 'POST', body: JSON.stringify({ query, sources }),
  }),
}
