# Journal manuscript to evidence

The numbering below follows *Financing pathways for a Bitcoin treasury company: robust decision making and shareholder outcomes at Strategy*, journal draft v03. The [historical commit](https://github.com/murrayrudd/strategy-financing-feasibility/tree/29762c888d69e504a81b53b508d3fa8d6d26e862) supplies the early reconstruction. The [October v2.0.0 release](https://github.com/murrayrudd/strategy-financing-rdm-v2/releases/tag/v2.0.0) supplies the later instrument checks and long-horizon RDM experiment. In the October paper Table 5 covered matched financing. In the journal paper **Table 5 is the June spending-authority and put-forecast experiment.**

## Figures

| Journal figure | What to inspect | Where it comes from |
| --- | --- | --- |
| [1. Financing history and verification periods](../figures/figure-1.png) | [Events](../sources/timeline.csv) and [both verification windows](../sources/verification-windows.csv) | Filed corporate decisions and the scope of the early and later reconciliation. [Source notes 2–9](primary-sources.md) |
| [2. RDM workflow](../figures/figure-2.png) | [Workflow nodes and arrows](../sources/diagrams.json) | Corporate and external inputs, eight policy choices, dated ledger and three comparisons. [October design](../sources/october/rdm_protocol.json) |
| [3. From decision to payment](../figures/figure-3.png) | [Transaction sequence](../sources/diagrams.json) | Commitment, settlement, payment and the next decision. [October engine](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/c1f6438221e216480d1e9639e8efc92cdddd13f6/model/simulation.py), [June implementation](../june/board_rules.py) |
| [4. Attainment by policy and date](../figures/figure-4.png) | [Counts for every panel and cell](../sources/october/attainment.json) | `results/analysis/robustness_summary.json` joined to `analysis/bitcoin_per_share_analysis.json` in the October model. Each cell uses 2,000 main futures, continuation valuation and the baseline annual allowance. |
| [5. Regret by investor objective](../figures/figure-5.png) | [Eight policy rows, medians and 90th percentiles](../sources/october/regret.csv) | October `publication/figure_data/figure_7_regret_objectives.csv`. Both panels use the 1,740 main futures in which all eight policies maintain cash service at June 2033. The Bitcoin panel uses thousands of satoshis. |
| [6. Substituting STRC at matched funding](../figures/figure-6.png) | [90 paired changes](../sources/october/matched-funding.csv), [reference and alternative cohort counts](../sources/october/funding-cohort.json) | October `publication/figure_data/figure_5_matched_funding.csv`. Of 92 matched main futures, two alternative cash failures are retained in the attainment count. The scatter uses the 90 paired survivors. |

All six figures have an [executable plotting script](../scripts/plots.py). [Captions and table notes](captions.csv) give the display conventions used in the manuscript.

## Tables and appendices

| Journal table | Inputs and calculation |
| --- | --- |
| [1. Claims on Strategy’s treasury](../tables/table-1.csv) | Descriptive terms as of June 30, 2026. [Preferred terms](../sources/october/preferred_terms.json), [debt terms](../sources/october/debt_terms.json), and [certificates and indentures](primary-sources.md) |
| [2. Candidate policies and objective tests](../tables/table-2.csv) | Financing families and liquidity targets, payment-path versus endpoint tests, economic share denominator. [Design](../sources/october/rdm_protocol.json), [opening](../sources/october/opening.json) |
| [3. Scenario-discovery warnings](../tables/table-3.csv) | [All 96 validation flags and the three displayed fits](../sources/october/scenario-discovery.json). Density is hits divided by cases flagged. Coverage is hits divided by all failures. Counts in the last column span 32 settings per outcome. |
| [4. Distribution screens](../tables/table-4.csv) | [Joint counts for 125 main and 128 challenge futures](../sources/october/distribution-screens.json). Select continuation valuation and June 2033, then compare common financing, ordinary STRC retirement and protected retirement across five screens. |
| [5. June board restrictions and note puts](../tables/table-5.csv) | The quick rebuild counts the June 2033 endpoints in the [primary groups](../june/records/primary_groups.jsonl.gz) by authority, forecast and policy. Each cell has 125 matched futures. [Attainment at both dates](../june/results/attainment.csv) and [paired gains and losses](../june/results/paired_changes.csv). |
| [A1. Corporate opening](../tables/table-A1.csv) | [June opening balances](../sources/october/opening.json), [common quote anchor](../sources/october/rdm_protocol.json) and the instrument reconciliation in the complete October archive. The designated reserve is an allocation within recorded assets. |
| [A2. Convertible notes](../tables/table-A2.csv) | Recalculated principal, coupon, nominal put date and maturity for all six instruments, reading the [contract terms](../sources/october/debt_terms.json). |
| [B1. Uncertainty ranges and branches](../tables/table-B1.csv) | [24 continuous inputs and 11 categorical settings](../sources/october/rdm_protocol.json). The October release supplies the full scenario coordinates. |
| [B2. Comparison groups and eligibility](../tables/table-B2.csv) | [Shared-survival counts](../sources/october/shared-survival.json), [matched funding](../sources/october/funding-cohort.json), [June forecast design](../june/protocol.md) and the [October comparison guide](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/c1f6438221e216480d1e9639e8efc92cdddd13f6/docs/MANUSCRIPT_MAP.md) |

## Following the seven comparisons

| Methods and Results | Record for checking the interpretation |
| --- | --- |
| 3.1 / 4.1. Historical reconstruction | The [original quarterly reconstruction](https://github.com/murrayrudd/strategy-financing-feasibility/blob/29762c888d69e504a81b53b508d3fa8d6d26e862/validation/historical_validation.py) produces the historical ledger, flow inputs and event-local replays. The October archive’s `model/results/instrument_historical_replay.json` gives the later transaction checks and two unresolved bridges. |
| 3.2 / 4.2. Policies and futures | [Policy definitions and sampling](../sources/october/rdm_protocol.json) and [attainment](../sources/october/attainment.json). The October archive’s `model/results/analysis/closure_tail_results.json` gives the extra-year financing closure tests. |
| 3.3 / 4.3. Investor objectives | [Opening](../sources/october/opening.json), [transaction costs](../sources/transaction-costs.json), and [selected endpoints](../sources/october/path-examples.json). The quick rebuild calculates the opening break-even issue price, the closest accumulation outcome, and both policies for `main_0000`. |
| 3.4 / 4.4. Scenario discovery | [Fitted warning regions and evaluation counts](../sources/october/scenario-discovery.json). Full PRIM records are in `model/results/analysis/scenario_discovery.json` in the October archive. |
| 3.5 / 4.5. Opportunity costs | [Regret by policy](../sources/october/regret.csv) and [shared-survival denominators](../sources/october/shared-survival.json). A policy can lead the comparison even where Bitcoin per share falls below opening. |
| 3.6 / 4.6. Matched funding and structural sensitivity | [Paired changes](../sources/october/matched-funding.csv), [distribution screens](../sources/october/distribution-screens.json) and [dated losses in challenge_0267](../sources/october/path-examples.json). The October archive contains the ordinary and protected transaction traces for that future under both valuations in `model/results/technical_revision/traces/`. |
| 3.7 / 4.7. June authority and put forecasts | [Protocol](../june/protocol.md), [opening-day comparison](../june/results/opening_case_check.csv), [first missed put in main_0032](../june/results/main_0032_first_shortfall.json), [joint-success paths](../june/results/joint_cases.csv), and [timing sensitivity](../june/results/timing_paired.csv). The primary comparisons and subsequent timing refinement have distinct record files. |

Section 5.2 draws on the [quarter-end holdings and share counts](../sources/quarter-end.csv). The September Form 10-Q gives both share denominators. The October 29 announcement documents approval on October 28 and the November 1 effective date for daily STRC dividends. These observed changes enter the discussion after the model’s documentary cutoff. [Primary sources, note 13](primary-sources.md)
