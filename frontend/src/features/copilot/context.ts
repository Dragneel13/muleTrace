export const prompts: Record<string, string[]> = {
  alerts: [
    "Why was this transaction flagged?",
    "What evidence should I review next?",
  ],
  accounts: ["Explain account priority", "Are there mitigating factors?"],
  network: [
    "Which patterns were detected?",
    "Explain network connections",
    "Why was escalation withheld?",
  ],
  trails: ["What amount remains unresolved?", "Summarize this trail"],
  cases: ["Draft a case report", "Summarize this investigation"],
  demo: ["Why was escalation withheld?", "Which patterns were detected?"],
  evaluation: ["Compare CTGI with baselines"],
};
export function scopeFor(page: string, p: any, range: any, cutoff?: number) {
  const tx = p.tx != null ? Number(p.tx) : undefined;
  switch (page) {
    case "demo":
      return { dataset: range.dataset, replay: p.session, cutoff };
    case "network":
      return {
        ...range,
        investigation: p.graph,
        focus: p.graph ? p.focus : undefined,
        account: p.graph ? undefined : p.account,
        transaction: p.graph ? undefined : tx,
      };
    case "trails":
      return { ...range, trace: p.trace };
    case "accounts":
      return { ...range, account: p.account };
    case "alerts":
      return { ...range, transaction: tx };
    case "cases":
      return { dataset: range.dataset, case: p.case };
    default:
      return { ...range };
  }
}
