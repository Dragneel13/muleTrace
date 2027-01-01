# End to end test report

Local Chrome over HTTPS used the sanitized guest image and disposable SQLite storage. The guest suite passed 18 tests in 4.9 minutes. Offline browser tests passed 3 in 2.1 minutes. Backend passed 43 in 60.737 seconds. Core passed 24 in 94.185 seconds. Guest security passed 5. Logs live in .cloud-state/p4.

The guided complaint, network, trace, Copilot and case export were exercised by Phase 3 tests. Phase 2 covers payroll comparison, evidence citations, simulator controls and trace snapshots. Guest tests cover independent contexts and unauthorized export. Local security tests cover expiry and reset. Phase 3 browser checks cover six widths, keyboard, zoom and recoverable failures. Screen reader coverage and exhaustive partial responses remain open.

Run the commands in the Phase 3 report with the generated guest package and local provider. The independent audit adds tests/test_audit_phase4.py for financial arithmetic and boundary cases. The initial oracle harness consumed an unrelated fixture requiring a database. It was corrected to select the synthetic fixture before the final run.
