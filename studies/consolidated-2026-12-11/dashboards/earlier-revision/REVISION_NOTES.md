# Dashboard revision (10 Dec 2026)

## Outputs
- `/workspace/tc-dashboard-revision/dashboard.html` (self-contained)
- `/workspace/tc-dashboard-revision/data/` — generated CSVs + `revision_packet.json`
- `/workspace/tc-dashboard-revision/scripts/generate_revision_data.py`
- `/workspace/tc-dashboard-revision/scripts/build_dashboard.py`
- `/workspace/tc-dashboard-revision/shots/` — headless Chrome screenshots

## Removed
- Disclaimer banner tags and sentences (OFFICIAL RESULTS / NOT OEP / NOT READY)
- Sidebar “Personal study / not a product”
- Footer “Not OEP v1.1 settlement / Not READY”
- Accuracy · pairwise and Token saving · pairwise as separate views
- Non-control pairwise columns (S vs SX, X vs SX, etc.) from the main table
- S vs 15% reduction special analysis
- “S vs X when X fired” strata view (replaced by S vs X special analysis on the two X-full sets)

## Kept / added
- Thinking on / off / side by side
- Accuracy pairing Auto / all_ids / both_finished (default Auto = on→all_ids, off→both_finished)
- One Results table: 14 sets × raw accuracy + accuracy H0 vs U + token-save H1 thresholds
- Collapsible X and SX column groups (default collapsed)
- Gray + black diagonal NA for X/SX except memory_kv and memory_vector
- Independence special analysis (multiplicative tokens + multiplicative accuracy) on those two sets
- S vs X special analysis on those two sets

`official_settlement` remains false in the embedded packet. Not READY.
