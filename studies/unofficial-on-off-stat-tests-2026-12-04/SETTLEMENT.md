# Official results acceptance — 4 Dec 2026

On 2026-12-04 at about 10:16 HKT (Asia/Hong_Kong), Jacky asked that the completed thinking-on and thinking-off full-set results, including the statistical tests, be treated as official results.

These are the official results of those completed full-set flies. This is not READY. The study pin `official_settlement` remains boolean `false`. This study is not Evaluation Protocol v1.1, it does not extend that protocol, and the committed full-fly cost gate refuses `official_settlement` other than false. Live `run.json` files and source `OFFICIAL_SETTLEMENT` were not changed.

## Scope

- Thinking-off full-set packet: `/home/box/cos/unofficial-full-set-thinking-off-2026-12-03-2226` (not vendored in this repository)
- Thinking-on full-set packet: `/home/box/cos/unofficial-full-set-thinking-on-2026-12-04-0830` (not vendored in this repository)
- Statistical tests (both thinking modes): this directory, `studies/unofficial-on-off-stat-tests-2026-12-04/` (produced at `/home/box/cos/unofficial-on-off-stat-tests-2026-12-04`)
- Repository documentation PR (open, not merged): https://github.com/jacky-wong9273/tool-compression/pull/35
- Dashboard of these results: `dashboard.html` in this directory, one self-contained file. Jacky accepted that chrome at 10:30:54 HKT on 4 Dec 2026 (“Looks good.”). On 2026-12-05 ~00:14 HKT he asked for this single file instead of a page that has to be served. Open the HTML file. Rebuild it with `python3 build_dashboard_html.py` after the data files change. He will place the file on Backblaze B2 later. It does not change `official_settlement`, and it is not READY.

The folder names and earlier report banners still say unofficial because that is how the packets were produced. This note records the later acceptance. Headline numbers are unchanged.

## Caveats that remain part of the official record

- Thinking-on `memory_vector` S versus U 40.15% is a one-case effect (`memory_vector_98-student-18`). Without it, that set’s S saving is 13.20% and is not significant. The result to use at p=0.05 for that set is the reported lower bound, not 40%.
- Pooled S versus U token saving at p=0.05 is +14.47% thinking-on and +14.87% thinking-off (four-arm complete-case +14.92%). Point estimates are 17.19% and 16.50%.
- Thinking-off unique finished is 12,913 of 12,952, with 39 skips, including 30 `memory_rec_sum` questions never run on U after `memory_rec_sum_prereq_2-customer-2` U skipped. Preferred complete-case token N is 3,096. All-ids treats skips as incorrect.
- No pooled pairwise accuracy difference is statistically significant in either mode. Set-level accuracy contrasts that stand out are in the memory sets.
- Tiny-N sets (`live_parallel` N=2, `live_relevance` N=11) have almost no power.
- Raw p-values are primary; multiplicity still applies.
