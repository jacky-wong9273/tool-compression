You are reviewing two audits and then completing the dashboard implementation.

Do not modify the audited source:
- /workspace/tc-dashboard-revision/
- /workspace/unofficial-on-off-stat-tests-2026-12-04/
- /workspace/tc-dashboard-audit/
- /workspace/tc-dashboard-audit-carbon/

Copy the revision into /workspace/tc-dashboard-fix/src/ and make all changes there.
Do not push, merge, or commit.

Step 1. Review and compare:
- Neon audit: /workspace/tc-dashboard-audit/AUDIT.md and mismatches.csv
- Carbon audit: /workspace/tc-dashboard-audit-carbon/AUDIT.md and mismatches.csv
Write /workspace/tc-dashboard-fix/REVIEW.md comparing them: agreements, disagreements, and which findings are real defects that should be fixed. Check disputed points against the files rather than trusting either report.

Step 2. Complete the dashboard implementation in the copy.
Fix every confirmed defect, including:
- both_finished raw accuracy must use the cases shared with control U, not each arm's own finished cases. Default thinking-off memory_rec_sum S should be 93/125 = 74.4%, not 106/155 = 68.4%.
- thinking-on "Both finished" must show the valid values, which equal "All ids" because thinking-on has no unfinished cases. Do not show "—" where values exist.
- A displayed p-value must not contradict the reject/retain label. If p rounds to 0.050 but is below 0.05, show enough decimals, or otherwise make the displayed number consistent with the decision. Do not change the underlying test.
- Pair labels must use one direction consistently. Check whether Results headers "U vs S" are actually reversed relative to the computed comparison before changing them.
- The NA tooltip must not say "X not applied" where X was partly applied.
- Switching All ids vs Both finished must not change a p-value when the underlying data is identical.
- Show sample size n if the audits found it missing and it is needed to read the denominators.
- Do not change the study design, official_settlement (stays false), or NA masking rules for X/SX except the tooltip text.
- Keep the existing layout unless a defect requires a change.

Step 3. Rebuild the dashboard in the copy and verify the fixes from the raw per-case data:
/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv

Write:
- /workspace/tc-dashboard-fix/REVIEW.md
- /workspace/tc-dashboard-fix/CHANGES.md listing each finding, whether it was fixed, and how it was verified
- the fixed dashboard at /workspace/tc-dashboard-fix/src/dashboard.html

Confirm the original /workspace/tc-dashboard-revision/dashboard.html is unchanged.
