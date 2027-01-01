import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api, cache, cash, stamp, useData, readable } from "../api/client";
import { useSpace } from "../store/workspace";
import { Save, Wait } from "./shared";
import { ArrowRight } from "lucide-react";
import { JourneyChoices, JourneyProgress } from "./Journeys";

const steps = ["Detect", "Inspect network", "Trace money", "Explain", "Export"];
export function Guide() {
  const { p, page } = useSpace();
  if (p.journey && ["accounts", "evaluation"].includes(page)) return <JourneyProgress />;
  return <ScamGuide />;
}

function ScamGuide() {
  const [intro, setIntro] = useState(true);
  const { p, go, page, dataset, assistant, openAssistant } = useSpace();
  const active =
    dataset === "case0" &&
    ["demo", "network", "trails", "cases"].includes(page) &&
    !!p.guide;
  const step = active && /^[1-5]$/.test(p.guide) ? Number(p.guide) : 0;
  const scenarios = useData(active || page === "overview" ? "scenarios" : "");
  const scenario = scenarios.data?.items.find((r) => r.dataset === "case0");
  const replay = useData(step === 1 && p.session ? "replays/" + p.session : "");
  const graph = useData(
    step === 2 && p.graph ? "investigations/" + p.graph : "",
  );
  const trace = useData(
    (step === 3 || step === 4) && p.trace ? "traces/" + p.trace : "",
  );
  const saved = useData(step === 5 && p.case ? "cases/" + p.case : "");
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (step) {
      heading.current?.focus();
      heading.current?.scrollIntoView({ block: "start" });
    }
  }, [step]);
  const run = useMutation({
    mutationFn: async (action: string) => {
      if (action === "start")
        return api("scenarios/" + scenario.id + "/start", {}, {});
      if (action === "reveal") {
        await cache.cancelQueries({ queryKey: ["replays/" + p.session] });
        return api(
          "replays/" + p.session,
          {},
          { action: "seek", index: scenario.events - 1 },
        );
      }
      return api(
        action === "graph" ? "investigations/network" : "traces",
        {},
        { dataset, transaction: scenario.seed, hops: 5 },
      );
    },
    onSuccess: (r, action) => {
      if (action === "start") {
        openAssistant(false);
        go("demo", { dataset: r.dataset, session: r.id, guide: 1 }, true);
        return;
      }
      const path =
        action === "reveal"
          ? "replays/"
          : action === "graph"
            ? "investigations/"
            : "traces/";
      cache.setQueryData([path + r.id, {}], r);
      if (action === "graph")
        go("network", {
          graph: r.id,
          tx: scenario.seed,
          account: r.timeline.find((e) => e.id === scenario.seed)?.src,
          seed: "transaction",
          guide: 2,
          focus: null,
          trace: null,
        });
      if (action === "trace")
        go("trails", {
          trace: r.id,
          tx: scenario.seed,
          seed: "transaction",
          direction: "forward",
          guide: 3,
        });
    },
  });
  if (!active && page !== "overview") return null;
  const busy = run.isPending;
  const start = (
    <button
      className="primary"
      disabled={busy || !scenario}
      onClick={() => run.mutate("start")}
    >
      Start Guided Investigation <ArrowRight size={15} />
    </button>
  );
  const errors = (
    <>
      <Wait q={scenarios} />
      {scenarios.data && !scenario && (
        <p role="alert">Complaint unavailable. Choose another replay.</p>
      )}
      {run.error && (
        <p role="alert">
          {run.error.message}{" "}
          <button onClick={() => run.mutate(run.variables)} disabled={busy}>
            Retry
          </button>
        </p>
      )}
    </>
  );
  if (!step)
    return (
      <section className="intro">
        {!intro && <button onClick={() => setIntro(true)}>Show guided investigations</button>}
        {intro && <>
        <div>
          <h2>Investigate suspicious money movement</h2>
          <p>
            Explore connected accounts, reconstruct financial trails and evaluate
            investigation evidence using synthetic transaction data.
          </p>
        </div>
        <div className="row">
          {start}
          <button onClick={() => go("alerts", { view: null })}>
            Explore Independently
          </button>
          <button onClick={() => go("demo", { session: null })}>
            Explore Scenarios
          </button>
          <button onClick={() => setIntro(false)}>Collapse introduction</button>
        </div>
        <JourneyChoices />
        </>}
        {errors}
      </section>
    );
  const current = [null, replay, graph, trace, trace, saved][step];
  const data = current?.data?.dataset === dataset ? current.data : null;
  const found = data?.patterns?.map((x) => readable(x.type));
  const ready = step === 1 && data?.timeline?.length === scenario?.events;
  const back = () => {
    openAssistant(false);
    go(["overview", "overview", "demo", "network", "trails", "trails"][step], {
      guide: step > 1 ? step - 1 : null,
    });
  };
  return (
    <section className="guide" aria-label="Guided investigation">
      <div className="row">
        <h2 ref={heading} tabIndex={-1}>
          Step {step} of 5 · {steps[step - 1]}
        </h2>
        <progress max={5} value={step} aria-label="Investigation progress" />
        <button onClick={back}>Back</button>
        <button
          disabled={busy || !scenario}
          onClick={() => {
            if (
              confirm(
                "Restart the complaint replay from its first event? Saved cases stay available in Cases. The current selection will reset.",
              )
            )
              run.mutate("start");
          }}
        >
          Restart
        </button>
        <button
          onClick={() => {
            openAssistant(false);
            go("overview", { guide: null, session: null });
          }}
        >
          Exit guide
        </button>
      </div>
      {errors}
      {current && <Wait q={current} />}
      {data && scenario && (
        <div className="row" aria-live="polite">
          {step === 1 && (
            <>
              <p>
                Reported scam ·{" "}
                {cash(data.timeline[0].amount, data.timeline[0].currency)} from{" "}
                {data.timeline[0].src} to {data.timeline[0].dst} at{" "}
                {stamp(data.timeline[0].ts)} (source time).{" "}
                {ready
                  ? "Detected patterns · " +
                    (found?.join(", ") || "none") +
                    ". Review where the funds went."
                  : "Reveal later transfers to check for a split. Graph evidence only."}
              </p>
              <button
                className="primary"
                disabled={busy}
                onClick={() => run.mutate(ready ? "graph" : "reveal")}
              >
                {ready
                  ? "Inspect detected network"
                  : "Reveal subsequent transfers"}
              </button>
            </>
          )}
          {step === 2 && (
            <>
              <p>
                {data.accounts.length} accounts · {data.timeline.length}{" "}
                transfers. {found?.join(", ")}. Arrows run from sender to
                recipient. A split distributes one payment across several
                destinations. Check how much can be linked to the initial
                payment.
              </p>
              <button
                className="primary"
                disabled={busy}
                onClick={() => run.mutate("trace")}
              >
                Trace original payment
              </button>
            </>
          )}
          {step === 3 && (
            <>
              <p>
                {cash(data.attributable, data.currency)} attributable ·{" "}
                {cash(data.unresolved, data.currency)} unresolved. The same
                money can move several times. Ask which assumptions limit this
                reconstruction.
              </p>
              <button
                className="primary"
                onClick={() => {
                  go("trails", { guide: 4 });
                  openAssistant(true);
                }}
              >
                Explain with Copilot
              </button>
            </>
          )}
          {step === 4 && (
            <>
              <p>
                Select “What amount remains unresolved?” in Copilot. Inspect its
                cited transfers and balance assumptions, then confirm the trace
                snapshot for export.
              </p>
              {!assistant && (
                <button onClick={() => openAssistant(true)}>
                  Open Copilot
                </button>
              )}
              <Save kind="trace" id={p.trace} />
            </>
          )}
          {step === 5 && (
            <><p>
              Review {data.body.title} · {data.evidence.length} saved snapshots.
              Use the export links below to download the report or case JSON. No ownership
              or recovery is established.
            </p>
            <div className="row">
              <button onClick={() => go("overview", {}, true)}>Return to Dashboard</button>
              <button onClick={() => go("overview", {}, true)}>Explore another journey</button>
            </div>
            <JourneyChoices completion />
            </>
          )}
        </div>
      )}
    </section>
  );
}
