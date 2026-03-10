"use client";

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  deleteSource,
  getJob,
  ingestMarkdown,
  ingestMarkdownFile,
  ingestPdf,
  ingestWeb,
  listSources,
  reingestSource,
  runResearchQuery,
  type ResearchResponse,
  type SourceSummary,
} from "@/lib/api";

/* ── Icons ── */

function IconSun() {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <circle cx="8" cy="8" r="2.5" />
      <line x1="8" y1="1.5" x2="8" y2="3" />
      <line x1="8" y1="13" x2="8" y2="14.5" />
      <line x1="1.5" y1="8" x2="3" y2="8" />
      <line x1="13" y1="8" x2="14.5" y2="8" />
      <line x1="3.4" y1="3.4" x2="4.5" y2="4.5" />
      <line x1="11.5" y1="11.5" x2="12.6" y2="12.6" />
      <line x1="3.4" y1="12.6" x2="4.5" y2="11.5" />
      <line x1="11.5" y1="4.5" x2="12.6" y2="3.4" />
    </svg>
  );
}

function IconMoon() {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M13.5 8.5a5.5 5.5 0 01-6-6 5.5 5.5 0 106 6z" />
    </svg>
  );
}

function IconMonitor() {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <rect x="2" y="3" width="12" height="8" rx="1" />
      <line x1="5.5" y1="14" x2="10.5" y2="14" />
      <line x1="8" y1="11" x2="8" y2="14" />
    </svg>
  );
}

function IconSliders() {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <line x1="2" y1="4" x2="14" y2="4" />
      <line x1="2" y1="8" x2="14" y2="8" />
      <line x1="2" y1="12" x2="14" y2="12" />
      <circle cx="5" cy="4" r="1.5" fill="var(--dc-surface)" />
      <circle cx="10" cy="8" r="1.5" fill="var(--dc-surface)" />
      <circle cx="7" cy="12" r="1.5" fill="var(--dc-surface)" />
    </svg>
  );
}

/* ── Constants ── */

const ingestTabs = ["pdf", "web", "markdown"] as const;
type IngestTab = (typeof ingestTabs)[number];

const quickPrompts = [
  "What is this document about?",
  "Summarize the core claims.",
  "Key findings?",
  "Numbers or benchmarks mentioned?",
];

const themeModes = ["system", "light", "dark"] as const;
type ThemeMode = (typeof themeModes)[number];
const colorFilters = ["natural", "warm", "ocean", "forest"] as const;
type ColorFilter = (typeof colorFilters)[number];
const accentPresets = ["slate", "iris", "amber", "rose"] as const;
type AccentPreset = (typeof accentPresets)[number];

const THEME_KEY = "deepcite-theme";
const FILTER_KEY = "deepcite-filter";
const ACCENT_KEY = "deepcite-accent";
const sourceTypeOptions = ["pdf", "web", "markdown"] as const;

/* ── Helpers ── */

function formatTs(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}

function truncate(value: string, max = 60) {
  if (value.length <= max) return value;
  const half = Math.floor(max / 2) - 1;
  return `${value.slice(0, half)}…${value.slice(-half)}`;
}

function typeBadge(type: string): string {
  const map: Record<string, string> = { pdf: "dc-badge-pdf", web: "dc-badge-web", markdown: "dc-badge-md" };
  return `dc-badge ${map[type] ?? "dc-badge-default"}`;
}

function statusBadge(status: string): string {
  return `dc-badge dc-badge-${status}`;
}

/* ── Component ── */

