function App() {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    let expiry: number;
    function clear() {
      if (!active) return;
      setCsrfToken(null);
      cache.clear();
      history.replaceState(null, "", location.pathname);
      location.reload();
    }
    onAuthExpired(clear);
    async function open() {
      const s = await api<SessionInfo>("auth/guest", {}, {}, "POST");
      if (!active) return;
      if (!s.authenticated || s.role !== "guest" || !s.csrf_token || !s.expires_at)
        throw Error("Guest session unavailable");
      const check = await api<SessionInfo>("auth/session");
      if (check.analyst_id !== s.analyst_id || !check.authenticated)
        throw Error("Please allow first-party cookies to open this demo.");
      setCsrfToken(s.csrf_token);
      setSession(s);
      expiry = window.setTimeout(clear, Math.max(1000, Date.parse(s.expires_at)-Date.now()));
    }
    const started = navigator.locks
      ? navigator.locks.request("mule-guest", open) : open();
    started.catch(e => { if(active) setError(e.message || "Please retry shortly."); });
    function changed(e: StorageEvent) {
      if (e.key === "mule-reset") clear();
    }
    window.addEventListener("storage", changed);
    return () => {
      active=false;
      window.clearTimeout(expiry);
      window.removeEventListener("storage", changed);
      onAuthExpired(null);
    };
  }, []);

  async function reset() {
    if (!window.confirm("End this guest session and erase its saved records? Export any cases first.")) return;
    try {
      await api("auth/logout", {}, {}, "POST");
    } catch {
      window.alert("Session reset failed. Please retry.");
      return;
    }
    setCsrfToken(null);
    cache.clear();
    try { localStorage.setItem("mule-reset", String(Date.now())); } catch {}
    history.replaceState(null, "", location.pathname);
      location.reload();
  }

  if (!session) return (
    <div className="auth-gate"><div className="auth-card" role="status">
      <h2><Waypoints size={28}/> MuleTrace <small>AI</small></h2>
      <p>{error || "Connecting to the synthetic investigation service…"}</p>
      <button onClick={() => location.reload()}>Retry connection</button>
    </div></div>
  );
  return <Shell session={session} onSignOut={reset} />;
}
