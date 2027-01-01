import { Guide } from "./components/Guide";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
const CopilotPanel = React.lazy(() =>
  import("./components/CopilotPanel").then((m) => ({
    default: m.CopilotPanel,
  })),
);
import { HashRouter, useNavigate, useLocation } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  LayoutDashboard,
  ScanLine,
  Network,
  Route,
  UsersRound,
  FolderOpen,
  PlayCircle,
  ChartNoAxesCombined,
  Database,
  Search,
  Waypoints,
  ChevronRight,
  Menu,
  Lock,
  LogOut,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./styles/app.css";
import {
  api,
  cache,
  useData,
  labels,
  num,
  onAuthExpired,
  setCsrfToken,
} from "./api/client";
import { Workspace } from "./store/workspace";
import { Overview, Alerts, Accounts } from "./pages/Monitor";
const Explorer = React.lazy(() =>
  import("./pages/Explore").then((m) => ({ default: m.Explorer })),
);
const Replay = React.lazy(() =>
  import("./pages/Explore").then((m) => ({ default: m.Replay })),
);
const Trails = React.lazy(() =>
  import("./pages/Trails").then((m) => ({ default: m.Trails })),
);
const Cases = React.lazy(() =>
  import("./pages/Cases").then((m) => ({ default: m.Cases })),
);
const Evaluation = React.lazy(() =>
  import("./pages/Validate").then((m) => ({ default: m.Evaluation })),
);
const Datasets = React.lazy(() =>
  import("./pages/Validate").then((m) => ({ default: m.Datasets })),
);
const tabs: any = [
  ["Overview", LayoutDashboard, Overview],
  ["Risk Alerts", ScanLine, Alerts],
  ["Network Explorer", Network, Explorer],
  ["Money Trails", Route, Trails],
  ["Accounts", UsersRound, Accounts],
  ["Cases", FolderOpen, Cases],
  ["Demo Replay", PlayCircle, Replay],
  ["Model Evaluation", ChartNoAxesCombined, Evaluation],
  ["Data Management", Database, Datasets],
];
const routes = [
  "overview",
  "alerts",
  "network",
  "trails",
  "accounts",
  "cases",
  "demo",
  "evaluation",
  "data",
];
type SessionInfo = {
  mode: string;
  auth_required: boolean;
  authenticated: boolean;
  analyst_id: string | null;
  role: string | null;
  csrf_token: string | null;
  expires_at: string | null;
  ephemeral_storage?: boolean;
  subset?: {
    profile: string;
    rows: number;
    full_benchmark_rows: number;
    coverage_pct: number;
    alerts: number;
    graph_complete: boolean;
    score_source: string;
    disclosure?: string;
  } | null;
};

function SignInGate({
  session,
  onSignedIn,
}: {
  session: SessionInfo | null;
  onSignedIn: (next: SessionInfo) => void;
}) {
  const [code, setCode] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      const next = await api<SessionInfo>(
        "auth/login",
        {},
        { access_code: code },
        "POST",
      );
      setCsrfToken(next.csrf_token);
      setCode("");
      cache.clear();
      onSignedIn(next);
    } catch (ex: any) {
      setErr(ex?.message || "Sign-in failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-gate">
      <form className="auth-card" onSubmit={submit}>
        <h2>
          <Waypoints size={28} /> MuleTrace <small>AI</small>
        </h2>
        <p className="auth-sub">
          <Lock size={14} /> Protected synthetic cloud demonstration
        </p>
        <p>
          Each sign-in creates an isolated analyst session for cases, traces,
          notes, Copilot citations, and replay playback. Synthetic data only —
          no real banking records.
        </p>
        {session?.subset && (
          <p className="auth-note">
            Selected subset: {num(session.subset.rows)} of{" "}
            {num(session.subset.full_benchmark_rows)} benchmark rows (
            {session.subset.coverage_pct}%). Incomplete graph coverage. Original
            full-history CTGI scores and held-out benchmark metrics are
            preserved separately.
          </p>
        )}
        <label htmlFor="access-code">Demo access code</label>
        <input
          id="access-code"
          type="password"
          autoComplete="current-password"
          required
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Enter authorized access code"
        />
        {err && <p className="auth-err">{err}</p>}
        <button type="submit" className="primary" disabled={busy || !code}>
          {busy ? "Signing in…" : "Start isolated session"}
        </button>
      </form>
    </div>
  );
}

