# tool-compression

Unpaid Evaluation Protocol v1.1 scaffold for description-only compression of native function-calling requests, built on the Week 1 prototype.

The revised proposal, `Controlled_Tool_Description_Compression_Proposal_Revised.tex`, is the source of truth for the study design. `EVALUATION-PROTOCOL-v1.1.md` is the scientific protocol. `OPERATIONAL-NOTE-v1.1.md` covers launch and authorization. `Controlled_Tool_Description_Compression_Agent_Plan.md` keeps the Week 1 handoff as history and states the current handoff. That plan names an unrevised `.tex`; the revised proposal wins. `SPECIFICATION.md` records the `week1.0` reference configuration.

`evidence/WEEK1_EVIDENCE_PACKET.md` is the historical Week 1 record, including the stop recommendation. This package does not rewrite it. Paid inference is not included and is not authorized.

The reference configuration stays at `r=0.75`, Jaccard neighbours of at least 1/5, at most two neighbours, and `lambda=1/2`. P, I, and C keep separate implementation traces. L is a reporting label only. Where their complete requests coincide, those requests are reported as L. E is TSCG `compressDescriptions` at its own pinned operating point. The reference comparison is C versus U at `r=0.75`, with C represented by L where those requests coincide. That representation is not evidence that the contrast term was tested: primary `f` is still 0. E versus U is a separate report and cannot pass the C–U target. The denominators stay `multiple` 200, `simple_python` 400, and `irrelevance` 240.

Official accuracy and provider-usage measurement stay out of scope until a separate authorization and a spending ceiling. The 10% mean provider-input target is unchanged and unresolved. Local token counts do not establish it.

The v1.1 commands do not vendor BFCL or TSCG. Check out the commits named in `evidence/WEEK1_EVIDENCE_PACKET.md`, then run:

```bash
pip install -e ".[test]"
pytest -q
python -m tool_compression characterize --bfcl-root PATH_TO_GORILLA --out evidence/week1_characterization.json
python -m tool_compression arm-e --bfcl-root PATH_TO_GORILLA --tscg-root PATH_TO_TSCG --out evidence/week1_arm_e.json
python -m tool_compression packet --characterization evidence/week1_characterization.json --arm-e evidence/week1_arm_e.json --out evidence/WEEK1_EVIDENCE_PACKET.md
```

`characterize` and `arm-e` read the local checkouts and write counts, hashes, and the packet. They do not call a model. A local token count is not the 10% provider-input target.

`studies/clean-start-usx/` is a separate study. It is not part of Evaluation Protocol v1.1, and `official_settlement` stays false. That study vendors the unmodified BFCL scoring prompts at gorilla `6ea57973c7a6097fd7c5915698c54c17c5b1b6c8`, the U/S/X/SX renders, a sender that can later persist scorable outputs and billed usage, and a frozen pilot of the in-scope multi-tool questions. `web_search_base` and `web_search_no_snippet` are out of the study because they call billable SerpAPI. `studies/clean-start-usx/NOTE.md` is the package note. Nothing in that package calls a provider on import or on the default command path.

```bash
python -m tool_compression clean-start manifest
python -m tool_compression clean-start freeze
python -m tool_compression clean-start run --pilot --out /tmp/clean-start-dry
```

The evaluation scaffold reads the committed Week 1 hashes and does not need those checkouts:

```bash
python -m tool_compression manifest
python -m tool_compression inspect-suffix
python -m tool_compression groups
```

`manifest` prints the reference pins, denominators, and the unset execution record. `inspect-suffix` reports what the handler float sentence carries after conversion. `groups` counts provisional exact-request groups for U, L, and E. None of these commands calls a model. `FLOAT_SUFFIX_INSPECTION.md` records the suffix inspection. No preparation output was regenerated: the `week1.0` implementation was checked against the pinned OpenAI completions conversion and left unchanged.

`studies/unofficial-on-off-stat-tests-2026-12-04/` archives the full-set statistical tests of the completed thinking-on and thinking-off flies (requested 4 Dec 2026). On 2026-12-04 ~10:16 HKT, Jacky accepted those results as the official results of the completed flies (`SETTLEMENT.md` in that folder). The study pin `official_settlement` remains false. This study is not Evaluation Protocol v1.1 and does not extend it. This is not READY. The folder name is historical. It does not change this package's evaluation scaffold. `dashboard.html` in that folder is one self-contained page of the generated tables. Open the file itself. Rebuild it with `build_dashboard_html.py` after the data files change. The page does not settle the protocol and does not mark the study READY.
