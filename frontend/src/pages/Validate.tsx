import { Simulator } from "../components/Intelligence";
import { useData, labels, num, readable } from "../api/client";
import { Facts, Wait, Table, Stats } from "../components/shared";
import { useSpace } from "../store/workspace";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  LineChart,
  Line,
  CartesianGrid,
} from "recharts";
export function Datasets() {
  const q = useData("datasets"),
    { go } = useSpace();
  return (
    <>
      <p>
        Original synthetic ledger · India replays verified source scores with
        simulated INR and channels · independent cases use graph evidence only.
        KYC unavailable. No raw uploads.
      </p>
      <Wait q={q} />
      {q.data?.items.map((d) => (
        <details className="catalog" key={d.dataset}>
          <summary>
            <b>{labels[d.dataset]}</b> · {num(d.records)} records ·{" "}
            {d.compatibility}
          </summary>
          <div className="row">
            <h3>{labels[d.dataset]}</h3>
            <small>
              {d.dataset} · {d.status} · {d.compatibility}
            </small>
            <button
              onClick={() => go("overview", { dataset: d.dataset }, true)}
            >
              Open dataset
            </button>
          </div>
          <p>
            {num(d.records)} records · {d.provenance}
            {d.subset && (
              <>
                {" "}
                · Selected subset of {num(d.subset.full_benchmark_rows)} rows (
                {d.subset.coverage_pct}%). Incomplete graph coverage; not
                full-dataset totals.
              </>
            )}
          </p>
          <details>
            <summary>Schema & quality</summary>
            <Facts
              items={{
                ...Object.fromEntries(d.columns || []),
                quality: d.quality,
                ...(d.quality_scope ? { quality_scope: d.quality_scope } : {}),
                ...(d.subset ? { score_source: d.subset.score_source } : {}),
                modified:
                  d.modified_epoch &&
                  new Date(d.modified_epoch * 1000).toISOString(),
              }}
            />
          </details>
        </details>
      ))}
    </>
  );
}
const pct = (v: number) => (100 * v).toFixed(3) + "%";
const model: Record<string, string> = {
  Current: "Transaction only",
  Logistic: "Weighted logistic regression",
  B: "Behavioural",
  BG: "Behavioural + graph",
  BT: "Behavioural + temporal",
  BGT: "Behavioural + graph + temporal",
  CTGI: "Full CTGI",
};
function Bars({ rows, percentage }: any) {
  return (
    <div className="chart">
      <ResponsiveContainer>
        <BarChart layout="vertical" data={rows}>
          <XAxis
            type="number"
            tickFormatter={
              percentage ? (v) => Math.round(v * 100) + "%" : undefined
            }
          />
          <YAxis type="category" dataKey="name" width={178} interval={0} />
          <Tooltip formatter={percentage ? (v) => pct(Number(v)) : undefined} />
          <Bar dataKey="value" fill="#28765b" isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Evaluation() {
  const all = useData("evaluation/comparison"),
    curve = useData("evaluation/pr"),
    sh = useData("evaluation/shap"),
    graph = useData("evaluation/graph"),
    card = useData("evaluation/card"),
    ab = useData("evaluation/ablation");
  const r = all.data?.result,
    m = r?.test?.CTGI,
    b = r?.test?.BGT,
    pr = curve.data?.result.display_ctgi || curve.data?.result.test?.CTGI?.pr;
  return (
    <>
      <p className="notice">
        Synthetic SAML-D test partition · benchmark results do not establish
        real Indian banking performance.
      </p>
      <Simulator />
      {[all, curve, sh, graph, card, ab].map((q, i) => (
        <Wait key={i} q={q} />
      ))}
      {r && (!m || !b) && <p>Both held-out model results are required for a comparison.</p>}
      {m && b && (
        <>
          <Stats
            items={{
              "Selected model": r.selected,
              "Average precision": pct(m.ap),
              Precision: pct(m.precision),
              Recall: pct(m.recall),
              F2: pct(m.f2),
            }}
          />
          <div className="insight">
            <strong>Context-Aware Temporal Graph Intelligence · CTGI</strong>
            <p>
              These are synthetic transaction results. Account priorities are
              heuristics and network candidates are review leads. Adding context
              to the behavioural, graph and temporal model (BGT) at their
              respective frozen cutoffs changed precision from{" "}
              {pct(b.precision)} to {pct(m.precision)} and recall from{" "}
              {pct(b.recall)} to {pct(m.recall)}. False positives fell from{" "}
              {num(b.matrix[0][1])} to {num(m.matrix[0][1])}. Missed positives
              rose from {num(b.matrix[1][0])} to {num(m.matrix[1][0])}.
            </p>
          </div>
          <div className="grid2">
            <section>
              <h3>Average precision by model</h3>
              <small>Weighted XGBoost variants and logistic regression</small>
              <Bars
                percentage
                rows={Object.entries(r.test).map(([name, v]: any) => ({
                  name: model[name] || name,
                  value: v.ap,
                }))}
              />
            </section>
            <section>
              <h3>Precision vs recall · CTGI</h3>
              <small>
                Recall on horizontal axis · precision on vertical axis
              </small>
              {pr && (
                <div className="chart">
                  <ResponsiveContainer>
                    <LineChart
                      data={pr[0].map((recall, i) => ({
                        recall,
                        precision: pr[1][i],
                      }))}
                    >
                      <CartesianGrid stroke="#eee" />
                      <XAxis
                        tickFormatter={(v) => Math.round(100 * v) + "%"}
                        type="number"
                        dataKey="recall"
                        domain={[0, 1]}
                      />
                      <YAxis
                        tickFormatter={(v) => Math.round(100 * v) + "%"}
                        domain={[0, 1]}
                      />
                      <Tooltip
                        labelFormatter={(v) => "Recall " + pct(Number(v))}
                        formatter={(v) => pct(Number(v))}
                      />
                      <Line
                        dataKey="precision"
                        strokeWidth={3}
                        stroke="#28765b"
                        dot={curve.data?.result.display_ctgi ? false : { r: 2 }}
                        strokeOpacity={curve.data?.result.display_ctgi ? 1 : 0}
                        isAnimationActive={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
            <section>
              <h3>Feature ablation · test</h3>
              <Table
                rows={Object.entries(ab.data?.result.test || {})}
                cols={{
                  Variant: (r) => model[r[0]] || r[0],
                  AP: (r) => pct(r[1].ap),
                  Recall: (r) => pct(r[1].recall),
                  F2: (r) => pct(r[1].f2),
                }}
              />
              <p>
                Average precision summarizes the ranking across thresholds.
                Precision and recall depend on each frozen decision cutoff.
              </p>
            </section>
            <section>
              <h3>Mean absolute TreeSHAP</h3>
              <Bars
                rows={Object.entries(sh.data?.result.importance || {})
                  .map(([name, value]) => ({ name: readable(name), value }))
                  .sort((a: any, b: any) => b.value - a.value)
                  .slice(0, 8)}
              />
            </section>
            <section>
              <h3>Confusion matrix</h3>
              <Table
                rows={m.matrix.map((v, i) => [
                  i ? "Positive" : "Negative",
                  ...v,
                ])}
                cols={{
                  Actual: 0,
                  "Predicted negative": 1,
                  "Predicted positive": 2,
                }}
              />
              <h3>Daily review capacity</h3>
              <Table
                rows={Object.entries(m.capacity)}
                cols={{
                  Slots: 0,
                  Precision: (r) => pct(r[1].precision),
                  Recall: (r) => pct(r[1].recall),
                }}
              />
            </section>
            <section>
              <h3>Graph fixtures</h3>
              <Table
                rows={graph.data?.result.fixtures}
                cols={{
                  Case: "case",
                  Accounts: "nodes",
                  Events: "edges",
                  Candidate: (r) => String(r.candidate),
                }}
              />
            </section>
          </div>
        </>
      )}
      <details>
        <summary>Methodology & limitations</summary>
        <pre>{card.data?.result}</pre>
      </details>
    </>
  );
}