function Shell({
  session,
  onSignOut,
}: {
  session: SessionInfo | null;
  onSignOut: () => void;
}) {
  const nav = useNavigate(),
    location = useLocation(),
    p: any = Object.fromEntries(new URLSearchParams(location.search)),
    dataset = p.dataset || "replay",
    i = Math.max(0, routes.indexOf(location.pathname.slice(1))),
    Page = tabs[i][2];
  const [assistant, openAssistant] = useState(false);
  const [menu, set] = useState(false),
    health = useData("readiness", {}, 30000);
  const isCloud = session?.mode === "cloud";
  const subset = session?.subset ?? null;
  const initials =
    isCloud && session?.analyst_id
      ? session.analyst_id.slice(-2).toUpperCase()
      : "DA";
  const notes = React.useRef(new Map<string, string>());
  const assistantButton = React.useRef<HTMLButtonElement>(null);
  const menuButton = React.useRef<HTMLButtonElement>(null);
  const closeCopilot = () => {
    openAssistant(false);
    assistantButton.current?.focus();
  };
  const closeMenu = () => {
    set(false);
    menuButton.current?.focus();
  };
  React.useEffect(() => {
    if (menu)
      document.querySelector<HTMLButtonElement>("aside .active")?.focus();
    function keyboard(event: KeyboardEvent) {
      const pane =
        document.querySelector<HTMLElement>(".modal") ||
        (menu ? document.querySelector<HTMLElement>("aside") : null);
      if (event.key === "Tab" && pane) {
        const controls = Array.from(
          pane.querySelectorAll<HTMLElement>(
            "button:enabled,input:enabled,select:enabled,a",
          ),
        ).filter((x) => x.offsetWidth);
        if (event.shiftKey && document.activeElement === controls[0]) {
          event.preventDefault();
          controls.at(-1)?.focus();
        } else if (
          !event.shiftKey &&
          document.activeElement === controls.at(-1)
        ) {
          event.preventDefault();
          controls[0]?.focus();
        }
      }
      if (event.key !== "Escape" || document.querySelector(".modal")) return;
      if (menu) closeMenu();
      else if (assistant) closeCopilot();
    }
    document.addEventListener("keydown", keyboard);
    return () => document.removeEventListener("keydown", keyboard);
  }, [menu, assistant]);
  React.useEffect(() => {
    if (!p.guide)
      document
        .querySelector<HTMLElement>("article h1")
        ?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [dataset, i]);
  const initial = React.useRef(location.key);
  const restoring =
    initial.current === location.key &&
    !!(p.account || p.tx || p.case || p.graph || p.trace || p.session);
  const restored = useData(restoring ? "context" : "", {
    dataset,
    account: p.account,
    tx: p.tx,
    originTx: p.originTx,
    case: p.case,
    graph: p.graph,
    trace: p.trace,
    replay: p.session,
    revision: p.revision,
  });
  const revision = useData("context", { dataset });
  const latest = React.useRef(location.key);
  latest.current = location.key;
  React.useEffect(
    () => () => {
      cache.removeQueries({
        predicate: (q) =>
          !q.getObserversCount() && q.queryKey[0] !== "auth/session",
      });
    },
    [dataset],
  );
  function go(page = routes[i], changes: any = {}, reset = false) {
    if (latest.current !== location.key) return;
    const fresh = reset || (changes.dataset && changes.dataset !== dataset);
    const next = { ...(fresh ? {} : p), dataset, ...changes };
    if (
      !changes.guide &&
      (page !== routes[i] ||
        "start" in changes ||
        "end" in changes ||
        "session" in changes ||
        "graph" in changes ||
        "trace" in changes)
    )
      delete next.guide;
      if (page !== routes[i] && !changes.journey) {
        delete next.journey;
        delete next.jstep;
      }
    if (revision.data?.dataset === next.dataset)
      next.revision = revision.data.revision;
    if (!fresh) {
      const accountChanged =
        "account" in changes && changes.account !== p.account;
      const txChanged = "tx" in changes && String(changes.tx) !== p.tx;
      if ("start" in changes || "end" in changes) {
        for (const k of ["offset", "directoryOffset", "groupPage", "sample"])
          delete next[k];
      }
      if (txChanged && page === "alerts" && !changes.focus) {
        next.originTx = changes.tx;
        next.alert =
          changes.alert ??
          (p.view !== "transactions" &&
          routes[i] === "alerts" &&
          !dataset.startsWith("case")
            ? changes.tx
            : null);
        if (!("account" in changes)) delete next.account;
        next.seed = "transaction";
      }
      if (
        accountChanged ||
        txChanged ||
        "start" in changes ||
        "end" in changes
      ) {
        for (const key of [
          "graph",
          "focus",
          "trace",
          "principal",
          "direction",
        ]) {
          if (
            !(key in changes) &&
            !(changes.focus && ["graph", "focus"].includes(key))
          )
            delete next[key];
        }
        if (
          accountChanged &&
          !changes.focus &&
          !("tx" in changes) &&
          !changes.graph
        ) {
          delete next.tx;
          delete next.originTx;
          delete next.alert;
          next.seed = "account";
        }
      }
    }
    if (
      "account" in changes &&
      changes.account !== p.account &&
      changes.tx === null
    ) {
      delete next.originTx;
      delete next.alert;
      next.seed = "account";
    }
    for (const k in next) if (next[k] == null || next[k] === "") delete next[k];
    nav("/" + page + "?" + new URLSearchParams(next));
    set(false);
  }
  if (restoring && !restored.data)
    return (
      <section>
        {restored.error ? (
          <>
            <p role="alert">
              Saved references are unavailable for this session or dataset.
            </p>
            <button onClick={() => go("overview", {}, true)}>
              Return to Overview
            </button>
          </>
        ) : (
          "Checking saved investigation…"
        )}
      </section>
    );
  const range = {
    dataset,
    start: p.start,
    end: p.end ? p.end + "T23:59:59" : undefined,
  };
  return (
    <Workspace.Provider
      value={{
        go,
        p,
        dataset,
        range,
        page: routes[i],
        notes: notes.current,
        assistant,
        openAssistant,
      }}
    >
      <div className={"shell " + (menu ? "open" : "")}>
        {menu && (
          <button
            className="scrim"
            aria-label="Dismiss navigation"
            onClick={closeMenu}
          />
        )}
        <aside id="navigation" aria-label="Workspaces">
          <button className="hamb" onClick={closeMenu}>
            Close menu
          </button>
          <h2>
            <Waypoints size={29} /> MuleTrace <small>AI</small>
          </h2>
          {tabs.map(([name, Icon], j) => (
            <React.Fragment key={name}>
              {[0, 2, 6].includes(j) && (
                <label>
                  {j === 0 ? "Monitor" : j === 2 ? "Investigate" : "Validate"}
                </label>
              )}
              <button
                className={i === j ? "active" : ""}
                onClick={() => go(routes[j])}
              >
                <Icon size={17} />
                {name}
              </button>
            </React.Fragment>
          ))}
          <footer>
            <b>Team JagteRaho</b>
            <br />
            Incursion 2027 · FZ-2
          </footer>
        </aside>
        <main>
          <header>
            <button
              className="hamb"
              aria-label="Menu"
              ref={menuButton}
              aria-controls="navigation"
              aria-expanded={menu}
              onClick={() => set(!menu)}
            >
              <Menu />
            </button>
            <form
              className="search"
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget),
                  v = String(f.get("q")).trim();
                if (v)
                  f.get("kind") === "Account"
                    ? go("accounts", { account: v, tx: null, graph: null })
                    : go("alerts", { tx: v });
              }}
            >
              <Search size={16} />
              <input
                name="q"
                placeholder="Search by ID"
                aria-label="Search by ID"
                required
                pattern="[A-Za-z0-9_-]+"
              />
              <select name="kind" aria-label="Search type">
                <option>Account</option>
                <option>Transaction</option>
              </select>
            </form>
            <select
              aria-label="Dataset"
              value={dataset}
              onChange={(e) => go(routes[i], { dataset: e.target.value }, true)}
            >
              {Object.entries(labels).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
            <span
              className="status"
              title={
                isCloud
                  ? `Authenticated isolated session${session?.analyst_id ? " · " + session.analyst_id : ""}`
                  : "Loopback only"
              }
            >
              {health.data
                ? isCloud
                  ? subset
                    ? "● Cloud subset"
                    : "● Cloud demo"
                  : "● Local demo"
                : health.isError
                  ? "Offline"
                  : "Connecting"}
            </span>
            <button
              aria-expanded={assistant}
              ref={assistantButton}
              onClick={() => openAssistant(!assistant)}
              className="primary"
            >
              Copilot
            </button>
            {isCloud && (
              <button
                type="button"
                aria-label="Sign out"
                title="Sign out and end isolated session"
                onClick={onSignOut}
              >
                <LogOut size={14} />
              </button>
            )}
            <b
              className="avatar"
              title={
                isCloud && session?.analyst_id
                  ? `Isolated session ${session.analyst_id}`
                  : "Demo analyst"
              }
            >
              {initials}
            </b>
          </header>
          <div className="origin">
            <b>
              {subset && !dataset.startsWith("case") && i !== 7
                ? "Cloud subset"
                : "Simulation"}
            </b>{" "}
            {i === 7
              ? "Synthetic SAML-D benchmark · original held-out test results (1,384,809 transactions)"
              : i === 6
                ? "Independent scenario playback · simulated events · graph evidence only"
                : i === 8
                  ? "Dataset catalogue · synthetic records only"
                  : dataset === "replay"
                    ? "Synthetic · localized benchmark replay · simulated INR and channels · original scores"
                    : dataset === "benchmark"
                      ? "Synthetic SAML-D · source currencies"
                      : "Synthetic scenario · graph evidence only"}
            {subset && i < 6 && !dataset.startsWith("case") && (
              <>
                {" · "}
                {num(subset.rows)} / {num(subset.full_benchmark_rows)} rows (
                {subset.coverage_pct}%) · incomplete graph coverage
              </>
            )}
            {session?.ephemeral_storage && (
              <> · Ephemeral free-tier storage (cases reset on sleep/restart)</>
            )}
          </div>
          <div className={assistant ? "withAssistant" : ""}>
            <article key={dataset}>
              <div className="title">
                <div>
                  <div className="crumb">
                    {i < 2 ? "Monitor" : i < 6 ? "Investigate" : "Validate"}{" "}
                    <ChevronRight size={12} />{" "}
                    {i === 7 ? "Synthetic benchmark" : labels[dataset]}
                  </div>
                  <h1 tabIndex={-1}>{tabs[i][0]}</h1>
                  <small>
                    {p.account && "Account " + p.account + " · "}
                    {p.start || "All dates"}
                    {p.end && " to " + p.end} · source time (zone unspecified)
                  </small>
                </div>
                {p.case && (
                  <button onClick={() => go("cases")}>
                    Case · {p.case.slice(0, 7)}
                  </button>
                )}
                {i < 5 && (
                  <div className="row dates">
                    {["start", "end"].map((k) => (
                      <input
                        key={k}
                        type="date"
                        aria-label={k}
                        value={p[k] || ""}
                        onChange={(e) =>
                          go(undefined, {
                            [k]: e.target.value,
                            graph: null,
                            trace: null,
                          })
                        }
                      />
                    ))}
                    {(p.start || p.end) && (
                      <button
                        onClick={() =>
                          go(undefined, {
                            start: null,
                            end: null,
                            graph: null,
                            trace: null,
                          })
                        }
                      >
                        Reset
                      </button>
                    )}
                  </div>
                )}
              </div>
              <Guide />
              <React.Suspense fallback={<p>Opening workspace…</p>}>
                <Page
                  key={routes[i] + dataset + (p.start || "") + (p.end || "")}
                />
              </React.Suspense>
            </article>
            {assistant && (
              <React.Suspense fallback={<p role="status">Opening Copilot…</p>}>
                <CopilotPanel
                  key={"assistant-" + dataset}
                  close={closeCopilot}
                />
              </React.Suspense>
            )}
          </div>
        </main>
      </div>
    </Workspace.Provider>
  );
}
function App() {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    onAuthExpired(() => {
      if (!active) return;
      cache.clear();
      setSession((prev) =>
        prev
          ? {
              ...prev,
              authenticated: false,
              csrf_token: null,
              analyst_id: null,
            }
          : prev,
      );
    });
    api<SessionInfo>("auth/session")
      .then((s) => {
        if (!active) return;
        if (
          typeof s?.auth_required !== "boolean" ||
          typeof s.authenticated !== "boolean"
        )
          throw Error("Invalid session response");
        setCsrfToken(s.csrf_token);
        setSession(s);
      })
      .catch(() => {
        if (!active) return;
        // Fallback so offline error states render normally in the shell.
        setSession(null);
      })
      .finally(() => {
        if (active) setReady(true);
      });
    return () => {
      active = false;
      onAuthExpired(null);
    };
  }, []);

  async function signOut() {
    try {
      await api("auth/logout", {}, {}, "POST");
    } catch {
      window.alert(
        "Sign-out could not be confirmed. Retry or clear site cookies before leaving this browser.",
      );
      return;
    }
    setCsrfToken(null);
    cache.clear();
    setSession((prev) =>
      prev
        ? { ...prev, authenticated: false, csrf_token: null, analyst_id: null }
        : prev,
    );
  }

  if (!ready) {
    return (
      <div className="auth-gate">
        <div className="auth-card">
          <h2>
            <Waypoints size={28} /> MuleTrace <small>AI</small>
          </h2>
          <p>Connecting to investigation service…</p>
          <button onClick={() => location.reload()}>Retry connection</button>
        </div>
      </div>
    );
  }

  if (!session && import.meta.env.PROD) {
    return (
      <div className="auth-gate">
        <div className="auth-card">
          <p>Unable to verify the investigation session.</p>
          <button onClick={() => location.reload()}>Retry</button>
        </div>
      </div>
    );
  }

  if (session?.auth_required && !session.authenticated) {
    return <SignInGate session={session} onSignedIn={setSession} />;
  }

  return <Shell session={session} onSignOut={signOut} />;
}

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <HashRouter>
      <App />
    </HashRouter>
  </QueryClientProvider>,
);
