import type { components } from "./api-schema";
export type Budget = components["schemas"]["BudgetView"];
export type WorkerStatus = components["schemas"]["WorkerView"];
export type Memory = components["schemas"]["MemoryView"];
export type Run = components["schemas"]["RunView"];
export type Action = components["schemas"]["ActionView"];
export type Detail = components["schemas"]["RunDetailView"];
export type Connection = components["schemas"]["ConnectionView"];
export type Skill = components["schemas"]["SkillView"];
export type Schedule = components["schemas"]["ScheduleView"];
export type User = components["schemas"]["UserView"];
export type Conversation = components["schemas"]["ConversationView"];
export type Message = components["schemas"]["MessageView"];
export type DocumentStatus = components["schemas"]["DocumentStatusView"];
export type DocumentJob = components["schemas"]["DocumentJobView"];
export type DocumentDetail = components["schemas"]["DocumentDetailView"];
export type DocumentExport = components["schemas"]["DocumentExportView"];
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}
let csrf = "";
export function setCSRF(value: string) {
  csrf = value;
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
  timeoutMs = 30000,
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch("/api" + path, {
      method,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The server took too long to respond. Try again.", 0);
    }
    throw new ApiError(
      "Could not reach the server. Check your connection and try again.",
      0,
    );
  } finally {
    window.clearTimeout(timer);
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new ApiError(
      "Server returned an unreadable response. Check its health and try again.",
      response.status,
    );
  }
  if (!response.ok) {
    if (response.status === 401 && path !== "/auth/login") {
      window.dispatchEvent(new Event("commander-session-expired"));
    }
    throw new ApiError(failureMessage(data), response.status);
  }
  return data as T;
}
export async function apiUpload<T>(
  path: string,
  form: FormData,
  timeoutMs = 120000,
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch("/api" + path, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRF-Token": csrf },
      body: form,
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The upload took too long. Try again.", 0);
    }
    throw new ApiError(
      "Could not reach the server. Check your connection and try again.",
      0,
    );
  } finally {
    window.clearTimeout(timer);
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new ApiError(
      "Server returned an unreadable response. Check its health and try again.",
      response.status,
    );
  }
  if (!response.ok) {
    if (response.status === 401) {
      window.dispatchEvent(new Event("commander-session-expired"));
    }
    throw new ApiError(failureMessage(data), response.status);
  }
  return data as T;
}
function failureMessage(data: unknown): string {
  const error =
    data && typeof data === "object" && "error" in data
      ? (data as { error?: { message?: unknown; fields?: unknown } }).error
      : undefined;
  const message =
    error && typeof error.message === "string"
      ? error.message
      : "Request failed";
  const fields = Array.isArray(error?.fields) ? error.fields : [];
  const detail = fields
    .map((item) => {
      if (!item || typeof item !== "object") return "";
      const record = item as { field?: unknown; message?: unknown };
      const field = typeof record.field === "string" ? record.field : "";
      const text = typeof record.message === "string" ? record.message : "";
      const name = field.replace(/^(body|query|path)\./, "");
      return name && text ? `${name}: ${text}` : text;
    })
    .filter(Boolean)
    .join("; ");
  return detail ? `${message} (${detail})` : message;
}
export function when(value: string | null) {
  return value ? new Date(value).toLocaleString() : "—";
}
