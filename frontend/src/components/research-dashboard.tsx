"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  deleteSource,
  ingestMarkdown,
  ingestPdf,
  ingestWeb,
  listSources,
  reingestSource,
  runResearchQuery,
  type ResearchResponse,
  type SourceSummary,
} from "@/lib/api";

const sourceTypeOptions = ["pdf", "web", "markdown"] as const;

function SupportBadge({ value }: { value: string }) {
  const styles: Record<string, string> = {
    strong: "bg-emerald-100 text-emerald-800",
    partial: "bg-amber-100 text-amber-800",
    weak: "bg-orange-100 text-orange-800",
    insufficient: "bg-rose-100 text-rose-800",
  };

  return (
    <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide ${styles[value] ?? "bg-slate-100 text-slate-800"}`}>
      {value}
    </span>
  );
}

export function ResearchDashboard() {
  const [sources, setSources] = useState<SourceSummary[]>([]);
  const [loadingSources, setLoadingSources] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [webUrl, setWebUrl] = useState("");
  const [markdownPath, setMarkdownPath] = useState("");
  const [question, setQuestion] = useState("");
  const [selectedTypes, setSelectedTypes] = useState<string[]>([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [answer, setAnswer] = useState<ResearchResponse | null>(null);

  const loadSources = async () => {
    try {
      setLoadingSources(true);
      const data = await listSources();
      setSources(data);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to load sources.");
    } finally {
      setLoadingSources(false);
    }
  };

  useEffect(() => {
    void loadSources();
  }, []);

  const sourceTypeCounts = useMemo(() => {
    return sources.reduce<Record<string, number>>((accumulator, source) => {
      accumulator[source.source_type] = (accumulator[source.source_type] ?? 0) + 1;
      return accumulator;
    }, {});
  }, [sources]);
  const latencyMs = typeof answer?.usage_json.latency_ms === "number" ? answer.usage_json.latency_ms : null;

  const handleWebSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const response = await ingestWeb(webUrl);
      setMessage(`Queued web ingestion: ${response.job_id}`);
      setWebUrl("");
      await loadSources();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Failed to queue web ingestion.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleMarkdownSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const response = await ingestMarkdown(markdownPath);
      setMessage(`Queued Markdown ingestion: ${response.job_id}`);
      setMarkdownPath("");
      await loadSources();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Failed to queue Markdown ingestion.");
    } finally {
      setSubmitting(false);
    }
  };

  const handlePdfSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const file = formData.get("pdf");
    if (!(file instanceof File) || file.size === 0) {
      setError("Choose a PDF file first.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const response = await ingestPdf(file);
      setMessage(`Queued PDF ingestion: ${response.job_id}`);
      event.currentTarget.reset();
      await loadSources();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Failed to queue PDF ingestion.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleAsk = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!question.trim()) {
      setError("Enter a research question.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const response = await runResearchQuery({
        question,
        filters: {
          source_types: selectedTypes,
          source_ids: selectedSourceIds,
          tags: [],
        },
      });
      setAnswer(response);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Research query failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleSourceType = (type: string) => {
    setSelectedTypes((current) => (current.includes(type) ? current.filter((item) => item !== type) : [...current, type]));
  };

  const toggleSourceSelection = (sourceId: string) => {
    setSelectedSourceIds((current) => (current.includes(sourceId) ? current.filter((item) => item !== sourceId) : [...current, sourceId]));
  };

  const handleDelete = async (sourceId: string) => {
    try {
      await deleteSource(sourceId);
      setMessage("Source deleted.");
      setSources((current) => current.filter((source) => source.id !== sourceId));
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "Failed to delete source.");
    }
  };

  const handleReingest = async (sourceId: string) => {
    try {
      const response = await reingestSource(sourceId);
      setMessage(`Queued reingestion: ${response.job_id}`);
      await loadSources();
    } catch (reingestError) {
      setError(reingestError instanceof Error ? reingestError.message : "Failed to reingest source.");
    }
  };

  return (
    <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-6 py-8 lg:px-10">
      <header className="space-y-3">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-sky-600">Project 01</p>
        <div className="space-y-2">
          <h1 className="text-4xl font-semibold tracking-tight text-slate-950">Research Copilot With Grounded Citations</h1>
          <p className="max-w-3xl text-base leading-7 text-slate-600">
            Ingest PDFs, web pages, and Markdown notes. Ask questions across the library and inspect the evidence behind every supported answer.
          </p>
        </div>
      </header>

      {(message || error) && (
        <div className={`rounded-2xl border px-4 py-3 text-sm ${error ? "border-rose-200 bg-rose-50 text-rose-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"}`}>
          {error ?? message}
        </div>
      )}

      <section className="grid gap-6 lg:grid-cols-[1.2fr_1.8fr]">
        <div className="space-y-6">
          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Ingestion</h2>
                <p className="text-sm text-slate-500">Add research sources to the library.</p>
              </div>
            </div>

            <div className="space-y-5">
              <form className="space-y-3" onSubmit={handlePdfSubmit}>
                <label className="block text-sm font-medium text-slate-700">PDF upload</label>
                <input
                  name="pdf"
                  type="file"
                  accept="application/pdf"
                  className="block w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-700"
                />
                <button className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white" disabled={submitting} type="submit">
                  Upload PDF
                </button>
              </form>

              <form className="space-y-3" onSubmit={handleWebSubmit}>
                <label className="block text-sm font-medium text-slate-700">Web page URL</label>
                <input
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900"
                  onChange={(event) => setWebUrl(event.target.value)}
                  placeholder="https://example.com/article"
                  value={webUrl}
                />
                <button className="rounded-xl bg-sky-600 px-4 py-2 text-sm font-semibold text-white" disabled={submitting} type="submit">
                  Add web page
                </button>
              </form>

              <form className="space-y-3" onSubmit={handleMarkdownSubmit}>
                <label className="block text-sm font-medium text-slate-700">Markdown file or folder path</label>
                <input
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900"
                  onChange={(event) => setMarkdownPath(event.target.value)}
                  placeholder="/absolute/path/to/notes"
                  value={markdownPath}
                />
                <button className="rounded-xl bg-violet-600 px-4 py-2 text-sm font-semibold text-white" disabled={submitting} type="submit">
                  Add Markdown
                </button>
              </form>
            </div>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Library</h2>
                <p className="text-sm text-slate-500">Browse and manage ingested sources.</p>
              </div>
              <button className="rounded-xl border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700" onClick={() => void loadSources()} type="button">
                Refresh
              </button>
            </div>

            <div className="mb-4 flex flex-wrap gap-2">
              {sourceTypeOptions.map((type) => (
                <button
                  key={type}
                  className={`rounded-full px-3 py-1 text-xs font-medium ${selectedTypes.includes(type) ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"}`}
                  onClick={() => toggleSourceType(type)}
                  type="button"
                >
                  {type} ({sourceTypeCounts[type] ?? 0})
                </button>
              ))}
            </div>

            <div className="space-y-3">
              {loadingSources && <p className="text-sm text-slate-500">Loading sources...</p>}
              {!loadingSources && sources.length === 0 && <p className="text-sm text-slate-500">No sources yet. Start by ingesting a PDF, URL, or Markdown note.</p>}
              {sources.map((source) => (
                <div key={source.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <button
                          className={`h-4 w-4 rounded border ${selectedSourceIds.includes(source.id) ? "border-sky-600 bg-sky-600" : "border-slate-300 bg-white"}`}
                          onClick={() => toggleSourceSelection(source.id)}
                          type="button"
                        />
                        <p className="font-medium text-slate-900">{source.title ?? "Untitled source"}</p>
                        <SupportBadge value={source.status === "ready" ? "strong" : source.status === "failed" ? "insufficient" : "partial"} />
                      </div>
                      <p className="text-xs uppercase tracking-wide text-slate-500">{source.source_type}</p>
                      <p className="break-all text-sm text-slate-600">{source.canonical_location}</p>
                    </div>
                    <div className="flex gap-2">
                      <button className="rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700" onClick={() => void handleReingest(source.id)} type="button">
                        Reingest
                      </button>
                      <button className="rounded-xl border border-rose-200 px-3 py-2 text-xs font-medium text-rose-600" onClick={() => void handleDelete(source.id)} type="button">
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900">Ask the library</h2>
            <p className="mt-1 text-sm text-slate-500">The backend will retrieve evidence first, then answer with grounded citations.</p>
            <form className="mt-4 space-y-4" onSubmit={handleAsk}>
              <textarea
                className="min-h-36 w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm text-slate-900 outline-none ring-0 placeholder:text-slate-400"
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="What are the main claims in these sources, and where do they disagree?"
                value={question}
              />
              <div className="flex items-center justify-between">
                <p className="text-xs text-slate-500">
                  Selected filters: {selectedTypes.length} source types, {selectedSourceIds.length} sources
                </p>
                <button className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white" disabled={submitting} type="submit">
                  Run grounded query
                </button>
              </div>
            </form>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Answer</h2>
                <p className="text-sm text-slate-500">Inspect the response, support level, and evidence trace.</p>
              </div>
              {answer && <SupportBadge value={answer.support_level} />}
            </div>

            {!answer && <p className="text-sm text-slate-500">No answer yet. Run a research query to populate this panel.</p>}

            {answer && (
              <div className="space-y-6">
                <div className="rounded-2xl bg-slate-50 p-4">
                  <p className="whitespace-pre-wrap text-sm leading-7 text-slate-800">{answer.answer_text}</p>
                  <div className="mt-4 flex flex-wrap gap-2 text-xs">
                    {answer.insufficient_evidence && <span className="rounded-full bg-rose-100 px-3 py-1 font-medium text-rose-700">Insufficient evidence</span>}
                    {answer.conflict_detected && <span className="rounded-full bg-amber-100 px-3 py-1 font-medium text-amber-700">Conflict detected</span>}
                    {latencyMs !== null && <span className="rounded-full bg-slate-200 px-3 py-1 font-medium text-slate-700">{latencyMs} ms</span>}
                  </div>
                </div>

                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Claims</h3>
                  <div className="mt-3 space-y-3">
                    {answer.claims.map((claim, index) => (
                      <div key={`${claim.claim_text}-${index}`} className="rounded-2xl border border-slate-200 p-4">
                        <p className="text-sm text-slate-800">{claim.claim_text}</p>
                        <p className="mt-2 text-xs text-slate-500">Linked citations: {claim.citation_chunk_ids.length}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Citations</h3>
                  <div className="mt-3 space-y-3">
                    {answer.citations.map((citation) => (
                      <div key={`${citation.chunk_id}-${citation.snippet}`} className="rounded-2xl border border-slate-200 p-4">
                        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                          <span className="rounded-full bg-slate-100 px-3 py-1 font-medium text-slate-700">{citation.source_type}</span>
                          <span>{citation.source_title ?? citation.canonical_location}</span>
                          {citation.page_number && <span>Page {citation.page_number}</span>}
                          {citation.heading_path.length > 0 && <span>{citation.heading_path.join(" / ")}</span>}
                        </div>
                        <p className="mt-3 text-sm leading-7 text-slate-800">{citation.snippet}</p>
                        <p className="mt-3 break-all text-xs text-slate-500">{citation.canonical_location}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

