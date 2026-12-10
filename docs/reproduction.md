# Reproduction guide

The June journal experiment extends the October model. The quick rebuild uses the retained records and small October extracts distributed here. Use Python 3.12 and the versions in [requirements.txt](../requirements.txt). Commands below start in the repository root.

| Command | Inputs and result |
| --- | --- |
| `python reproduce.py verify` | Verifies every distributed research file against the root SHA-256 manifest. Uses Python’s standard library. |
| `python reproduce.py quick` | Runs offline. Draws six figures and rebuilds Tables 3–6 and A2. Writes all ten tables plus calculations for the share ratios, dated case examples, opening accretion and the June timing check to `build/quick/`. |
| `python -m scripts.select_inputs` | Retrieves the pinned October ZIP or reuses it from the cache. Re-extracts every compact October input and compares its bytes with the files in this repository. |
| `python reproduce.py june-tables` | Regenerates all 12 June result files from both sets of retained simulation records. Verifies the upstream hashes, applies the patch, runs the seven extension tests, and recovers the September 2028 put from a replay of the illustrative future. |
| `python reproduce.py june --workers 4` | Repeats all 1,250 trajectories and checks the 12 rebuilt result files against the published copies. Outputs go in `build/june/`. |

The full June command automatically retrieves the 48,238,054-byte October release asset. The standard GitHub source-code ZIP omits materialized records the experiment needs. The complete archive, its SHA-256, tag and commit are identified in [versions.json](../sources/versions.json). The download is cached in `build/cache/`. If the verified asset is already available locally, running the following command uses it offline.

```bash
python reproduce.py june --archive /path/to/strategy-rdm-v2.0.0-complete.zip --work build/june-offline --workers 4
```

The same `--archive` option works for `june-tables` and `python -m scripts.select_inputs`. Use `--cache` to choose a different download location and `--work` to choose a new run directory. A complete run retains a private working copy of the model in the output directory. Allow approximately 1 GB of free disk space for the model copies and records. A failed June run can be inspected in place and repeated with a fresh work directory.

## What each check establishes

- **Journal exhibits.** The quick rebuild checks the 80 values in Table 3 against the October attainment counts. It reconstructs Table 4 from PRIM fit and evaluation records, Table 5 from matched distribution-screen counts, Table 6 from the June primary simulation groups, and Table A2 from the six contractual note records. Definitions, commentary, and compiled inputs in Tables 1, 2, A1, B1 and B2 are archived as edited for the journal. Blank cells in CSV headers and band labels represent merged cells.
- **Artwork.** The [figures directory](../figures/) contains Figures 1–6 in v08 order, including the September-quarter cash flow diagram in Figure 6. The plot code redraws each from its underlying data or diagram definition. The newly rendered files can differ in spacing, fonts or label placement. All policy labels, observation counts, and comparison domains refer to the journal version.
- **Main-model inputs.** Each extracted October input has a source path and checksum in the [source manifest](../sources/october/source-hashes.json). The [extraction script](../scripts/select_inputs.py) records every selection. The original [RDM reproduction guide](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/c1f6438221e216480d1e9639e8efc92cdddd13f6/docs/REPRODUCING.md) covers the original historical checks, main and challenge ensembles, and structural comparisons.
- **June model.** Each matched group shares an external Bitcoin path. The pooled, informed control reproduces 500 archived policy–future–date endpoints across the original fields. In the 320 matched comparisons where actual put exercise is 50%, the fixed forecast and informed forecast have identical outcomes. The records also identify paired gains, paired losses, reserve-floor gaps and the first unmet obligation. [Verification counts](../june/results/verification.json)
- **Observed quarter.** The September comparison uses basic and assumed-diluted shares outstanding in thousands and period-end Bitcoin holdings. Multiplying holdings by 100 million and dividing by the corresponding share count reproduces the filing’s rounded satoshis per share. Figure 6 uses the [reported sources and uses of cash](../sources/quarter-cash-flows.csv). The plot checks that purchases less sales reconcile to the change in holdings and that the uses of sale proceeds balance to the reported precision. Ribbon widths and labels use amounts rounded to the nearest million US dollars. Section 5.2 uses these observations after the October 23 documentary cutoff. The June opening and modeled dividend schedule continue to govern every simulation.

The source release contains the original RDM inputs and outputs. The journal package includes the June protocol, model patch, simulation records, and figure inputs required for the two paths above. No credentials or live market data are needed.

The June supplement was prepared for manuscript v02. The journal packaging adds a portable UTF-8/LF patch installer and the top-level download command. The v08 exhibits use the same model patch and the same primary and timing records.
