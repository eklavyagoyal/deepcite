export type SourceSummary = {
  id: string;
  source_type: string;
  status: string;
  title: string | null;
  canonical_location: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type CitationView = {
  id?: string | null;
  chunk_id: string;
  source_id: string;
  source_type: string;
  source_title: string | null;
  canonical_location: string;
  heading_path: string[];
  page_number: number | null;
  snippet: string;
  metadata_json: Record<string, unknown>;
};

export type AnswerClaim = {
  claim_text: string;
  citation_chunk_ids: string[];
};

export type ResearchResponse = {
  query_id: string;
  answer_id: string;
  answer_text: string;
  support_level: string;
  insufficient_evidence: boolean;
  conflict_detected: boolean;
  claims: AnswerClaim[];
  citations: CitationView[];
  usage_json: Record<string, unknown>;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function listSources(): Promise<SourceSummary[]> {
  return request<SourceSummary[]>("/api/v1/sources");
}

export async function ingestWeb(url: string, titleOverride?: string): Promise<{ source_id: string; job_id: string; status: string }> {
  return request("/api/v1/sources/web", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, title_override: titleOverride || null }),
  });
}

export async function ingestMarkdown(path: string): Promise<{ source_id: string; job_id: string; status: string }> {
  return request("/api/v1/sources/markdown", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path, recursive: true }),
  });
}

export async function ingestPdf(file: File): Promise<{ source_id: string; job_id: string; status: string }> {
  const formData = new FormData();
  formData.append("file", file);
  return request("/api/v1/sources/pdf", {
    method: "POST",
    body: formData,
  });
}

export async function runResearchQuery(payload: {
  question: string;
  filters: { source_types: string[]; source_ids: string[]; tags: string[] };
  top_k?: number;
}): Promise<ResearchResponse> {
  return request("/api/v1/research/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function deleteSource(sourceId: string): Promise<void> {
  return request(`/api/v1/sources/${sourceId}`, { method: "DELETE" });
}

export async function reingestSource(sourceId: string): Promise<{ source_id: string; job_id: string; status: string }> {
  return request(`/api/v1/sources/${sourceId}/reingest`, {
    method: "POST",
  });
}

