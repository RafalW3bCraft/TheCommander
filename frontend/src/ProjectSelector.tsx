import { useState } from "react";
import { api } from "./api";
import type { components } from "./api-schema";

export type Project = components["schemas"]["ProjectView"];
export function ProjectSelector({
  projects,
  selected,
  onSelect,
  onSaved,
}: {
  projects: Project[];
  selected: string;
  onSelect: (id: string) => void;
  onSaved: () => Promise<void>;
}) {
  const [editing, setEditing] = useState<"create" | "rename" | null>(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState<number | null>(null);
  const current = projects.find((p) => p.id === selected);
  return (
    <div className="project-context">
      <div className="toolbar">
        <label>
          Project
          <select
            aria-label="Project"
            value={selected}
            disabled={!projects.length || busy || !!editing || confirmingDelete}
            onChange={(e) => onSelect(e.target.value)}
          >
            {!projects.length && <option value="">Loading projects…</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
                {p.is_default ? " · default" : ""}
              </option>
            ))}
          </select>
        </label>
        <button
          className="secondary"
          disabled={busy || !!editing || confirmingDelete}
          onClick={() => {
            setName("");
            setError("");
            setEditing("create");
          }}
        >
          New project
        </button>
        <button
          className="quiet"
          disabled={!current || busy || !!editing || confirmingDelete}
          onClick={() => {
            setName(current!.name);
            setRevision(current!.revision);
            setError("");
            setEditing("rename");
          }}
        >
          Rename project
        </button>
        {current && !current.is_default && (
          <button
            className="quiet danger"
            disabled={busy || !!editing || confirmingDelete}
            onClick={() => {
              setError("");
              setConfirmingDelete(true);
            }}
          >
            Delete project
          </button>
        )}
      </div>
      {!editing && !confirmingDelete && error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {confirmingDelete && current && (
        <form
          className="project-editor"
          onSubmit={(e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            void (async () => {
              try {
                await api(
                  `/projects/${selected}?revision=${current.revision}`,
                  "DELETE",
                );
                const fallback =
                  projects.find((project) => project.is_default)?.id ?? "";
                setConfirmingDelete(false);
                onSelect(fallback);
                await onSaved();
              } catch (error) {
                setError(
                  error instanceof Error
                    ? error.message
                    : "Project could not be deleted.",
                );
              } finally {
                setBusy(false);
              }
            })();
          }}
        >
          <p>
            Delete “{current.name}” permanently? Projects with conversations,
            runs, schedules, memory, sandbox jobs or index records are blocked
            from deletion.
          </p>
          {error && (
            <p id="project-delete-error" className="error" role="alert">
              {error}
            </p>
          )}
          <div className="actions">
            <button className="danger" disabled={busy}>
              Confirm delete {current.name}
            </button>
            <button
              type="button"
              className="quiet"
              disabled={busy}
              onClick={() => {
                setConfirmingDelete(false);
                setError("");
              }}
            >
              Cancel delete
            </button>
          </div>
        </form>
      )}
      {editing && (
        <form
          className="project-editor"
          onSubmit={(e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            void (async () => {
              try {
                const project = await api<Project>(
                  editing === "create" ? "/projects" : `/projects/${selected}`,
                  editing === "create" ? "POST" : "PATCH",
                  editing === "create" ? { name } : { name, revision },
                );
                onSelect(project.id);
                setEditing(null);
                try {
                  await onSaved();
                } catch (refreshError) {
                  setError(
                    "Saved, but the project list could not refresh. Reload before another change." +
                      (refreshError instanceof Error
                        ? " " + refreshError.message
                        : ""),
                  );
                }
              } catch (error) {
                setError(
                  error instanceof Error
                    ? error.message
                    : "Project could not be saved.",
                );
                // Keep the original revision on conflicts. Never silently retry stale edits.
              } finally {
                setBusy(false);
              }
            })();
          }}
        >
          <label>
            Project name
            <input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              maxLength={120}
              aria-describedby={error ? "project-error" : undefined}
            />
          </label>
          {error && (
            <p id="project-error" className="error" role="alert">
              {error}
            </p>
          )}
          <div className="actions">
            <button disabled={busy}>
              {editing === "create" ? "Create project" : "Save project name"}
            </button>
            <button
              type="button"
              className="quiet"
              disabled={busy}
              onClick={() => {
                setEditing(null);
                void onSaved().catch((error) =>
                  setError(
                    error instanceof Error
                      ? error.message
                      : "Projects could not be refreshed.",
                  ),
                );
              }}
            >
              Cancel project edit
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
