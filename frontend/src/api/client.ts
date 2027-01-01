import { QueryClient, useQuery } from "@tanstack/react-query";
import type { components } from "../types/schema";
export type Graph = components["schemas"]["Graph"];
export type Entity = components["schemas"]["Entity"];
export type Edge = {
  id: number;
  src: string;
  dst: string;
  ts: number;
  amount: number;
  currency: string;
  channel: string;
  risk_score: number | null;
  device?: string;
  patterns?: string[];
};
export type Network = Omit<components["schemas"]["Network"], "timeline"> & {
  timeline: Edge[];
  [key: string]: any;
};
export const cache = new QueryClient({
  defaultOptions: {
    queries: { retry: false, staleTime: 60000, refetchOnWindowFocus: false },
  },
});
export const base = import.meta.env.VITE_API_BASE || "/api/v1/";
let csrfToken: string | null = null;
let authExpiredHandler: (() => void) | null = null;
export function setCsrfToken(token: string | null) {
  csrfToken = token;
}
export function onAuthExpired(handler: (() => void) | null) {
  authExpiredHandler = handler;
}
export function url(path: string, params: any = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params))
    if (v != null && v !== "") q.set(k, String(v));
  return base + path + (q.size ? "?" + q : "");
}
export async function api<T = any>(
  path: string,
  params = {},
  body?: unknown,
  method = body ? "POST" : "GET",
  signal?: AbortSignal,
): Promise<T> {
  const isMutating = method !== "GET" && method !== "HEAD";
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (isMutating && csrfToken) headers["X-CSRF-Token"] = csrfToken;
  const r = await fetch(url(path, params), {
    signal,
    method,
    credentials: "include",
    body: body !== undefined ? JSON.stringify(body) : undefined,
    headers,
  });
  const data = await r.json().catch(() => ({ error: "Backend unavailable" }));
  if (r.status === 401 && path !== "auth/login" && path !== "auth/session") {
    csrfToken = null;
    authExpiredHandler?.();
  }
  if (!r.ok)
    throw Error(
      Array.isArray(data.error)
        ? data.error.map((x) => x.message).join(", ")
        : data.error || r.statusText,
    );
  return data;
}
export const useData = (path: string, params: any = {}, interval?: number) =>
  useQuery({
    queryKey: [path, params],
    queryFn: ({ signal }) => api(path, params, undefined, "GET", signal),
    enabled: !!path,
    refetchInterval: interval,
  });
export const stamp = (ts: number) =>
  Number.isFinite(ts) && !Number.isNaN(new Date(ts * 1000).getTime())
    ? new Date(ts * 1000).toISOString().slice(0, 19).replace("T", " ") : "Unavailable";
export const num = (n: any) =>
  n == null || !Number.isFinite(Number(n))
    ? "—"
    : Number(n).toLocaleString("en-IN", { maximumFractionDigits: 4 });
const words: Record<string, string> = {
  pair_events: "Prior transfers between pair",
  pair_last_seconds: "Seconds since pair transfer",
  receiver_events_86400s: "Receiver events in 24h",
  sender_out_degree: "Distinct recipients",
  receiver_last_seconds: "Seconds since receiver event",
  sender_events: "Prior sender events",
  channel_0: "ACH",
  channel_1: "Cash deposit",
  channel_2: "Cash withdrawal",
  channel_3: "Cheque",
  channel_4: "Credit card",
  channel_5: "Cross-border",
  channel_6: "Debit card",
  fan_out: "Fan-out",
  fan_in: "Fan-in",
  pass_through: "Rapid pass-through",
  turnover: "New counterparties",
  cycle: "Circular transfer",
  reciprocal: "Two-way transfers",
  split: "Split payments",
  merge: "Merged receipts",
  alert: "Flagged transaction",
  repeat: "Multiple alerts",
  flow: "Flow pattern",
  structure: "Structural pattern",
  device: "Shared device",
  familiar: "Recurring relationships",
};
import { featureLabels } from "../features/copilot/features";
export function readable(s: string) {
  return (
    featureLabels[s] ??
    words[s] ??
    s
      .replaceAll("_", " ")
      .replace(/\bz\b/g, "z-score")
      .replace(/^./, (v) => v.toUpperCase())
  );
}
export const cash = (v: any, c: string) =>
  v == null || !Number.isFinite(Number(v))
    ? "—"
    : (c === "INR" ? "₹" : "") +
      Number(v).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }) +
      (c === "INR" ? "" : " " + c);
export const labels = {
  benchmark: "SAML-D benchmark",
  replay: "India · localized replay",
  case0: "Reported scam",
  case1: "Split & merge",
  case2: "Circular activity",
  case3: "Shared device",
  case4: "Payroll",
  case5: "Additional synthetic payroll history",
};
export const outcomes = [
  "Pending Review",
  "Needs Investigation",
  "No Further Action",
  "Escalated for Review",
];
