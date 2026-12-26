import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  api,
  apiUpload,
  when,
  type DocumentDetail,
  type DocumentJob,
  type DocumentStatus,
} from "./api";
import type { Project } from "./ProjectSelector";

const ACTIVE = new Set(["queued", "running"]);

function DecisionBadge({ status }: { status: string | null | undefined }) {
  if (!status) return <span className="status">Pending</span>;
  return (
    <span className={"status decision-" + status.toLowerCase()}>{status}</span>
  );
}

export function DocumentsPage() {
  const [status, setStatus] = useState<DocumentStatus | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState("");
  const [jobs, setJobs] = useState<DocumentJob[]>([]);
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState<DocumentDetail | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [pageNumber, setPageNumber] = useState(1);
  const [correctedValue, setCorrectedValue] = useState("");
  const [correctedCurrency, setCorrectedCurrency] = useState("INR");
  const [reviewNote, setReviewNote] = useState("");
  const refreshVersion = useRef(0);
  const selectionVersion = useRef(0);

  const refresh = useCallback(async () => {
    if (!project) return;
    const version = ++refreshVersion.current;
    const [freshStatus, freshJobs] = await Promise.all([
      api<DocumentStatus>("/documents/status"),
      api<DocumentJob[]>(
        "/documents?project_id=" + encodeURIComponent(project),
      ),
    ]);
    if (version !== refreshVersion.current) return;
    setStatus(freshStatus);
    setJobs(freshJobs);
    setError("");
  }, [project]);

  const refreshDetail = useCallback(async (id: string) => {
    const version = ++selectionVersion.current;
    const detail = await api<DocumentDetail>("/documents/" + id);
    if (version === selectionVersion.current) {
      setSelected(detail);
      setPageNumber((current) =>
        Math.min(Math.max(1, current), Math.max(1, detail.page_count)),
      );
    }
  }, []);

  useEffect(() => {
    let disposed = false;
    void Promise.all([
      api<Project[]>("/projects"),
      api<DocumentStatus>("/documents/status"),
    ])
      .then(([items, freshStatus]) => {
        if (disposed) return;
        setProjects(items);
        setProject(
          items.find((item) => item.is_default)?.id ?? items[0]?.id ?? "",
        );
        setStatus(freshStatus);
      })
      .catch((reason: Error) => !disposed && setError(reason.message));
    return () => {
      disposed = true;
    };
  }, []);

  const hasActive = useMemo(
    () => jobs.some((job) => ACTIVE.has(job.status)),
    [jobs],
  );
  const selectedId = selected?.id;
  const selectedStatus = selected?.status;

  useEffect(() => {
    if (!project) return;
    let disposed = false;
    const poll = async () => {
      try {
        await refresh();
        if (selectedId && !disposed) {
          await refreshDetail(selectedId);
        }
      } catch (reason) {
        if (!disposed)
          setError(reason instanceof Error ? reason.message : "Refresh failed");
      }
    };
    void poll();
    const selectedActive = !!selectedStatus && ACTIVE.has(selectedStatus);
    if (!hasActive && !selectedActive) {
      return () => {
        disposed = true;
      };
    }
    const timer = window.setInterval(() => void poll(), 3000);
    return () => {
      disposed = true;
      window.clearInterval(timer);
    };
  }, [project, refresh, refreshDetail, hasActive, selectedId, selectedStatus]);

  async function runAction(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await fn();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  const counts = useMemo(() => {
    const succeeded = jobs.filter((job) => job.status === "succeeded");
    const durations = succeeded
      .map((job) => job.processing_ms)
      .filter((value): value is number => typeof value === "number")
      .sort((a, b) => a - b);
    const middle = Math.floor(durations.length / 2);
    const median = durations.length
      ? (durations[middle] +
          durations[Math.floor((durations.length - 1) / 2)]) /
        2
      : null;
    return {
      processed: succeeded.length,
      accepted: succeeded.filter((job) => job.decision_status === "ACCEPT")
        .length,
      review: succeeded.filter((job) => job.decision_status === "REVIEW")
        .length,
      abstained: succeeded.filter((job) => job.decision_status === "ABSTAIN")
        .length,
      failed: jobs.filter((job) => job.status === "failed").length,
      median,
    };
  }, [jobs]);

  const visibleJobs = filter
    ? jobs.filter(
        (job) => job.status === filter || job.decision_status === filter,
      )
    : jobs;
  const latestDecision = selected?.decisions.at(-1);
  const latestReview = selected?.reviews.find(
    (review) => review.decision_id === latestDecision?.id,
  );

  return (
    <div className="documents-workspace">
      <section className="bill-intro" aria-labelledby="bill-title">
        <p className="eyebrow">BHARATGEN / PATRAM 1.5</p>
        <h2 id="bill-title">Check a bill before you record it</h2>
        <p>
          Choose a project and upload a receipt. Compare its printed total with
          the two readings before using the result.
        </p>
        <a href="#bill-upload">Choose a receipt ↓</a>
      </section>

      <div className="sandbox-health" role="status">
        {!status
          ? "Checking Document Intelligence status…"
          : `${status.enabled ? "Document Intelligence enabled" : "Document Intelligence disabled"} · ${
              status.worker_online
                ? "Document worker online"
                : "Document worker offline"
            } · ${status.adapter_kind} · ${status.model_id}${
              status.model_revision ? " @ " + status.model_revision : ""
            }`}
        {status?.test_double && (
          <small className="document-warning">
            Test double active: responses are scripted fixtures, not Patram
            model output.
          </small>
        )}
      </div>

      {status && !status.enabled && (
        <p className="notice" role="status">
          The operator must configure a Patram adapter before documents can be
          processed. No commercial OCR fallback is used.
        </p>
      )}
      {status && status.enabled && !status.worker_online && (
        <p className="notice" role="status">
          The document worker is offline. Uploads stay queued until it returns.
        </p>
      )}
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      {notice && (
        <p role="status" className="notice">
          {notice}
        </p>
      )}

      <section className="card">
        <h2>Document Intelligence dashboard</h2>
        <p>
          Accepted totals passed the checks. Review flagged bills against the
          original. For an abstention, try a clearer scan or verify manually.
        </p>
        <dl className="document-stats">
          <div>
            <dt>Processed</dt>
            <dd>{counts.processed}</dd>
          </div>
          <div>
            <dt>Accepted</dt>
            <dd>{counts.accepted}</dd>
          </div>
          <div>
            <dt>Needs review</dt>
            <dd>{counts.review}</dd>
          </div>
          <div>
            <dt>Abstained</dt>
            <dd>{counts.abstained}</dd>
          </div>
          <div>
            <dt>Failed</dt>
            <dd>{counts.failed}</dd>
          </div>
          <div>
            <dt>Median processing</dt>
            <dd>{counts.median === null ? "—" : counts.median + " ms"}</dd>
          </div>
        </dl>
        <p>
          <small>
            Accuracy is not shown here. Only labelled evaluation runs produce
            accuracy statistics, with coverage and incorrect-acceptance counts.
          </small>
        </p>
      </section>

      <section className="card" id="bill-upload" tabIndex={-1}>
        <h2>Upload a bill or receipt</h2>
        <p className="muted">
          For this demo, use synthetic or public examples only. Keep personal
          IDs, bank details and medical records out of uploads.
        </p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            const formElement = event.currentTarget;
            if (!file || !project) return;
            void runAction(async () => {
              if (status && file.size > status.max_upload_bytes) {
                throw new Error(
                  "This file exceeds the configured upload limit of " +
                    status.max_upload_bytes +
                    " bytes.",
                );
              }
              const form = new FormData();
              form.append("project_id", project);
              form.append("file", file);
              const job = await apiUpload<DocumentJob>("/documents", form);
              setFile(null);
              setReviewNote("");
              setCorrectedValue("");
              setCorrectedCurrency("INR");
              setZoom(1);
              setPageNumber(1);
              setFilter("");
              formElement.reset();
              setNotice("Document queued for Patram verification.");
              await refresh();
              await refreshDetail(job.id);
            });
          }}
        >
          <label>
            Project
            <select
              aria-label="Document project"
              disabled={busy}
              value={project}
              onChange={(event) => {
                refreshVersion.current += 1;
                selectionVersion.current += 1;
                setFile(null);
                setCorrectedValue("");
                setCorrectedCurrency("INR");
                setReviewNote("");
                setNotice("");
                setFilter("");
                setZoom(1);
                setProject(event.target.value);
                setSelected(null);
                setJobs([]);
                setPageNumber(1);
              }}
              required
            >
              {projects.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Document (PNG, JPEG or PDF)
            <input
              type="file"
              key={project}
              disabled={busy}
              accept="image/png,image/jpeg,application/pdf,.png,.jpg,.jpeg,.pdf"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              required
            />
          </label>
          <button disabled={busy || !file || !project || !status?.enabled}>
            {busy ? "Uploading…" : "Upload and verify"}
          </button>
          <small>
            Maximum{" "}
            {status ? status.max_upload_bytes.toLocaleString() : "10,000,000"}{" "}
            bytes and {status?.max_pages ?? 5} PDF pages. The original document
            is stored separately from model output and human corrections.
          </small>
        </form>
      </section>

      <div className="sandbox-columns">
        <section aria-label="Processed documents" className="card">
          <div className="row">
            <h2>Documents</h2>
            <label>
              Filter
              <select
                aria-label="Filter documents"
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              >
                <option value="">All statuses</option>
                <option value="REVIEW">Needs review</option>
                <option value="ACCEPT">Accepted</option>
                <option value="ABSTAIN">Abstained</option>
                <option value="queued">Queued</option>
                <option value="running">Running</option>
                <option value="succeeded">Completed</option>
                <option value="failed">Failed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </label>
          </div>
          {!visibleJobs.length && (
            <p>
              {filter
                ? "No documents match this filter."
                : "No documents in this project yet."}
            </p>
          )}
          {visibleJobs.map((job) => (
            <button
              key={job.id}
              type="button"
              className="sandbox-task quiet"
              aria-pressed={selected?.id === job.id}
              disabled={busy}
              onClick={() =>
                void runAction(async () => {
                  selectionVersion.current += 1;
                  setZoom(1);
                  setCorrectedCurrency(job.decision_currency ?? "INR");
                  setPageNumber(1);
                  setCorrectedValue("");
                  setReviewNote("");
                  setSelected(null);
                  await refreshDetail(job.id);
                })
              }
            >
              <strong>{job.original_filename}</strong>
              <span>
                {job.status.replaceAll("_", " ")} ·{" "}
                <DecisionBadge status={job.decision_status} />
              </span>
              <small>{when(job.created_at)}</small>
            </button>
          ))}
        </section>

        <section aria-label="Document review workspace" className="card">
          <h2>Review workspace</h2>
          {!selected ? (
            <p>Select a document to inspect its evidence and decision.</p>
          ) : (
            <>
              <div className="row">
                <h3>{selected.original_filename}</h3>
                <DecisionBadge status={selected.decision_status} />
              </div>
              <p>
                <small>
                  Run ID: <code>{selected.id}</code> · {selected.page_count}{" "}
                  page
                  {selected.page_count === 1 ? "" : "s"}
                </small>
              </p>
              {selected.error && (
                <p role="alert" className="error">
                  {selected.error}
                </p>
              )}
              {selected.page_count > 0 && (
                <div className="document-viewer">
                  <div className="actions">
                    <button
                      type="button"
                      className="secondary"
                      onClick={() =>
                        setZoom((value) => Math.max(0.75, value - 0.25))
                      }
                      aria-label="Zoom out"
                    >
                      Zoom out
                    </button>
                    <button
                      type="button"
                      className="secondary"
                      onClick={() =>
                        setZoom((value) => Math.min(2.5, value + 0.25))
                      }
                      aria-label="Zoom in"
                    >
                      Zoom in
                    </button>
                    <span role="status">Zoom {Math.round(zoom * 100)}%</span>
                    {selected.page_count > 1 && (
                      <>
                        <button
                          type="button"
                          className="secondary"
                          disabled={pageNumber <= 1}
                          onClick={() => setPageNumber((value) => value - 1)}
                        >
                          Previous page
                        </button>
                        <span>
                          Page {pageNumber} of {selected.page_count}
                        </span>
                        <button
                          type="button"
                          className="secondary"
                          disabled={pageNumber >= selected.page_count}
                          onClick={() => setPageNumber((value) => value + 1)}
                        >
                          Next page
                        </button>
                      </>
                    )}
                  </div>
                  <div className="document-image-wrap">
                    <img
                      src={
                        "/api/documents/" + selected.id + "/pages/" + pageNumber
                      }
                      alt={`Document page ${pageNumber} of ${selected.page_count}`}
                      style={{ width: `${zoom * 100}%` }}
                    />
                  </div>
                </div>
              )}

              {selected.decision_reason && (
                <div className="document-decision">
                  <h4>Decision reason</h4>
                  <p>{selected.decision_reason}</p>
                </div>
              )}

              <h4>Extracted fields</h4>
              {!selected.extractions.length ? (
                <p>No extracted fields.</p>
              ) : (
                <div className="document-table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Field</th>
                        <th>Raw value</th>
                        <th>Normalized</th>
                        <th>Evidence</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selected.extractions.map((item) => (
                        <tr key={item.id}>
                          <td>{item.field_name}</td>
                          <td>{item.raw_value ?? "—"}</td>
                          <td>
                            {item.normalized_value
                              ? `${item.normalized_value} ${item.currency ?? ""}`
                              : "—"}
                          </td>
                          <td>{item.evidence_text ?? "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <h4>Verification checks</h4>
              {!selected.checks.length ? (
                <p>No checks recorded.</p>
              ) : (
                <ul className="document-checks">
                  {selected.checks.map((check) => (
                    <li key={check.id}>
                      <span className={"status " + check.status}>
                        {check.status.replaceAll("_", " ")}
                      </span>{" "}
                      <strong>{check.code}</strong> — {check.message}
                    </li>
                  ))}
                </ul>
              )}

              <h4>Raw Patram reads</h4>
              {!selected.reads.length ? (
                <p>No model reads recorded.</p>
              ) : (
                selected.reads.map((read) => (
                  <details key={read.id}>
                    <summary>
                      {read.phase} read · page {read.page_number} ·{" "}
                      {read.model_id} @ {read.model_revision} ·{" "}
                      {read.latency_ms} ms
                    </summary>
                    <pre>{read.raw_response}</pre>
                    {read.parse_error && (
                      <p className="error">{read.parse_error}</p>
                    )}
                  </details>
                ))
              )}

              <h4>Human review</h4>
              {!latestDecision ? (
                <p>No automatic decision is available to review.</p>
              ) : latestReview ? (
                <p>
                  Reviewed: <strong>{latestReview.action}</strong>
                  {latestReview.corrected_value
                    ? ` → ${latestReview.corrected_value} ${latestReview.corrected_currency ?? ""}`
                    : ""}
                  {latestReview.note ? ` — ${latestReview.note}` : ""}
                </p>
              ) : (
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    void runAction(async () => {
                      await api(
                        "/documents/" + selected.id + "/review",
                        "POST",
                        {
                          decision_id: latestDecision.id,
                          action: "correct",
                          corrected_value: correctedValue,
                          corrected_currency: correctedCurrency,
                          note: reviewNote,
                        },
                      );
                      await refreshDetail(selected.id);
                      setNotice(
                        "Correction recorded separately from the automatic decision.",
                      );
                    });
                  }}
                >
                  <label>
                    Corrected final total
                    <input
                      value={correctedValue}
                      onChange={(event) =>
                        setCorrectedValue(event.target.value)
                      }
                      placeholder="e.g. 1,234.00"
                      maxLength={200}
                    />
                  </label>
                  <label>
                    Corrected currency
                    <input
                      value={correctedCurrency}
                      onChange={(event) =>
                        setCorrectedCurrency(event.target.value)
                      }
                      maxLength={12}
                    />
                  </label>
                  <label>
                    Review note
                    <input
                      value={reviewNote}
                      onChange={(event) => setReviewNote(event.target.value)}
                      maxLength={2000}
                    />
                  </label>
                  <div className="actions">
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy}
                      onClick={() =>
                        void runAction(async () => {
                          await api(
                            "/documents/" + selected.id + "/review",
                            "POST",
                            {
                              decision_id: latestDecision.id,
                              action: "accept",
                              note: reviewNote,
                            },
                          );
                          await refreshDetail(selected.id);
                          setNotice("Human acceptance recorded.");
                        })
                      }
                    >
                      Accept decision
                    </button>
                    <button
                      type="button"
                      className="quiet danger"
                      disabled={busy}
                      onClick={() =>
                        void runAction(async () => {
                          await api(
                            "/documents/" + selected.id + "/review",
                            "POST",
                            {
                              decision_id: latestDecision.id,
                              action: "reject",
                              note: reviewNote,
                            },
                          );
                          await refreshDetail(selected.id);
                          setNotice("Rejection recorded.");
                        })
                      }
                    >
                      Reject decision
                    </button>
                    <button disabled={busy || !correctedValue.trim()}>
                      Save correction
                    </button>
                  </div>
                </form>
              )}

              <div className="actions">
                <a
                  href={"/api/documents/" + selected.id + "/original"}
                  download={selected.original_filename}
                >
                  Download original
                </a>
                <a
                  href={"/api/documents/" + selected.id + "/export"}
                  download={`document-${selected.id}.json`}
                >
                  Export evidence JSON
                </a>
                {ACTIVE.has(selected.status) && (
                  <button
                    type="button"
                    className="quiet danger"
                    disabled={busy}
                    onClick={() =>
                      void runAction(async () => {
                        await api(
                          "/documents/" + selected.id + "/cancel",
                          "POST",
                        );
                        await refreshDetail(selected.id);
                        await refresh();
                      })
                    }
                  >
                    Cancel processing
                  </button>
                )}
              </div>

              <h4>Audit history</h4>
              {!selected.reviews.length ? (
                <p>No human reviews yet.</p>
              ) : (
                <ul>
                  {selected.reviews.map((review) => (
                    <li key={review.id}>
                      {when(review.created_at)} · {review.action}
                      {review.corrected_value
                        ? ` → ${review.corrected_value} ${review.corrected_currency ?? ""}`
                        : ""}
                      {review.note ? ` — ${review.note}` : ""}
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
