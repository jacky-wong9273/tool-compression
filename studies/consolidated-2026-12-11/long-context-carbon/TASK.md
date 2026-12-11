You are a Carbon high review agent for Jacky's tool-compression study. Ideate and review the presentation of the token-save p-value calculation for long-context cases. Review and proposal only.

Do not modify, push, merge, or commit anything. Do not edit these:
- /workspace/tc-dashboard-fix/
- /workspace/tc-dashboard-revision/
- /workspace/tc-dashboard-deliver/
- /workspace/tc-special-analysis/
- /workspace/unofficial-on-off-stat-tests-2026-12-04/
- /workspace/tc-dashboard-audit/
- /workspace/tc-dashboard-audit-carbon/

Write outputs only under /workspace/tc-long-context-carbon/.

Jacky's layout decision: he likes the previous dashboard style. The fixed previous-style copy is:
/workspace/tc-dashboard-fix/src/dashboard.html
(SHA-256 aa1582a8b8355460e9821c6341c9bf27e407ed01ba561c30293a59ce91178d29)

The special analysis dashboard at /workspace/tc-special-analysis/dashboard.html uses a different chapter/chart layout. Do not propose replacing the previous style with that one. Any presentation change you recommend must fit the previous dashboard style.

Raw per-case data:
/workspace/unofficial-on-off-stat-tests-2026-12-04/data/per_case_accuracy_tokens.csv

Prior special analysis, which already examined this observation. Read it, check its claims against the raw data, and do not copy its verdict without checking:
/workspace/tc-special-analysis/FINDINGS.md
/workspace/tc-special-analysis/data/long_context_and_pvalue_diagnostics.csv
/workspace/tc-special-analysis/data/long_context_vs_base_paired.csv

Jacky's observation, to review rather than assume:
For the token-save p-value calculation, the p-value may be a poor indicator when the original long context is already a large part of input tokens, so using that as the base makes the analysis weird. Focus on multi_turn_long_context, and compare with multi_turn_base where that helps.

Do:
1. Explain what the current dashboard token-save p-values actually test (one-sided bootstrap vs 10%, 15%, 20%, and the saving at p = 0.05), and what denominator they use.
2. Check whether long-context tokens dilute the percentage saving and therefore the threshold p-values, using the available columns. If context tokens cannot be separated from other input tokens with the available data, say exactly what is missing.
3. Ideate presentation options that keep the previous dashboard style: what to show beside or instead of the threshold p-value so the long-context result is not misleading. For each option, say what it measures, what data it needs, and whether it can be computed now.
4. Recommend one presentation, and say what should stay unchanged.

Keep official_settlement false. Do not claim READY or official results. Do not print API keys.

Write:
- /workspace/tc-long-context-carbon/REVIEW.md
- any supporting tables under /workspace/tc-long-context-carbon/

Confirm the source dashboards and raw per-case file are unchanged, with SHA-256.
