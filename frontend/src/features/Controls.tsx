import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { api, cache, Graph, Network } from "../api/client";
import { useSpace } from "../store/workspace";
export function Controls({ trail = false }: any) {
  const { p, range, go } = useSpace(),
    [kind, set] = useState(p.seed || (p.tx ? "transaction" : "account"));
  const m = useMutation({
    mutationFn: (g: Graph) =>
      api<Network>(trail ? "traces" : "investigations/network", {}, g),
    onSuccess: (r) => {
      const key = trail ? "trace" : "graph";
      cache.setQueryData(
        [(trail ? "traces/" : "investigations/") + r.id, {}],
        r,
      );
      go(undefined, {
        [key]: r.id,
        focus: null,
        tx: r.request.transaction,
        account:
          r.request.account ||
          r.timeline.find((e) => e.id === r.request.transaction)?.src,
        seed: kind,
      });
    },
  });
  return (
    <>
      <form
        className="filters"
        onSubmit={(e) => {
          e.preventDefault();
          const f: any = Object.fromEntries(new FormData(e.currentTarget)),
            v = f.identifier;
          delete f.identifier;
          for (const k in f) if (!f[k]) delete f[k];
          m.mutate({
            ...range,
            ...f,
            [kind]: kind === "transaction" ? Number(v) : v,
          });
        }}
      >
        <select
          aria-label="Seed type"
          value={kind}
          onChange={(e) => set(e.target.value)}
        >
          <option value="account">Account</option>
          <option value="transaction">Transaction</option>
        </select>
        <input
          key={kind + p[kind]}
          name="identifier"
          aria-label="Seed ID"
          defaultValue={kind === "transaction" ? p.tx : p.account}
          placeholder="Seed ID"
          required
          pattern={kind === "transaction" ? "-?[0-9]+" : "[A-Za-z0-9_-]+"}
        />
        <select aria-label="Direction" name="direction">
          {!trail && <option value="both">Both directions</option>}
          <option value="forward">Forward</option>
          <option value="backward">Backward</option>
        </select>
        <select name="hops" aria-label="Hops" defaultValue={trail ? 5 : 2}>
          {[1, 2, 3, 4, 5].map((n) => (
            <option key={n} value={n}>
              {n} hops
            </option>
          ))}
        </select>
        {trail ? (
          <>
            <input
              name="amount"
              aria-label="Principal"
              placeholder="Principal"
              required={kind === "account"}
              type="number"
              step="any"
              min="0.01"
            />
            <input
              name="currency"
              aria-label="Currency"
              placeholder="Currency"
              required={kind === "account"}
            />
            <input
              name="minimum"
              aria-label="Minimum"
              placeholder="Minimum"
              type="number"
              step="any"
              min="0"
            />
          </>
        ) : (
          <>
            <input name="channel" aria-label="Channel" placeholder="Channel" />
            <label>
              Edges{" "}
              <input
                name="edges"
                type="number"
                min="1"
                max="500"
                defaultValue="100"
              />
            </label>
            <label>
              Nodes{" "}
              <input
                name="nodes"
                type="number"
                min="2"
                max="200"
                defaultValue="80"
              />
            </label>
          </>
        )}
        <button className="primary" disabled={m.isPending}>
          {m.isPending ? "Searching…" : trail ? "Run trace" : "Explore"}
        </button>
      </form>
      {m.error && <p role="alert">{m.error.message}</p>}
    </>
  );
}