export function ResearchDashboard() {
  const [themeMode, setThemeMode] = useState<ThemeMode>("system");
  const [resolvedTheme, setResolvedTheme] = useState<"light" | "dark">("light");
  const [colorFilter, setColorFilter] = useState<ColorFilter>("natural");
  const [accentPreset, setAccentPreset] = useState<AccentPreset>("slate");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const settingsRef = useRef<HTMLDivElement>(null);

  const [sources, setSources] = useState<SourceSummary[]>([]);
  const [loadingSources, setLoadingSources] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [webUrl, setWebUrl] = useState("");
  const [markdownPath, setMarkdownPath] = useState("");
  const [question, setQuestion] = useState("");
  const [libraryQuery, setLibraryQuery] = useState("");
  const [selectedTypes, setSelectedTypes] = useState<string[]>([]);
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [answer, setAnswer] = useState<ResearchResponse | null>(null);
  const [ingestTab, setIngestTab] = useState<IngestTab>("pdf");

  /* ── Theme persistence ── */

  useEffect(() => {
    const s = window.localStorage;
    const t = s.getItem(THEME_KEY);
    const f = s.getItem(FILTER_KEY);
    const a = s.getItem(ACCENT_KEY);
    if (t === "system" || t === "light" || t === "dark") setThemeMode(t);
    if (f === "natural" || f === "warm" || f === "ocean" || f === "forest") setColorFilter(f);
    if (a === "slate" || a === "iris" || a === "amber" || a === "rose") setAccentPreset(a);
  }, []);

  useEffect(() => { window.localStorage.setItem(THEME_KEY, themeMode); }, [themeMode]);
  useEffect(() => {
    document.documentElement.dataset.filter = colorFilter;
    window.localStorage.setItem(FILTER_KEY, colorFilter);
  }, [colorFilter]);
  useEffect(() => {
    document.documentElement.dataset.accent = accentPreset;
    window.localStorage.setItem(ACCENT_KEY, accentPreset);
  }, [accentPreset]);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const resolved = themeMode === "system" ? (mq.matches ? "dark" : "light") : themeMode;
      setResolvedTheme(resolved);
      document.documentElement.dataset.theme = resolved;
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, [themeMode]);

  /* ── Settings popover close ── */

  useEffect(() => {
    if (!settingsOpen) return;
    const onClick = (e: MouseEvent) => {
      if (settingsRef.current && !settingsRef.current.contains(e.target as Node)) setSettingsOpen(false);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setSettingsOpen(false); };
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [settingsOpen]);

  /* ── Data loading ── */

  const loadSources = useCallback(async () => {
    try {
      setLoadingSources(true);
      setSources(await listSources());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load sources.");
    } finally {
      setLoadingSources(false);
    }
  }, []);

  useEffect(() => { void loadSources(); }, [loadSources]);

  /* ── Memos ── */

  const readySources = useMemo(() => sources.filter((s) => s.status === "ready"), [sources]);

  const filteredSources = useMemo(() => {
    const q = libraryQuery.trim().toLowerCase();
    return sources.filter((s) => {
      const matchQ = !q || (s.title ?? "").toLowerCase().includes(q) || s.canonical_location.toLowerCase().includes(q);
      const matchT = selectedTypes.length === 0 || selectedTypes.includes(s.source_type);
      return matchQ && matchT;
    });
  }, [libraryQuery, selectedTypes, sources]);

  const sourceTypeCounts = useMemo(
    () => sources.reduce<Record<string, number>>((acc, s) => { acc[s.source_type] = (acc[s.source_type] ?? 0) + 1; return acc; }, {}),
    [sources],
  );

  const latencyMs = typeof answer?.usage_json.latency_ms === "number" ? answer.usage_json.latency_ms : null;
  const canAsk = readySources.length > 0 && !submitting;

  const citationMap = useMemo(() => {
    const map = new Map<string, ResearchResponse["citations"][number]>();
    for (const c of answer?.citations ?? []) map.set(c.chunk_id, c);
    return map;
  }, [answer]);

  /* ── Handlers ── */

  const waitForJob = async (jobId: string) => {
    const deadline = Date.now() + 20000;
    let last = "queued";
    while (Date.now() < deadline) {
      const job = await getJob(jobId);
      last = job.status;
      if (job.status === "completed") return job;
      if (job.status === "failed") {
        throw new Error(typeof job.error_json?.message === "string" ? job.error_json.message : "Ingestion failed.");
      }
      await new Promise((r) => setTimeout(r, 700));
    }
    throw new Error(`Ingestion still ${last}. Refresh shortly.`);
  };

  const handlePdf = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const file = new FormData(form).get("pdf");
    if (!(file instanceof File) || file.size === 0) { setError("Choose a PDF file."); return; }
    setSubmitting(true); setError(null); setMessage(null);
    try {
      const r = await ingestPdf(file);
      setMessage("Processing PDF…");
      await waitForJob(r.job_id);
      setMessage("PDF ingested successfully.");
      form.reset();
      await loadSources();
    } catch (err) { setError(err instanceof Error ? err.message : "PDF upload failed."); }
    finally { setSubmitting(false); }
  };

  const handleWeb = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!webUrl.trim()) { setError("Enter a URL."); return; }
    setSubmitting(true); setError(null); setMessage(null);
    try {
      const r = await ingestWeb(webUrl);
      setMessage("Fetching page…");
      await waitForJob(r.job_id);
      setMessage("Web page ingested successfully.");
      setWebUrl("");
      await loadSources();
    } catch (err) { setError(err instanceof Error ? err.message : "Web ingestion failed."); }
    finally { setSubmitting(false); }
  };

  const handleMdFile = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const file = new FormData(form).get("markdown");
    if (!(file instanceof File) || file.size === 0) { setError("Choose a .md file."); return; }
    if (!file.name.toLowerCase().endsWith(".md")) { setError("Upload a .md file."); return; }
    setSubmitting(true); setError(null); setMessage(null);
    try {
      const r = await ingestMarkdownFile(file);
      setMessage("Processing Markdown…");
      await waitForJob(r.job_id);
      setMessage("Markdown ingested successfully.");
      form.reset();
      await loadSources();
    } catch (err) { setError(err instanceof Error ? err.message : "Markdown upload failed."); }
    finally { setSubmitting(false); }
  };

  const handleMdPath = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!markdownPath.trim()) { setError("Enter a path."); return; }
    setSubmitting(true); setError(null); setMessage(null);
    try {
      const r = await ingestMarkdown(markdownPath);
      setMessage("Processing path…");
      await waitForJob(r.job_id);
      setMessage("Markdown path ingested successfully.");
      setMarkdownPath("");
      await loadSources();
    } catch (err) { setError(err instanceof Error ? err.message : "Path ingestion failed."); }
    finally { setSubmitting(false); }
  };

  const handleAsk = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!question.trim()) { setError("Enter a question."); return; }
    setSubmitting(true); setError(null); setMessage(null);
    try {
      setAnswer(await runResearchQuery({
        question,
        filters: { source_types: selectedTypes, source_ids: selectedSourceIds, tags: [] },
      }));
    } catch (err) { setError(err instanceof Error ? err.message : "Query failed."); }
    finally { setSubmitting(false); }
  };

  const toggleType = (type: string) =>
    setSelectedTypes((c) => c.includes(type) ? c.filter((t) => t !== type) : [...c, type]);

  const toggleSource = (id: string) =>
    setSelectedSourceIds((c) => c.includes(id) ? c.filter((i) => i !== id) : [...c, id]);

  const handleDelete = async (id: string) => {
    try {
      await deleteSource(id);
      setMessage("Source deleted.");
      setSources((c) => c.filter((s) => s.id !== id));
      setSelectedSourceIds((c) => c.filter((i) => i !== id));
    } catch (err) { setError(err instanceof Error ? err.message : "Delete failed."); }
  };

  const handleReingest = async (id: string) => {
    try {
      await reingestSource(id);
      setMessage("Reingestion queued.");
      await loadSources();
    } catch (err) { setError(err instanceof Error ? err.message : "Reingest failed."); }
  };

  const cycleTheme = () => {
    const idx = themeModes.indexOf(themeMode);
    setThemeMode(themeModes[(idx + 1) % themeModes.length]);
  };

  const themeIcon = themeMode === "dark" ? <IconMoon /> : themeMode === "light" ? <IconSun /> : <IconMonitor />;
  const clearNotification = () => { setError(null); setMessage(null); };

  /* ── Render ── */

  return (
    <div className="dc-shell">
      {/* ── Top bar ── */}
      <header className="dc-topbar">
        <h1 className="dc-logo">
          DeepCite
          <span className="dc-tagline">Research with grounded citations</span>
        </h1>
        <div className="flex items-center gap-2">
          <button className="dc-btn-icon" onClick={cycleTheme} title={`Theme: ${themeMode}`} type="button">
            {themeIcon}
          </button>
          <div className="relative" ref={settingsRef}>
            <button className="dc-btn-icon" onClick={() => setSettingsOpen(!settingsOpen)} title="Appearance" type="button">
              <IconSliders />
            </button>
            {settingsOpen && (
              <div className="dc-popover">
                <p className="dc-popover-label">Color filter</p>
                <div className="dc-popover-options">
                  {colorFilters.map((f) => (
                    <button
                      key={f}
                      className={`dc-popover-option ${colorFilter === f ? "active" : ""}`}
                      onClick={() => setColorFilter(f)}
                      type="button"
                    >{f}</button>
                  ))}
                </div>
                <p className="dc-popover-label">Accent</p>
                <div className="dc-popover-options">
                  {accentPresets.map((a) => (
                    <button
                      key={a}
                      className={`dc-popover-option ${accentPreset === a ? "active" : ""}`}
                      onClick={() => setAccentPreset(a)}
                      type="button"
                    >{a}</button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* ── Notification ── */}
      {(message || error) && (
        <div className={`dc-notification ${error ? "dc-notification-error" : "dc-notification-success"}`}>
          <span>{error ?? message}</span>
          <button className="dc-notification-close" onClick={clearNotification} type="button">×</button>
        </div>
      )}

      {/* ── Main grid ── */}
      <div className="dc-main">
        {/* ── Left column ── */}
        <div>
          {/* Ingestion */}
          <section className="dc-panel">
            <div className="dc-panel-header">
              <h2 className="dc-panel-title">Add sources</h2>
            </div>
            <div className="dc-tabs">
              {ingestTabs.map((tab) => (
                <button
                  key={tab}
                  className={`dc-tab ${ingestTab === tab ? "dc-tab-active" : ""}`}
                  onClick={() => setIngestTab(tab)}
                  type="button"
                >
                  {tab === "markdown" ? "Markdown" : tab.toUpperCase()}
                </button>
              ))}
            </div>

            {ingestTab === "pdf" && (
              <form onSubmit={handlePdf} className="flex flex-col gap-3">
                <input name="pdf" type="file" accept="application/pdf" className="dc-input dc-input-file" />
                <button className="dc-btn-primary w-full" disabled={submitting} type="submit">Upload PDF</button>
              </form>
            )}

            {ingestTab === "web" && (
              <form onSubmit={handleWeb} className="flex flex-col gap-3">
                <input
                  className="dc-input"
                  placeholder="https://example.com/article"
                  value={webUrl}
                  onChange={(e) => setWebUrl(e.target.value)}
                />
                <button className="dc-btn-primary w-full" disabled={submitting} type="submit">Add web page</button>
              </form>
            )}

            {ingestTab === "markdown" && (
              <div className="flex flex-col gap-4">
                <form onSubmit={handleMdFile} className="flex flex-col gap-3">
                  <input name="markdown" type="file" accept=".md,text/markdown" className="dc-input dc-input-file" />
                  <button className="dc-btn-primary w-full" disabled={submitting} type="submit">Upload .md</button>
                </form>
                <hr className="dc-divider" />
                <form onSubmit={handleMdPath} className="flex flex-col gap-3">
                  <p className="dc-text-3" style={{ fontSize: 12, margin: 0 }}>Or add a local filesystem path</p>
                  <input
                    className="dc-input"
                    placeholder="/path/to/notes"
                    value={markdownPath}
                    onChange={(e) => setMarkdownPath(e.target.value)}
                  />
                  <button className="dc-btn w-full" disabled={submitting} type="submit">Add path</button>
                </form>
              </div>
            )}
          </section>

          {/* Library */}
          <section className="dc-panel">
            <div className="dc-panel-header">
              <h2 className="dc-panel-title">
                Library <span className="dc-text-3" style={{ fontWeight: 400 }}>({sources.length})</span>
              </h2>
              <button className="dc-btn-ghost dc-btn-sm" onClick={() => void loadSources()} type="button">Refresh</button>
            </div>

            <div className="flex flex-col gap-3">
              <input
                className="dc-input"
                placeholder="Search sources…"
                value={libraryQuery}
                onChange={(e) => setLibraryQuery(e.target.value)}
              />

              <div className="flex flex-wrap gap-1.5">
                {sourceTypeOptions.map((type) => (
                  <button
                    key={type}
                    className={`dc-chip ${selectedTypes.includes(type) ? "dc-chip-active" : ""}`}
                    onClick={() => toggleType(type)}
                    type="button"
                  >
                    {type} {sourceTypeCounts[type] ?? 0}
                  </button>
                ))}
                {(selectedTypes.length > 0 || selectedSourceIds.length > 0) && (
                  <button
                    className="dc-chip"
                    onClick={() => { setSelectedTypes([]); setSelectedSourceIds([]); }}
                    type="button"
                  >Clear</button>
                )}
              </div>

              <div className="flex flex-col gap-2">
                {loadingSources && <p className="dc-empty">Loading sources…</p>}

                {!loadingSources && filteredSources.length === 0 && (
                  <p className="dc-empty">No sources match. Add a source above or clear filters.</p>
                )}

                {filteredSources.map((source) => {
                  const selected = selectedSourceIds.includes(source.id);
                  return (
                    <div key={source.id} className={`dc-source ${selected ? "dc-source-selected" : ""}`}>
                      <label className="flex gap-2.5 cursor-pointer min-w-0">
                        <input
                          type="checkbox"
                          checked={selected}
                          onChange={() => toggleSource(source.id)}
                          className="dc-checkbox mt-0.5"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-1.5 mb-1">
                            <span className="text-sm font-medium truncate dc-text">
                              {source.title ?? "Untitled"}
                            </span>
                            <span className={typeBadge(source.source_type)}>{source.source_type}</span>
                            <span className={statusBadge(source.status)}>{source.status}</span>
                          </div>
                          <p className="text-xs font-mono truncate dc-text-3" style={{ margin: 0 }}>
                            {truncate(source.canonical_location)}
                          </p>
                          <p className="text-xs dc-text-3" style={{ margin: "4px 0 0" }}>
                            Updated {formatTs(source.updated_at)}
                          </p>
                        </div>
                      </label>
                      <div className="flex gap-1.5 mt-2 ml-6">
                        <button className="dc-btn-ghost dc-btn-sm" onClick={() => void handleReingest(source.id)} type="button">
                          Reingest
                        </button>
                        <button className="dc-btn-danger dc-btn-sm" onClick={() => void handleDelete(source.id)} type="button">
                          Delete
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </section>
        </div>

        {/* ── Right column ── */}
        <div>
          {/* Query */}
          <section className="dc-panel">
            <div className="dc-panel-header">
              <h2 className="dc-panel-title">Research query</h2>
            </div>

            <div className="flex flex-wrap gap-1.5 mb-3">
              {quickPrompts.map((p) => (
                <button key={p} className="dc-chip" onClick={() => setQuestion(p)} type="button">{p}</button>
              ))}
            </div>

            <form onSubmit={handleAsk} className="flex flex-col gap-3">
              <textarea
                className="dc-textarea"
                placeholder="Ask a research question…"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
              />
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <span className="text-xs dc-text-3">
                  {readySources.length} ready · {selectedSourceIds.length} selected
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="dc-btn-ghost dc-btn-sm"
                    onClick={() => { setQuestion(""); setAnswer(null); }}
                  >Clear</button>
                  <button type="submit" className="dc-btn-primary" disabled={!canAsk}>
                    {submitting ? "Running…" : "Run query"}
                  </button>
                </div>
              </div>
            </form>
          </section>

          {/* Answer */}
          <section className="dc-panel">
            <div className="dc-panel-header">
              <h2 className="dc-panel-title">Answer</h2>
              {answer && <span className={`dc-badge dc-badge-${answer.support_level}`}>{answer.support_level}</span>}
            </div>

            {!answer && (
              <p className="dc-empty">No answer yet. Run a query to see grounded results with citations.</p>
            )}

            {answer && (
              <div className="flex flex-col gap-4">
                {(answer.insufficient_evidence || answer.conflict_detected) && (
                  <div className="flex flex-wrap gap-2">
                    {answer.insufficient_evidence && <span className="dc-badge dc-badge-failed">Insufficient evidence</span>}
                    {answer.conflict_detected && <span className="dc-badge dc-badge-processing">Conflict detected</span>}
                  </div>
                )}

                <div className="dc-answer-text">{answer.answer_text}</div>

                <p className="text-xs dc-text-3" style={{ margin: 0 }}>
                  {latencyMs !== null && <>{latencyMs}ms · </>}
                  {answer.claims.length} claim{answer.claims.length !== 1 && "s"} · {answer.citations.length} citation{answer.citations.length !== 1 && "s"}
                </p>

                {answer.claims.length > 0 && (
                  <div>
                    <h3 className="dc-section-title">Claims</h3>
                    <div className="flex flex-col gap-2">
                      {answer.claims.map((claim, i) => {
                        const linked = claim.citation_chunk_ids
                          .map((id) => citationMap.get(id))
                          .filter((c): c is NonNullable<typeof c> => Boolean(c));
                        const pages = [...new Set(linked.map((c) => c.page_number).filter((p): p is number => p !== null))];
                        return (
                          <div key={i} className="dc-claim">
                            <p className="text-sm dc-text" style={{ margin: 0 }}>{claim.claim_text}</p>
                            <div className="flex flex-wrap items-center gap-1.5 mt-2">
                              {pages.map((p) => (
                                <span key={p} className="dc-badge dc-badge-accent">Page {p}</span>
                              ))}
                              <span className="text-xs dc-text-3">{linked.length} citation{linked.length !== 1 && "s"}</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {answer.citations.length > 0 && (
                  <div>
                    <h3 className="dc-section-title">Citations</h3>
                    <div className="flex flex-col gap-2">
                      {answer.citations.map((cit, i) => (
                        <div key={i} className="dc-citation">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className={typeBadge(cit.source_type)}>{cit.source_type}</span>
                            <span className="text-sm font-medium dc-text">{cit.source_title ?? "Untitled"}</span>
                            {cit.page_number && <span className="dc-badge dc-badge-default">Page {cit.page_number}</span>}
                          </div>
                          {cit.heading_path.length > 0 && (
                            <p className="text-xs dc-text-3" style={{ margin: "6px 0 0" }}>{cit.heading_path.join(" / ")}</p>
                          )}
                          <p className="text-sm dc-text-2" style={{ margin: "8px 0 0" }}>{cit.snippet}</p>
                          <p className="text-xs font-mono break-all dc-text-3" style={{ margin: "6px 0 0" }}>
                            {cit.canonical_location}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
