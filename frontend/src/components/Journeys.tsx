import { useData, api } from "../api/client";
import { useMutation } from "@tanstack/react-query";
import { useSpace } from "../store/workspace";

export function JourneyChoices({ completion = false }: { completion?: boolean }) {
  const { go } = useSpace();
  const payroll = useData("scenarios/5");
  const account = payroll.data?.timeline?.[0]?.src;
  const start = useMutation({
    mutationFn: () => api("scenarios/0/start", {}, {}),
    onSuccess: (r) => go("demo", { dataset: r.dataset, session: r.id, guide: 1 }, true),
  });
  return (
    <div className="journey-choices">
      <p>{completion ? "Continue investigating" : "Choose a guided investigation"}</p>
      {!completion && <button disabled={start.isPending} onClick={() => start.mutate()}>
        Trace a Reported Financial Scam
      </button>}
      <button disabled={!account} onClick={() => go("accounts", {
        dataset: "case5", account, reference: "payroll", journey: "activity", jstep: 1,
      }, true)}>{completion ? "Explore legitimate activity" : "Is This Suspicious or Legitimate?"}</button>
      {completion && <button onClick={() => {
        const element = document.getElementById("signals");
        if (element?.parentElement instanceof HTMLDetailsElement) element.parentElement.open = true;
        element?.scrollIntoView({ block: "center" });
      }}>Review investigation evidence</button>}
      <button onClick={() => go("evaluation", {
        dataset: "case0", journey: "impact", jstep: 1,
      }, true)}>{completion ? "Evaluate banking impact" : "Can Your Investigation Team Handle the Workload?"}</button>
      {payroll.error && <small>Payroll scenario unavailable. <button onClick={() => payroll.refetch()}>Retry</button></small>}
      {start.error && <p role="alert">Could not start the journey. <button onClick={() => start.mutate()}>Retry</button></p>}
    </div>
  );
}

export function JourneyProgress() {
  const { p, go, dataset, range } = useSpace();
  const activity = p.journey === "activity";
  const evidence = useData(activity && p.account ? "evidence" : "", {
    ...range, kind: "account", ref: p.account, profile: "payroll",
  });
  const step = Math.max(1, Math.min(4, Number(p.jstep) || 1));
  const titles = activity
    ? ["Observe activity", "Compare behaviour", "Review evidence", "Investigation summary"]
    : ["Set assumptions", "Review capacity", "Change staffing", "Review trade-off"];
  const next = () => go(undefined, { journey: p.journey, jstep: Math.min(4, step + 1),
    ...(activity ? { reference: "payroll" } : {}) });
  const revealEvidence = () => {
    const element = document.getElementById("signals");
    if (element?.parentElement instanceof HTMLDetailsElement) element.parentElement.open = true;
    element?.scrollIntoView({ block: "center" });
    element?.focus();
  };
  return (
    <section className="guide" aria-label="Guided journey">
      <h2>Step {step} of 4 · {titles[step - 1]}</h2>
      <progress max={4} value={step} aria-label="Journey progress" />
      {activity ? (
        <p>{step === 1
          ? "Review the distribution and account history below. High volume alone does not establish suspicious intent."
          : step === 2
          ? "The Payroll reference compares observed activity with synthetic assumptions. Check the comparison below; missing history remains unknown."
          : step === 3
          ? "Open Evidence and uncertainty below. Check alternative explanations and recommended verification."
          : "Review the observed similarities and gaps. This comparison cannot verify the account's purpose or clear an alert."}</p>
      ) : (
        <p>{step === 1 ? "Open the simulator below and review the illustrative assumptions."
          : step === 2 ? "Compare projected alerts with available daily review capacity."
          : step === 3 ? "Change Analysts from five to one and inspect the recalculated capacity."
          : "Compare the frozen BGT and CTGI operating points. Projections depend on synthetic test rates and your assumptions."}</p>
      )}
      <div className="row">
        {activity && step === 2 && <button onClick={() =>
          document.querySelector('[data-testid="comparison"]')?.scrollIntoView({ block: "center" })}>View comparison</button>}
        {activity && step === 3 && <button onClick={revealEvidence}>Review evidence</button>}
        {activity && step === 4 && evidence.data?.comparison && <p>
          {evidence.data.comparison.metrics.filter((m: any) => m.status === "matched").length} matching signals ·{" "}
          {evidence.data.comparison.metrics.filter((m: any) => m.status === "unknown").length} unknown. Verify purpose independently.
        </p>}
        {step > 1 && <button onClick={() => go(undefined, { journey: p.journey, jstep: step - 1 })}>Back</button>}
        {step < 4 && <button className="primary" onClick={next}>Next step</button>}
        {step === 4 && <>
          {activity && <button onClick={revealEvidence}>Explore supporting evidence</button>}
          {activity && <button onClick={() => go("evaluation", { dataset, journey: "impact", jstep: 1 }, true)}>Evaluate banking impact</button>}
          <button onClick={() => go("evaluation", { dataset, journey: null }, true)}>View model evaluation</button>
          <button onClick={() => go("overview", {}, true)}>Return to Dashboard</button>
        </>}
        <button onClick={() => go("overview", {}, true)}>Exit journey</button>
      </div>
    </section>
  );
}
