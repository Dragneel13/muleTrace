# MuleTrace AI 2.0 · Judge walkthrough

Open [the existing guest demonstration](https://muletrace-jagteraho-567f.vercel.app/).
The changes in this checkout are local and require a separately approved deployment
before they appear at that URL. No account or access code is needed for the
existing guest release. Allow first-party cookies. The first connection may take
time while the service starts. Use the visible retry if it fails.

For the updated local version, start the prepared offline bundle with
`Start MuleTrace.cmd`, or run the development services described in the README.
Open Overview and choose a guided investigation. The introduction can be
collapsed and reopened. No transaction ID entry is required.

## Reported scam

1. Select **Trace a Reported Financial Scam**. The initial simulated payment
   is from D01 to D02 for ₹9,000.
2. Select **Reveal subsequent transfers**, then **Inspect detected network**.
   The fixture contains five events and six accounts. Inspect the arrows and
   patterns as leads requiring review.
3. Select **Trace original payment**. The saved calculation should show
   ₹9,000 reported and attributable, ₹0 unresolved, and ₹21,000 observed
   movement. Multiple hops can move the same principal.
4. Select **Explain with Copilot** and ask what remains unresolved. Inspect
   the citations and opening-balance limitations.
5. Select **Save to case**, review the editable title and reason, and save.
   In Cases, use **Download investigation report (PDF)** or
   **Export evidence package** for JSON. Export before ending the guest session.

## Potential false positive

1. From Overview select **Is This Suspicious or Legitimate?**
2. Review the simulated distribution and select **Next step**. The Payroll
   reference compares two generated periods in a separate synthetic fixture.
3. Inspect the observed values, assumptions and unknowns. Advance and open
   **Evidence and uncertainty**. Similarity does not establish purpose or
   dismiss an alert.
4. Review the summary and return to the dashboard. The original payroll
   scenario remains separate from the additional historical fixture.

## Banking workload

1. Select **Can Your Investigation Team Handle the Workload?** The simulator
   opens in Model Evaluation.
2. Review the illustrative defaults of 100,000 daily transactions, five
   analysts, eight hours, ten minutes and ₹100 per review.
3. Advance to staffing and change Analysts to one. Capacity changes from
   240 to 48 reviews per day. Read the projected alert volume and same-day
   excess from the frozen BGT and CTGI operating points.
4. Reset assumptions or return to Model Evaluation. Projections assume
   benchmark rates and uniform review effort. They are not realized savings.

## Independent investigation and recovery

Use Risk Alerts to filter and sample matching transactions, Accounts to
inspect history, Network Explorer to change graph bounds, and Money Trails
to change the reported amount. Data Management identifies the active source.
Cases contains saved evidence, notes, review decisions and exports.

If a record has insufficient history, the comparison should remain unknown.
If the service is unavailable, retry and retain the current page. If a guest
session expires, start a new session; previously expired guest records may be
removed. Use the offline launcher if the hosted service cannot be reached.
Do not enter real customer information.

## Suggested three-minute narration

| Time | Demonstration |
|---|---|
| 00:00–00:15 | Explain the investigation problem. |
| 00:15–00:30 | Show Overview and synthetic provenance. |
| 00:30–00:55 | Reveal transfers and inspect the network. |
| 00:55–01:20 | Explain principal versus repeated movement. |
| 01:20–01:40 | Ask Copilot about evidence and limitations. |
| 01:40–02:00 | Compare the payroll reference. |
| 02:00–02:15 | Save a case and download a report. |
| 02:15–02:40 | Change staffing in the simulator. |
| 02:40–02:55 | Show held-out metrics and their limitations. |
| 02:55–03:00 | Close with human review and external validation needs. |

This schedule is a suggested narration, not a measured completion time.
The prototype cannot confirm criminal involvement, prove ownership or guarantee
fund recovery. All scenarios and operational projections are synthetic.
