# Financing pathways for a Bitcoin treasury company

Replication materials for v09 of Murray A. Rudd’s journal manuscript, *Financing pathways for a Bitcoin treasury company: robust decision making and shareholder outcomes at Strategy*.

A Bitcoin treasury company can meet its debt payments while missing a preferred dividend or leaving less Bitcoin behind each common share. This study reconstructs Strategy’s financing history and compares eight financing policies under matched futures. It asks which pathways protect each investor objective and what an investor must believe about financing access, spending authority, and the use of proceeds for that protection to hold.

## Find a result

| Journal material | Evidence |
| --- | --- |
| Financing history and filed opening balances | [Historical reconstruction at the pinned commit](https://github.com/murrayrudd/strategy-financing-feasibility/tree/29762c888d69e504a81b53b508d3fa8d6d26e862), [source documents](docs/primary-sources.md) |
| Attainment of payment and shareholder objectives in June 2031 and June 2033 | [Table 3](tables/table-3.csv), [October model counts for all eight policies](sources/october/attainment.json) |
| Main and challenge futures, scenario discovery, regret and matched financing | [October RDM release v2.0.0](https://github.com/murrayrudd/strategy-financing-rdm-v2/releases/tag/v2.0.0), [October model results used in this manuscript](sources/october/) |
| June restrictions on reserve and Bitcoin sale proceeds, uncertain noteholder exercise, and financing timing | [Protocol](june/protocol.md), [primary and timing records](june/records/), [paired results](june/results/), [Table 6](tables/table-6.csv) |
| July–September observations discussed in Section 5.2 | [Figure 6. Sources and uses of cash](figures/figure-6.png), [consolidated cash statements](sources/quarter-cash-statements.csv), [issuance and Bitcoin sale disclosures](sources/quarter-cash-flows.csv), [filed quarter-end inputs](sources/quarter-end.csv), [share definitions and dividend terms](docs/primary-sources.md) |
| Six figures, six main tables and four appendix tables | [Journal exhibit map](docs/manuscript-map.md), [original artwork](figures/), [tables](tables/), [captions and notes](docs/captions.csv) |

## Reproduce the journal exhibits

Use Python 3.12. From the repository directory, run

```bash
python -m pip install -r requirements.txt
python reproduce.py quick
```

After installation the quick rebuild runs offline. It renders six figures in PNG, SVG and PDF, rebuilds five numerical tables from the archived results and inputs, checks their values against the manuscript, and exports five descriptive tables. It also checks the opening Bitcoin-per-share break-even calculation, the accumulation near miss, the dated shortfalls, the paired timing check, the observed September share ratios, and the balance of third-quarter cash sources and uses. Outputs appear in `build/quick/`. Supply a fresh `--work` directory for another run.

## Repeat the June experiment

```bash
python reproduce.py june --workers 4
```

This command downloads and checks the complete October release, applies the journal extension in a separate model directory, and runs the primary comparison and the subsequent timing check. The primary design crosses two spending regimes and two management forecasts for the same 125 futures under two financing policies. The 1,000 trajectories yield 2,000 endpoint records. The additional timing check replays 250 trajectories. The script compares all 12 rebuilt result files with the distributed records, including 500 control endpoints checked against the October model. [Run options and verification](docs/reproduction.md)

With pooled funding and an informed put forecast, 117 of 125 common-financing paths service all cash obligations through June 2033. With the June restrictions and a fixed 50% forecast, five do. The corresponding counts for STRC retirement are 119 and 15. Table 6 gives all four combinations so readers can distinguish spending authority from management’s information. Counts describe the tested futures. [Table 6](tables/table-6.csv)

## Citation and rights

Cite the journal manuscript when discussing its findings and identify the release or commit used for replication. The two prior working papers have their own citations and frozen research records. [Citation metadata](CITATION.cff) · [Source versions](sources/versions.json) · [License scope](LICENSE_SCOPE.md)

Murray A. Rudd · [ORCID](https://orcid.org/0000-0001-9533-5070) · [SSRN](https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=5958022) · [Google Scholar](https://scholar.google.co.uk/citations?hl=en&user=84qbofEAAAAJ)
