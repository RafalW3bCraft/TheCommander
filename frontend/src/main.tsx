import { SandboxPage } from "./SandboxPage";
import { Attribution, PoliciesPage } from "./PoliciesPage";
import { AccountPage, type Account } from "./AccountPage";
import { MemorySearch } from "./MemorySearch";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  api,
  ApiError,
  setCSRF,
  when,
  type User,
  type Budget,
  type WorkerStatus,
  type Memory,
  type Run,
  type Detail,
  type Connection,
  type Skill,
  type Schedule,
  type Action,
  type Conversation,
  type Message,
} from "./api";
import "./style.css";
import { SettingsPage } from "./SettingsPage";
import { useRunEvents } from "./useRunEvents";
import { SafeMarkdown } from "./SafeMarkdown";
import { ProjectSelector, type Project } from "./ProjectSelector";
import { DictationButton, SpeakReplyButton } from "./VoiceControls";
import { humanConnectionStatus } from "./voice";
import type { components } from "./api-schema";
function localInputTime(value: string | null | undefined) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}
type Job = (fn: () => Promise<unknown>) => Promise<void>;
function useJob() {
  const [error, setError] = useState("");
  const [pending, setPending] = useState(0);
  const run: Job = useCallback(async (fn) => {
    setPending((count) => count + 1);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setPending((count) => count - 1);
    }
  }, []);
  const clearError = useCallback(() => setError(""), []);
  return { error, busy: pending > 0, run, clearError };
}
function ErrorBox({ error }: { error: string }) {
  return error ? (
    <div role="alert" className="error">
      {error}
    </div>
  ) : null;
}
function Status({ value, label }: { value: string; label?: string }) {
  return (
    <span className={"status " + value}>
      {label ?? value.replaceAll("_", " ")}
    </span>
  );
}
function App() {
  const [user, setUser] = useState<User | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [ready, setReady] = useState(false);
  const [page, setPage] = useState("Assistant");
  const [bootstrap, setBootstrap] = useState(false);
  const [register, setRegister] = useState(false);
  const [legal, setLegal] = useState(false);
  const content = useRef<HTMLElement>(null);
  const signOut = useCallback(() => {
    setCSRF("");
    setUser(null);
    setAccount(null);
    setLegal(false);
    setPage("Assistant");
  }, []);
  useEffect(() => {
    if (!user) return;
    let active = true;
    void api<Account>("/account")
      .then((value) => {
        if (active) setAccount(value);
      })
      .catch(() => {
        /* Account controls show a retry; authority stays on the server. */
      });
    return () => {
      active = false;
    };
  }, [user]);
  useEffect(() => {
    if (user) content.current?.focus();
  }, [page, user]);
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem("commander-theme") === "light"
        ? "light"
        : "dark";
    } catch {
      return "dark";
    }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("commander-theme", theme);
    } catch {
      /* storage may be unavailable */
    }
  }, [theme]);
  useEffect(() => {
    const expired = signOut;
    window.addEventListener("commander-session-expired", expired);
    return () =>
      window.removeEventListener("commander-session-expired", expired);
  }, [signOut]);

  const { run: runJob, ...job } = useJob();
  useEffect(() => {
    void (async () => {
      try {
        const status = await api<{ bootstrap_required: boolean }>(
          "/auth/status",
        );
        setBootstrap(status.bootstrap_required);
        try {
          const me = await api<User>("/auth/me");
          setCSRF(me.csrf);
          setUser(me);
        } catch (error) {
          if (!(error instanceof ApiError) || error.status !== 401) throw error;
        }
      } catch (e) {
        await runJob(async () => {
          throw e;
        });
      } finally {
        setReady(true);
      }
    })();
  }, [runJob]);
  if (!ready)
    return (
      <main>
        <p role="status">Loading TheCommander…</p>
      </main>
    );
  if (!user && legal)
    return (
      <main className="login policies-login">
        <button className="quiet" onClick={() => setLegal(false)}>
          Back to sign in
        </button>
        <PoliciesPage standalone />
        <Attribution />
      </main>
    );
  if (!user)
    return (
      <main className="login">
        <p className="eyebrow">THECOMMANDER</p>
        <h1>
          {bootstrap
            ? "Your personal engineering assistant"
            : register
              ? "Create your private account"
              : "Welcome back"}
        </h1>
        <p>
          Your memory stays in your database. Selected context goes to your
          selected inference provider; research queries go to Tavily.
        </p>
        <ErrorBox error={job.error} />
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            void runJob(async () => {
              const body = {
                username: String(form.get("username")),
                password: String(form.get("password")),
                ...(bootstrap ? { token: String(form.get("token")) } : {}),
                ...(register && !bootstrap
                  ? { invitation: String(form.get("invitation")) }
                  : {}),
              };
              const me = await api<User>(
                bootstrap
                  ? "/auth/bootstrap"
                  : register
                    ? "/auth/register"
                    : "/auth/login",
                "POST",
                body,
              );
              setCSRF(me.csrf);
              setUser(me);
              setBootstrap(false);
              setRegister(false);
            });
          }}
        >
          <label>
            Username
            <input
              name="username"
              autoComplete="username"
              required
              maxLength={80}
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={
                bootstrap || register ? "new-password" : "current-password"
              }
              minLength={12}
              maxLength={256}
              required
            />
          </label>
          {bootstrap && (
            <>
              <label>
                Bootstrap token
                <input
                  name="token"
                  type="password"
                  required
                  minLength={32}
                  maxLength={200}
                  aria-describedby="bootstrap-help"
                />
              </label>
              <small id="bootstrap-help">
                On Render, open the web service’s Environment page and copy
                BOOTSTRAP_TOKEN. For local setup, use .env.runtime. Keep this
                token private.
              </small>
            </>
          )}
          {register && !bootstrap && (
            <>
              <label>
                Invitation token
                <input
                  name="invitation"
                  type="password"
                  required
                  maxLength={200}
                  autoComplete="off"
                  aria-describedby="invitation-help"
                />
              </label>
              <small id="invitation-help">
                Use the one-time token sent privately by the operator. Public
                registration is closed.
              </small>
            </>
          )}
          <button disabled={job.busy}>
            {job.busy
              ? "Please wait…"
              : bootstrap
                ? "Create owner account"
                : register
                  ? "Create private account"
                  : "Sign in"}
          </button>
        </form>
        {!bootstrap && (
          <button
            className="quiet"
            disabled={job.busy}
            onClick={() => setRegister(!register)}
          >
            {register ? "Back to sign in" : "Register with invitation"}
          </button>
        )}
        <button className="quiet" onClick={() => setLegal(true)}>
          Policies &amp; legal
        </button>
        <Attribution />
      </main>
    );
  return (
    <div className="shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <aside>
        <a
          className="brand"
          href="#assistant"
          onClick={() => setPage("Assistant")}
        >
          TheCommander<span>Personal engineering assistant</span>
        </a>
        <nav aria-label="Primary">
          {[
            "Assistant",
            "Sandbox",
            "Run code",
            "Use browser",
            "Memory",
            "Skills",
            "Settings",
            "Activity",
            "Account",
            "Policies",
          ].map((p) => (
            <button
              key={p}
              aria-current={page === p ? "page" : undefined}
              onClick={() => setPage(p)}
            >
              {p}
            </button>
          ))}
        </nav>
        <button
          className="quiet theme-toggle"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          Use {theme === "dark" ? "light" : "dark"} theme
        </button>
        <div className="owner">
          <span>{user.username}</span>
          <button
            className="quiet"
            onClick={() =>
              void runJob(async () => {
                await api("/auth/logout", "POST");
                signOut();
              })
            }
          >
            Sign out
          </button>
        </div>
      </aside>
      <main id="main-content" tabIndex={-1} ref={content}>
        <ErrorBox error={job.error} />
        <header>
          <p className="eyebrow">YOUR WORK, WITH CONTINUITY</p>
          <h1>{page}</h1>
        </header>
        {page === "Assistant" ? (
          <Today />
        ) : ["Sandbox", "Run code", "Use browser"].includes(page) ? (
          <SandboxPage
            key={page}
            initialKind={page === "Use browser" ? "browser" : "code"}
          />
        ) : page === "Account" ? (
          <AccountPage
            account={account}
            onAccount={setAccount}
            onSession={setUser}
            onSignOut={signOut}
          />
        ) : page === "Memory" ? (
          <MemoryPage />
        ) : page === "Skills" ? (
          <SkillsPage />
        ) : page === "Settings" ? (
          <SettingsPage
            connections={
              <ConnectionsPage isOperator={account?.role === "operator"} />
            }
            openMemory={() => setPage("Memory")}
          />
        ) : page === "Policies" ? (
          <PoliciesPage />
        ) : (
          <Activity />
        )}
        <Attribution />
      </main>
    </div>
  );
}
function MemoryPage() {
  const [items, setItems] = useState<Memory[]>([]);
  const [query, setQuery] = useState("");
  const [memoryProjects, setMemoryProjects] = useState<Project[]>([]);
  useEffect(() => {
    void api<Project[]>("/projects")
      .then(setMemoryProjects)
      .catch(() => {});
  }, []);
  const [editing, setEditing] = useState<Memory | null>(null);
  const [loading, setLoading] = useState(true);
  const refreshVersion = useRef(0);
  const queryRef = useRef("");
  const { run: runJob, ...job } = useJob();
  const refresh = useCallback(async () => {
    const version = ++refreshVersion.current;
    try {
      const result = await api<Memory[]>(
        "/memory?q=" + encodeURIComponent(queryRef.current),
      );
      if (version === refreshVersion.current) setItems(result);
    } finally {
      if (version === refreshVersion.current) setLoading(false);
    }
  }, []);
  useEffect(() => {
    void runJob(refresh);
  }, [query, refresh, runJob]);
  return (
    <>
      <p>
        Preferences you can inspect, correct, and remove. Explicit preferences
        take precedence over inferred ones.
      </p>
      <ErrorBox error={job.error} />
      <MemorySearch projects={memoryProjects} />
      <div className="toolbar">
        <label>
          Search memory
          <input
            value={query}
            onChange={(e) => {
              queryRef.current = e.target.value;
              ++refreshVersion.current;
              setQuery(e.target.value);
            }}
          />
        </label>
        <button
          className="secondary"
          onClick={() =>
            void runJob(async () => {
              const data = await api<Memory[]>("/memory/export");
              const url = URL.createObjectURL(
                new Blob([JSON.stringify(data, null, 2)], {
                  type: "application/json",
                }),
              );
              const a = document.createElement("a");
              a.href = url;
              a.download = "thecommander-memory.json";
              a.click();
              URL.revokeObjectURL(url);
            })
          }
        >
          Export memory
        </button>
      </div>
      <section>
        <h2>{editing ? "Correct memory" : "Remember something"}</h2>
        <form
          key={editing?.id || "new"}
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const form = e.currentTarget;
            void runJob(async () => {
              const body = {
                key: String(f.get("key")),
                content: String(f.get("content")),
                kind: editing?.kind || "explicit",
                project_id: editing
                  ? editing.project_id
                  : String(f.get("project_id") || "") || null,
                expires_at: f.get("expires_at")
                  ? new Date(String(f.get("expires_at"))).toISOString()
                  : null,
                ...(editing ? { revision: editing.revision } : {}),
              };
              await api(
                "/memory" + (editing ? "/" + editing.id : ""),
                editing ? "PUT" : "POST",
                body,
              );
              setEditing(null);
              form.reset();
              await refresh();
            });
          }}
        >
          <label>
            Memory scope
            <select
              name="project_id"
              aria-label="Memory scope"
              defaultValue={editing?.project_id ?? ""}
              disabled={!!editing}
            >
              <option value="">Owner-wide preference</option>
              {memoryProjects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Preference or fact
            <input
              name="key"
              defaultValue={editing?.key}
              placeholder="Briefing format"
              required
              maxLength={200}
            />
          </label>
          <label>
            What should I remember?
            <textarea
              name="content"
              defaultValue={editing?.content}
              placeholder="Keep my engineering briefings short and cite sources."
              required
              maxLength={10000}
            />
          </label>
          <label>
            Memory expiry (optional, your browser’s local time)
            <input
              name="expires_at"
              type="datetime-local"
              defaultValue={localInputTime(editing?.expires_at)}
            />
          </label>
          <div className="actions">
            <button disabled={job.busy}>
              {editing ? "Save correction" : "Save memory"}
            </button>
            {editing && (
              <button
                type="button"
                className="quiet"
                disabled={job.busy}
                onClick={() => setEditing(null)}
              >
                Cancel edit
              </button>
            )}
          </div>
        </form>
      </section>
      {loading ? (
        <p role="status">Loading memory…</p>
      ) : items.length === 0 ? (
        <p className="empty">
          No memories match. Save a useful preference above.
        </p>
      ) : (
        items.map((item) => (
          <article key={item.id}>
            <div className="row">
              <h3>{item.key}</h3>
              <Status value={item.kind} />
            </div>
            <p className="prose">{item.content}</p>
            <small>
              {item.project_id
                ? (memoryProjects.find((p) => p.id === item.project_id)?.name ??
                  "Project")
                : "Owner-wide"}{" "}
              · {item.source} · Updated {when(item.updated_at)} · Revision{" "}
              {item.revision}
            </small>
            <div className="actions">
              <button
                className="quiet"
                disabled={job.busy}
                onClick={() => setEditing(item)}
              >
                Edit {item.key}
              </button>
              <button
                className="quiet danger"
                disabled={job.busy}
                onClick={() =>
                  void runJob(async () => {
                    await api("/memory/" + item.id, "DELETE");
                    if (editing?.id === item.id) setEditing(null);
                    await refresh();
                  })
                }
              >
                Delete {item.key}
              </button>
            </div>
          </article>
        ))
      )}
    </>
  );
}
function Composer({
  skill = "conversation",
  onCreated,
  conversation,
  project,
}: {
  skill?: string;
  project?: string;
  onCreated: (run: Run) => void;
  conversation?: string;
}) {
  const { run: runJob, ...job } = useJob();
  const [prompt, setPrompt] = useState("");
  const dictationBase = useRef("");
  const [listening, setListening] = useState(false);
  const [mode, setMode] = useState<components["schemas"]["RunView"]["mode"]>(
    skill === "conversation" ? "ask" : "automate",
  );
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const form = e.currentTarget;
        const text = prompt.trim();
        if (!text) return;
        void runJob(async () => {
          const run = await api<Run>("/runs", "POST", {
            skill,
            mode,
            ...(project ? { project_id: project } : {}),
            prompt: text,
            ...(conversation ? { conversation_id: conversation } : {}),
          });
          form.reset();
          setPrompt("");
          dictationBase.current = "";
          onCreated(run);
        });
      }}
    >
      <ErrorBox error={job.error} />
      {skill === "conversation" && (
        <label>
          Mode
          <select
            aria-label="Mode"
            value={mode}
            onChange={(e) =>
              setMode(
                e.target.value as components["schemas"]["RunView"]["mode"],
              )
            }
            aria-describedby="mode-description"
          >
            <option value="ask">Ask</option>
            <option value="plan">Plan</option>
            <option value="research">Research</option>
            <option value="build" disabled>
              Build · sandbox unavailable
            </option>
            <option value="review" disabled>
              Review · sandbox unavailable
            </option>
            <option value="automate">Automate</option>
          </select>
          <small id="mode-description">
            {mode === "ask"
              ? "Answer from permitted context without executing tools."
              : mode === "plan"
                ? "Inspect permitted sources and save a plan without carrying it out."
                : mode === "research"
                  ? "Gather evidence with read-only tools."
                  : "Execute configured workflows. External writes require approval."}
          </small>
        </label>
      )}
      <label>
        {conversation
          ? "Continue this conversation"
          : "What needs your attention?"}
        <textarea
          name="prompt"
          aria-label={
            conversation
              ? "Continue this conversation"
              : "What needs your attention?"
          }
          placeholder="Help me choose the next step for my project…"
          required
          maxLength={8000}
          value={prompt}
          onChange={(e) => {
            setPrompt(e.target.value);
            if (listening) dictationBase.current = e.target.value;
          }}
        />
      </label>
      <DictationButton
        disabled={job.busy}
        onListeningChange={(next) => {
          setListening(next);
          if (next) dictationBase.current = prompt.replace(/\s+$/, "");
        }}
        onTranscript={(text, final) => {
          const base = dictationBase.current;
          const combined = (base ? base + " " : "") + text;
          setPrompt(combined);
          if (final) dictationBase.current = combined;
        }}
      />
      <button disabled={job.busy || !prompt.trim()}>
        {job.busy ? "Queuing…" : "Run task"}
      </button>
      <small>
        Runs continue in the background. External writes always need your exact
        approval. Dictation only fills this prompt; it never enables sandbox or
        browser tools.
      </small>
    </form>
  );
}
function Today() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState("");
  const projectRef = useRef("");
  const refreshVersion = useRef(0);
  const [runs, setRuns] = useState<Run[]>([]);
  const [worker, setWorker] = useState<WorkerStatus | null>(null);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversation, setConversation] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const { run: runJob, clearError, ...job } = useJob();
  const refreshProjects = useCallback(async () => {
    const result = await api<Project[]>("/projects");
    setProjects(result);
    if (!projectRef.current) {
      const initial =
        result.find((p) => p.is_default)?.id || result[0]?.id || "";
      projectRef.current = initial;
      setProject(initial);
    }
  }, []);
  useEffect(() => {
    void runJob(refreshProjects);
  }, [refreshProjects, runJob]);
  const refresh = useCallback(async () => {
    if (!project) return;
    const version = ++refreshVersion.current;
    const [r, w, c, b] = await Promise.all([
      api<Run[]>("/runs?project_id=" + encodeURIComponent(project)),
      api<WorkerStatus>("/worker"),
      api<Conversation[]>(
        "/conversations?project_id=" + encodeURIComponent(project),
      ),
      api<Budget>("/budgets"),
    ]);
    if (version !== refreshVersion.current || projectRef.current !== project)
      return;
    setRuns(r);
    setWorker(w);
    setConversations(c);
    setBudget(b);
    clearError();
  }, [project, clearError]);
  const selectProject = (id: string) => {
    if (id === projectRef.current) return;
    projectRef.current = id;
    ++refreshVersion.current;
    setProject(id);
    setConversation("");
    setConversations([]);
    setMessages([]);
    setSelected(null);
    setRuns([]);
  };
  useEffect(() => {
    void runJob(refresh);
    const id = setInterval(
      () =>
        void refresh().catch(
          (e) =>
            void runJob(async () => {
              throw e;
            }),
        ),
      5000,
    );
    return () => clearInterval(id);
  }, [refresh, runJob]);
  const selectedStatus = runs.find((run) => run.id === selected)?.status;
  const messagesConversation = useRef("");
  useEffect(() => {
    let active = true;
    if (messagesConversation.current !== conversation) {
      messagesConversation.current = conversation;
      setMessages([]);
    }
    if (conversation)
      void runJob(async () => {
        const history = await api<Message[]>(
          "/conversations/" + conversation + "/messages",
        );
        if (active) setMessages(history);
      });
    return () => {
      active = false;
    };
  }, [conversation, selectedStatus, runJob]);
  return (
    <>
      <ErrorBox error={job.error} />
      <ProjectSelector
        projects={projects}
        selected={project}
        onSelect={selectProject}
        onSaved={refreshProjects}
      />
      {worker && !worker.online && (
        <div className="notice" role="status">
          Worker offline. Queued tasks will wait until it returns. Last seen{" "}
          {when(worker.last_seen)}.
        </div>
      )}
      <section>
        <div className="row">
          <h2>A clear next step</h2>
          {worker && (
            <Status
              value={worker.online ? "worker online" : "worker offline"}
            />
          )}
        </div>
        <label>
          Conversation
          <select
            aria-label="Conversation"
            value={conversation}
            onChange={(e) => {
              setMessages([]);
              setConversation(e.target.value);
            }}
          >
            <option value="">New conversation</option>
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        </label>
        {messages.map((m) => (
          <div className="message" key={m.id}>
            <strong>{m.role === "user" ? "You" : "TheCommander"}</strong>
            <SafeMarkdown text={m.content} />
            {m.role !== "user" && <SpeakReplyButton text={m.content} />}
          </div>
        ))}
        {project && (
          <Composer
            key={project + ":" + conversation}
            project={project}
            conversation={conversation || undefined}
            onCreated={(r) => {
              if (projectRef.current !== project) return;
              setSelected(r.id);
              setConversation(r.conversation_id || "");
              void runJob(refresh);
            }}
          />
        )}
        {conversation && (
          <button
            className="quiet danger"
            onClick={() =>
              void runJob(async () => {
                await api("/conversations/" + conversation, "DELETE");
                setConversation("");
                await refresh();
              })
            }
          >
            Delete conversation
          </button>
        )}
      </section>
      {budget && (
        <details>
          <summary>Usage and limits</summary>
          <p>
            Up to {budget.max_steps} model steps and {budget.max_run_seconds}{" "}
            seconds per run. Daily limits: {budget.max_daily_runs} runs and{" "}
            {budget.max_daily_tokens.toLocaleString()} tokens.
          </p>
          <p>
            Daily spending cap:{" "}
            {budget.daily_spend_limit_usd === null
              ? "not configured"
              : "$" + budget.daily_spend_limit_usd}
            .
          </p>
          <p>
            Latest inference:{" "}
            {budget.usage.length
              ? `${budget.usage[0].tokens?.total_tokens ?? "unknown"} tokens; cost ${budget.usage[0].cost_usd === null ? "unknown" : "$" + budget.usage[0].cost_usd.toFixed(6)}`
              : "no recorded inference"}
            .
          </p>
        </details>
      )}
      <h2>Recent work</h2>
      <RunList runs={runs.slice(0, 6)} select={setSelected} />
      {selected && (
        <RunDetail
          key={selected}
          id={selected}
          close={() => setSelected(null)}
        />
      )}
      <SchedulePanel key={project} project={project} />
    </>
  );
}
function RunList({
  runs,
  select,
}: {
  runs: Run[];
  select: (id: string) => void;
}) {
  return runs.length ? (
    <div className="run-list">
      {runs.map((r) => (
        <button className="run-item" key={r.id} onClick={() => select(r.id)}>
          <span>
            <strong>{r.prompt}</strong>
            <small>
              {r.skill} · {when(r.created_at)}
            </small>
          </span>
          <Status value={r.status} />
        </button>
      ))}
    </div>
  ) : (
    <p className="empty">No runs yet. Start a task to see its progress here.</p>
  );
}
function ActionCard({
  action,
  refresh,
  runId,
}: {
  action: Action;
  refresh: () => Promise<void>;
  runId: string;
}) {
  const { run: runJob, ...job } = useJob();
  const [edit, setEdit] = useState(false);
  return (
    <article className="approval">
      <div className="row">
        <h3>GitHub issue · {action.arguments.repository}</h3>
        <Status value={action.status} />
      </div>
      <ErrorBox error={job.error} />
      {edit ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            void runJob(async () => {
              await api("/actions/" + action.id, "PUT", {
                title: String(f.get("title")),
                body: String(f.get("body")),
              });
              setEdit(false);
              await refresh();
            });
          }}
        >
          <label>
            Issue title
            <input
              name="title"
              defaultValue={action.arguments.title}
              required
              maxLength={200}
            />
          </label>
          <label>
            Issue body
            <textarea
              name="body"
              defaultValue={action.arguments.body}
              required
              maxLength={12000}
            />
          </label>
          <button disabled={job.busy}>Save and require new approval</button>
        </form>
      ) : (
        <>
          <h4>{action.arguments.title}</h4>
          <p className="prose">
            {action.arguments.body +
              "\n\n" +
              action.arguments.correlation_marker}
          </p>
        </>
      )}
      <small>
        Approval expires {when(action.expires_at)}. The preview includes the
        unique marker used to find the issue if its response is lost.
      </small>
      <div className="actions">
        {action.status === "pending" && (
          <>
            <button
              disabled={job.busy || edit}
              onClick={() =>
                void runJob(async () => {
                  await api("/actions/" + action.id + "/approve", "POST", {
                    args_hash: action.args_hash,
                  });
                  await refresh();
                })
              }
            >
              Approve this exact issue
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => setEdit(!edit)}
            >
              {edit ? "Cancel edit" : "Edit proposal"}
            </button>
            <button
              type="button"
              className="quiet danger"
              disabled={job.busy || edit}
              onClick={() =>
                void runJob(async () => {
                  await api("/runs/" + runId + "/cancel", "POST");
                  await refresh();
                })
              }
            >
              Deny and stop this run
            </button>
          </>
        )}
        {action.status === "uncertain" && (
          <button
            disabled={job.busy}
            onClick={() =>
              void runJob(async () => {
                await api("/actions/" + action.id + "/reconcile", "POST");
                await refresh();
              })
            }
          >
            Check GitHub for receipt
          </button>
        )}
        {action.receipt && (
          <a target="_blank" rel="noreferrer" href={action.receipt.url}>
            Open verified issue ↗
          </a>
        )}
      </div>
      {action.error && <p className="error">{action.error}</p>}
    </article>
  );
}
function RunDetail({ id, close }: { id: string; close: () => void }) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const requestVersion = useRef(0);
  const { run: runJob, clearError, ...job } = useJob();
  const refresh = useCallback(async () => {
    const version = ++requestVersion.current;
    const result = await api<Detail>("/runs/" + id);
    if (version === requestVersion.current) {
      setDetail(result);
      clearError();
    }
  }, [id, clearError]);
  useRunEvents(id, refresh, (error) => {
    void runJob(async () => {
      throw error;
    });
  });
  useEffect(
    () => () => {
      ++requestVersion.current;
    },
    [],
  );
  return (
    <section className="run-detail" aria-label="Run details">
      <div className="row">
        <h2>Run details</h2>
        <button className="quiet" onClick={close}>
          Close details
        </button>
      </div>
      <ErrorBox error={job.error} />
      {detail ? (
        <>
          <div className="row">
            <h3>{detail.prompt}</h3>
            <Status value={detail.status} />
          </div>
          {detail.error && (
            <p role="alert" className="error">
              {detail.error}
            </p>
          )}
          {detail.result && (
            <SafeMarkdown
              text={detail.result}
              className="result"
              headingLevel={4}
            />
          )}
          {!["succeeded", "failed", "cancelled"].includes(detail.status) && (
            <button
              className="secondary"
              disabled={job.busy}
              onClick={() =>
                void runJob(async () => {
                  await api("/runs/" + id + "/cancel", "POST");
                  await refresh();
                })
              }
            >
              Cancel further work
            </button>
          )}
          {["uncertain", "cancelled"].includes(detail.status) &&
            detail.actions.length === 0 &&
            detail.events.some((event) => event.kind === "note_intent") && (
              <button
                className="secondary"
                disabled={job.busy}
                onClick={() =>
                  void runJob(async () => {
                    await api("/runs/" + id + "/reconcile-notes", "POST");
                    await refresh();
                  })
                }
              >
                Check saved notes
              </button>
            )}
          {detail.actions.map((a) => (
            <ActionCard key={a.id} action={a} runId={id} refresh={refresh} />
          ))}
          {detail.evidence.length > 0 && (
            <>
              <h3>Evidence</h3>
              {detail.evidence.map((e) => (
                <article key={e.id}>
                  <a href={e.url} target="_blank" rel="noreferrer">
                    {e.title || e.url} ↗
                  </a>
                  <small>Retrieved {when(e.fetched_at)}</small>
                  <p>{e.excerpt}</p>
                </article>
              ))}
            </>
          )}
          <details>
            <summary>Technical activity and receipts</summary>
            {detail.events.map((e) => (
              <div key={e.id}>
                <strong>{e.kind}</strong> · {when(e.created_at)}
                <pre>{JSON.stringify(e.payload, null, 2)}</pre>
              </div>
            ))}
          </details>
        </>
      ) : !job.error ? (
        <p role="status">Loading run…</p>
      ) : null}
    </section>
  );
}
function Activity() {
  const [items, setItems] = useState<Run[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const { run: runJob, ...job } = useJob();
  useEffect(() => {
    const refresh = async () => setItems(await api<Run[]>("/runs"));
    void runJob(refresh);
    const id = setInterval(() => void runJob(refresh), 5000);
    return () => clearInterval(id);
  }, [runJob]);
  return (
    <>
      <p>Inspect what ran, what needs approval, and what actually happened.</p>
      <ErrorBox error={job.error} />
      <RunList runs={items} select={setSelected} />
      {selected && (
        <RunDetail
          key={selected}
          id={selected}
          close={() => setSelected(null)}
        />
      )}
    </>
  );
}
function SkillsPage() {
  const [items, setItems] = useState<Skill[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const { run: runJob, ...job } = useJob();
  useEffect(() => {
    void runJob(async () => setItems(await api<Skill[]>("/skills")));
  }, [runJob]);
  return (
    <>
      <p>
        Three repeatable workflows. Each run records the skill version and its
        evidence.
      </p>
      <ErrorBox error={job.error} />
      {items.map((s) => (
        <section key={s.id}>
          <p className="eyebrow">VERSION {s.version}</p>
          <h2>{s.name}</h2>
          <p>{s.purpose}</p>
          <small>
            Permissions: {s.tools.join(", ").replaceAll("_", " ")}. Issue
            proposals require approval.
          </small>
          <details>
            <summary>Example task</summary>
            <p>{s.example}</p>
          </details>
          <Composer skill={s.id} onCreated={(r) => setSelected(r.id)} />
        </section>
      ))}
      {selected && (
        <RunDetail
          key={selected}
          id={selected}
          close={() => setSelected(null)}
        />
      )}
    </>
  );
}
function SchedulePanel({ project }: { project?: string }) {
  const [items, setItems] = useState<Schedule[]>([]);
  const [editing, setEditing] = useState<Schedule | null>(null);
  const { run: runJob, ...job } = useJob();
  const refresh = useCallback(
    async () =>
      setItems(
        await api<Schedule[]>(
          "/schedules" +
            (project ? "?project_id=" + encodeURIComponent(project) : ""),
        ),
      ),
    [project],
  );
  useEffect(() => {
    void runJob(refresh);
    const timer = setInterval(() => void runJob(refresh), 5000);
    return () => clearInterval(timer);
  }, [refresh, runJob]);
  const update = async (s: Schedule, paused: boolean) => {
    await api("/schedules/" + s.id, "PUT", {
      skill: s.skill,
      prompt: s.prompt,
      timezone: s.timezone,
      next_at: s.next_at || new Date(Date.now() + 60000).toISOString(),
      interval_seconds: s.interval_seconds,
      paused,
      revision: s.revision,
    });
    await refresh();
  };
  return (
    <section>
      <h2>Follow through, even when you’re away</h2>
      <p>
        Schedules run with the browser closed while the server and worker are
        running. Missed occurrences are combined into one run; recurring
        intervals use elapsed UTC time across daylight-saving changes.
      </p>
      <ErrorBox error={job.error} />
      <form
        key={editing?.id || "schedule"}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          const form = e.currentTarget;
          void runJob(async () => {
            const body = {
              skill: String(f.get("skill")),
              ...(project ? { project_id: project } : {}),
              prompt: String(f.get("prompt")),
              next_at: new Date(String(f.get("next_at"))).toISOString(),
              timezone: String(f.get("timezone")),
              interval_seconds: Number(f.get("interval")) || null,
              paused: editing?.paused || false,
              ...(editing ? { revision: editing.revision } : {}),
            };
            await api(
              "/schedules" + (editing ? "/" + editing.id : ""),
              editing ? "PUT" : "POST",
              body,
            );
            setEditing(null);
            form.reset();
            await refresh();
          });
        }}
      >
        <label>
          Skill
          <select
            name="skill"
            defaultValue={editing?.skill || "follow-through"}
          >
            <option value="follow-through">Follow-through</option>
            <option value="engineering-briefing">Engineering briefing</option>
            <option value="research-to-action">Research to action</option>
          </select>
        </label>
        <label>
          Scheduled task
          <textarea
            name="prompt"
            defaultValue={editing?.prompt}
            required
            maxLength={8000}
          />
        </label>
        <div className="columns">
          <label>
            First run (your browser’s local time)
            <input
              name="next_at"
              type="datetime-local"
              required
              defaultValue={
                editing?.next_at
                  ? new Date(
                      new Date(editing.next_at).getTime() -
                        new Date(editing.next_at).getTimezoneOffset() * 60000,
                    )
                      .toISOString()
                      .slice(0, 16)
                  : ""
              }
            />
          </label>
          <label>
            Display timezone
            <input
              name="timezone"
              required
              defaultValue={
                editing?.timezone ||
                Intl.DateTimeFormat().resolvedOptions().timeZone
              }
            />
          </label>
          <label>
            Repeat
            <select
              name="interval"
              defaultValue={editing?.interval_seconds || 0}
            >
              <option value="0">Once</option>
              <option value="3600">Every hour</option>
              <option value="86400">Every 24 hours</option>
              <option value="604800">Every 7 days</option>
            </select>
          </label>
        </div>
        <div className="actions">
          <button disabled={job.busy}>
            {editing ? "Save schedule" : "Schedule task"}
          </button>
          {editing && (
            <button
              type="button"
              className="quiet"
              onClick={() => setEditing(null)}
            >
              Cancel edit
            </button>
          )}
        </div>
      </form>
      {items.length === 0 && <p className="empty">No schedules yet.</p>}
      {items.map((s) => (
        <article key={s.id}>
          <h3>{s.prompt}</h3>
          <Status
            value={s.paused ? "paused" : s.next_at ? "scheduled" : "completed"}
          />
          <p>
            Next:{" "}
            {s.next_at
              ? new Date(s.next_at).toLocaleString(undefined, {
                  timeZone: s.timezone,
                })
              : "Finished"}{" "}
            ({s.timezone})<br />
            Last: {when(s.last_at)}
          </p>
          <div className="actions">
            <button
              className="quiet"
              disabled={job.busy}
              onClick={() => setEditing(s)}
            >
              Edit schedule
            </button>
            {s.next_at && (
              <button
                className="quiet"
                disabled={job.busy}
                onClick={() => void runJob(() => update(s, !s.paused))}
              >
                {s.paused ? "Resume" : "Pause"}
              </button>
            )}
            <button
              className="quiet danger"
              disabled={job.busy}
              onClick={() =>
                void runJob(async () => {
                  await api("/schedules/" + s.id, "DELETE");
                  await refresh();
                })
              }
            >
              Delete schedule
            </button>
          </div>
        </article>
      ))}
    </section>
  );
}
function ConnectionsPage({ isOperator }: { isOperator: boolean }) {
  const [items, setItems] = useState<Connection[]>([]);
  const [importResult, setImportResult] = useState<
    components["schemas"]["ImportConnectionsView"] | null
  >(null);
  const [operatorPassword, setOperatorPassword] = useState("");
  const { run: runJob, ...job } = useJob();
  const refresh = useCallback(
    async () => setItems(await api<Connection[]>("/connections")),
    [],
  );
  useEffect(() => {
    void runJob(refresh);
  }, [refresh, runJob]);
  return (
    <>
      <p>
        Connect only what you need. Credentials are encrypted on the server and
        never returned to this browser.
      </p>
      <p>
        Status guide: <strong>Not set up yet</strong> means add a credential,{" "}
        <strong>Saved — test to confirm</strong> means click Test connection,{" "}
        <strong>Ready</strong> means TheCommander can use it, and{" "}
        <strong>Needs a fresh check</strong> means test again after idle time.
        Tasks fail closed until at least one inference connection is Ready.
      </p>
      <button
        type="button"
        className="quiet"
        disabled={job.busy}
        onClick={() => void runJob(refresh)}
      >
        Refresh connection status
      </button>
      <ErrorBox error={job.error} />
      {isOperator && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void runJob(async () => {
              setImportResult(null);
              await api("/auth/reauthenticate", "POST", {
                password: operatorPassword,
              });
              setOperatorPassword("");
              const result = await api<
                components["schemas"]["ImportConnectionsView"]
              >("/connections/import-environment", "POST");
              setItems(result.connections);
              setImportResult(result);
            });
          }}
        >
          <label>
            Operator password
            <input
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
              value={operatorPassword}
              onChange={(event) => setOperatorPassword(event.target.value)}
              aria-describedby="import-help"
            />
          </label>
          <small id="import-help">
            Import is allowed only after a recent password check. The password
            is sent once and is not stored in this page.
          </small>
          <button className="secondary" disabled={job.busy} type="submit">
            Import configured server credentials
          </button>
          <div role="status">
            {importResult && (
              <>
                <p>
                  {importResult.imported.length
                    ? "Imported " +
                      importResult.imported.join(", ") +
                      ". Use Test connection for each provider before running tasks."
                    : "No new credentials were imported."}{" "}
                  Existing and revoked connections were left unchanged.
                </p>
                {Object.entries(importResult.skipped ?? {}).map(
                  ([kind, reason]) => (
                    <p key={kind}>
                      Skipped {kind}. {reason}
                    </p>
                  ),
                )}
              </>
            )}
          </div>
        </form>
      )}
      {items.map((c) => (
        <ConnectionCard key={c.kind} connection={c} refresh={refresh} />
      ))}
      <Notes />
    </>
  );
}
function ConnectionCard({
  connection: c,
  refresh,
}: {
  connection: Connection;
  refresh: () => Promise<void>;
}) {
  const { run: runJob, ...job } = useJob();
  const delegated = "delegated" in c.config && c.config.delegated === true;
  return (
    <section>
      <div className="row">
        <h2>
          {c.kind === "nebius"
            ? "Nebius · NVIDIA inference"
            : c.kind === "vultr"
              ? "Vultr Serverless Inference"
              : c.kind === "openai"
                ? "OpenAI API"
                : c.kind === "anthropic"
                  ? "Anthropic API"
                  : c.kind === "github"
                    ? "GitHub"
                    : c.kind === "tavily"
                      ? "Tavily research"
                      : "Workspace notes"}
        </h2>
        <Status value={c.status} label={humanConnectionStatus(c.status)} />
      </div>
      <p>
        {["nebius", "openai", "anthropic", "vultr"].includes(c.kind)
          ? "Powers chat replies. Paste an API key from that provider, save, then Test connection."
          : c.kind === "github"
            ? "Reads one repository. Creating a GitHub issue always asks for your exact approval first."
            : c.kind === "tavily"
              ? "Optional web research. Results stay limited to the domains you approve below."
              : "Optional local Markdown notes stored only for your account on this server."}
      </p>
      {c.config.model && (
        <small>
          {c.config.model}
          <br />
          {c.config.endpoint}
        </small>
      )}
      {c.detail && <p>{c.detail}</p>}
      {delegated && (
        <p>
          You have limited judge access managed by the operator. Its credential
          is never available to your account. Saving your own credential
          replaces this allowance with your personal connection.
        </p>
      )}
      {c.validated_at && <small>Last checked {when(c.validated_at)}</small>}
      <ErrorBox error={job.error} />
      {job.error && (
        <button
          type="button"
          className="secondary"
          onClick={() => void runJob(refresh)}
        >
          Reload connection
        </button>
      )}
      <form
        key={c.revision}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          const form = e.currentTarget;
          void runJob(async () => {
            await api("/connections/" + c.kind, "PUT", {
              revision: c.revision,
              secret: String(f.get("secret") || ""),
              repository: String(f.get("repository") || ""),
              domains: String(f.get("domains") || "")
                .split(",")
                .map((v) => v.trim())
                .filter(Boolean),
              enabled: true,
              expires_at: f.get("expires_at")
                ? new Date(String(f.get("expires_at"))).toISOString()
                : null,
            });
            form.reset();
            await refresh();
          });
        }}
      >
        {c.kind !== "workspace" && (
          <label>
            {delegated
              ? "Your personal API credential (replaces judge allowance)"
              : ["unconfigured", "revoked", "expired"].includes(c.status)
                ? "API credential"
                : "Replace credential (leave blank to keep)"}
            <input
              name="secret"
              type="password"
              autoComplete="off"
              maxLength={4096}
              required={
                delegated ||
                ["unconfigured", "revoked", "expired"].includes(c.status)
              }
            />
          </label>
        )}
        {c.kind === "github" && (
          <label>
            Repository
            <input
              name="repository"
              defaultValue={c.config.repository ?? undefined}
              placeholder="owner/repository"
              required
            />
          </label>
        )}
        {c.kind === "tavily" && (
          <label>
            Approved research domains (comma separated)
            <input
              name="domains"
              defaultValue={c.config.domains?.join(", ")}
              placeholder="docs.python.org, docs.github.com"
              required
            />
          </label>
        )}
        {c.kind !== "workspace" && (
          <label>
            Credential expiry (optional, your browser’s local time)
            <input
              name="expires_at"
              type="datetime-local"
              defaultValue={
                c.config.expires_at && c.status !== "expired"
                  ? new Date(
                      new Date(c.config.expires_at).getTime() -
                        new Date(c.config.expires_at).getTimezoneOffset() *
                          60000,
                    )
                      .toISOString()
                      .slice(0, 16)
                  : ""
              }
            />
          </label>
        )}
        <div className="actions">
          <button disabled={job.busy}>
            {job.busy
              ? "Working…"
              : c.kind === "workspace"
                ? "Enable workspace"
                : "Save connection"}
          </button>
          {!delegated && !["unconfigured", "revoked"].includes(c.status) && (
            <>
              <button
                type="button"
                className="secondary"
                disabled={job.busy}
                onClick={() =>
                  void runJob(async () => {
                    await api("/connections/" + c.kind + "/validate", "POST");
                    await refresh();
                  })
                }
              >
                Test connection
              </button>
              <button
                type="button"
                className="quiet danger"
                disabled={job.busy}
                onClick={() =>
                  void runJob(async () => {
                    await api("/connections/" + c.kind, "DELETE");
                    await refresh();
                  })
                }
              >
                Revoke
              </button>
            </>
          )}
        </div>
      </form>
    </section>
  );
}
function Notes() {
  const [notes, setNotes] = useState<{ name: string }[]>([]);
  const [content, setContent] = useState("");
  const [selectedNote, setSelectedNote] = useState("");
  const noteVersion = useRef(0);
  const { run: runJob, ...job } = useJob();
  return (
    <section>
      <h2>Workspace files</h2>
      <ErrorBox error={job.error} />
      <button
        className="secondary"
        onClick={() =>
          void runJob(async () =>
            setNotes(await api<{ name: string }[]>("/notes")),
          )
        }
      >
        Load saved notes
      </button>
      {notes.map((n) => (
        <button
          className="note-link"
          key={n.name}
          onClick={() => {
            const version = ++noteVersion.current;
            setSelectedNote(n.name);
            setContent("");
            void runJob(async () => {
              const result = await api<{ content: string }>(
                "/notes/" + encodeURIComponent(n.name),
              );
              if (version === noteVersion.current) setContent(result.content);
            });
          }}
        >
          {n.name}
        </button>
      ))}
      {selectedNote && <h3>{selectedNote}</h3>}
      {content && <p className="prose result">{content}</p>}
      <details>
        <summary>Create a note</summary>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const form = e.currentTarget;
            void runJob(async () => {
              await api("/notes", "POST", {
                name: String(f.get("name")),
                content: String(f.get("content")),
              });
              form.reset();
              setNotes(await api<{ name: string }[]>("/notes"));
            });
          }}
        >
          <label>
            Filename
            <input
              name="name"
              placeholder="next-step.md"
              pattern="[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.md"
              required
            />
          </label>
          <label>
            Note
            <textarea name="content" required maxLength={20000} />
          </label>
          <button disabled={job.busy}>Save note</button>
        </form>
      </details>
    </section>
  );
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
