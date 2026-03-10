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

export type IngestionResponse = {
  source_id: string;
  job_id: string;
  status: string;
};

export type JobResponse = {
  id: string;
  source_id: string;
  status: string;
  progress: number;
  warnings_json: string[];
  error_json: Record<string, unknown> | null;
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

const PROXY_BASE = "/api/proxy";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${PROXY_BASE}${path}`, init);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Could not reach the DeepCite app proxy. Refresh the page and confirm the frontend is running.");
    }
    throw error;
  }
  if (!response.ok) {
    const contentType = response.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) {
      const payload = (await response.json()) as { detail?: string | { msg?: string }[] };
      if (typeof payload.detail === "string") {
        throw new Error(payload.detail);
      }
      if (Array.isArray(payload.detail)) {
        const first = payload.detail[0];
        throw new Error(first?.msg ?? `Request failed: ${response.status}`);
      }
    }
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

export async function ingestWeb(url: string, titleOverride?: string): Promise<IngestionResponse> {
  return request("/api/v1/sources/web", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, title_override: titleOverride || null }),
  });
}

export async function ingestMarkdown(path: string): Promise<IngestionResponse> {
  return request("/api/v1/sources/markdown", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path, recursive: true }),
  });
}

export async function ingestMarkdownFile(file: File): Promise<IngestionResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return request("/api/v1/sources/markdown/file", {
    method: "POST",
    body: formData,
  });
}

export async function ingestPdf(file: File): Promise<IngestionResponse> {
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

export async function reingestSource(sourceId: string): Promise<IngestionResponse> {
  return request(`/api/v1/sources/${sourceId}/reingest`, {
    method: "POST",
  });
}

export async function getJob(jobId: string): Promise<JobResponse> {
  return request(`/api/v1/sources/jobs/${jobId}`);
}

