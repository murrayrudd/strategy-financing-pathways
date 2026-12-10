# Strategy financing pathways under the June board rules

The June experiment first appeared in manuscript v02. Sections 3.7 and 4.7 and [Table 6](../tables/table-6.csv) of v08 report its design and results. The historical and long-horizon baseline remain in their original repositories. The comparative experiment uses a dated ledger. All outcomes are conditional on the policies and futures tested.

## Study and sources

The primary experiment crosses spending authority and information about holder put exercise. Two common-financed 12-month policies face the same 125 preselected futures, producing 1,000 trajectories. Two reporting dates yield 2,000 endpoint records. A separate post-result timing check runs 250 additional trajectories in the June/fixed-50% setting. The four primary cells and this follow-up are identified separately in the files and manuscript. See **protocol.md** for allocation, use, settlement and timing rules.

- [Original RDM release, v2.0.0](https://github.com/murrayrudd/strategy-financing-rdm-v2/releases/tag/v2.0.0), commit c1f6438221e216480d1e9639e8efc92cdddd13f6.
- [June 29, 2026 digital credit and reserve framework](https://www.strategy.com/press/strategy-announces-digital-credit-capital-framework_06-29-2026).
- [June 30, 2026 Form 10-Q, Liquidity and Capital Resources](https://www.sec.gov/Archives/edgar/data/1050446/000105044626000044/mstr-20260630.htm). The company reports $2.40 billion within the reserve at June 30 and no use of the $1.25 billion reserve-building component by July 24.
- [September 30, 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/1050446/000105044626000060/mstr-20260930.htm), used solely for the observed quarterly discussion.

## Result files

| File in results/ | Contents |
|---|---|
| attainment.csv | Table 6 and the corresponding 2031 results. Includes the component objectives, accumulation, and cash/joint success with uninterrupted daily closing reserve coverage. |
| paired_changes.csv | Gains, losses, shared successes and shared failures for each comparison on the same paths. |
| endpoints.csv | All 2,000 primary endpoint records in tabular form with policy, authority, forecast, path hash, first missed obligation, share outcomes and board diagnostics. |
| transitions.csv and new_cash_failures.csv | Changes in cash or joint outcomes and first missed obligations among newly failing cash paths. |
| timing_endpoints.csv and timing_paired.csv | Individual endpoint outcomes and paired changes when unrestricted resources are protected for a year before sizing a sale for a covered bill due within 12 days. |
| opening_case_check.csv | Immediate opening failures and the comparison after excluding the same 26 futures from both arms. |
| joint_cases.csv | The four distinct policy–future combinations attaining joint success under June authority and fixed forecasting. |
| main_0032_first_shortfall.json | State immediately before the first missed debt payment in the illustrative path. |
| case_inputs.csv and verification.json | Original selected scenario coordinates and exact archive/equality checks for the primary design. |

The two gzip-compressed JSONL files in records/ retain the underlying simulation outputs for every cell. The file named in each line identifies one matched future group. Dollar amounts are USD unless stated otherwise. An empty continuous shareholder outcome follows a cash-service failure. Original quarter balances and updates used at opening remain in the tagged release, which also documents the 94 baseline tests.

## Reproduce the records

The supplement uses the Python environment specified in the tagged release. The original code and inputs are available by downloading its complete materials. The procedure makes a fresh model copy, verifies the relevant original hashes, applies the included simulation patch, and runs seven tests of the new authority and information rules. It leaves the original release files intact. Replace the example model path with the materialized **model** directory from the release.

Check the delivered files without additional data:

```bash
python reproduce.py
```

Regenerate the exhibits from the retained groups and verify the baseline endpoints against the release:

```bash
python reproduce.py --mode tables --release-model /path/to/model --work review-tables
```

Rerun all 1,250 trajectories and verify the resulting tables:

```bash
python reproduce.py --mode rerun --release-model /path/to/model --work review-rerun --workers 7
```

The work directory must be new so that previously computed records cannot enter a new run. The complete comparison checks 500 control endpoints against all fields of their release counterparts, 320 exact informed/fixed endpoint matches when actual exercise is 50%, external path identity across every paired comparison, settlement and purpose restrictions, gross reserve-building capacity, and cash reconciliation. The same tests do not establish how frequently these futures will occur or which lawful financing action the actual board would choose.

The simulation patch incorporates the original MIT-licensed model. UPSTREAM-LICENSE.txt carries its copyright notice. Source terms apply to third-party records.

The integrated package also provides an [automatic download and a one-command June rerun](../docs/reproduction.md). The patch installer uses explicit UTF-8 and LF line endings so the verified model hash is portable.
