# Copyright compliance as a control problem in AI training-data pipelines — underlying data, extended data and analysis code

This repository accompanies the article

> Omarova AB, Malikova ShB, Nurahmetova GG, Tursynkulova D, Abdirazak BY. **Copyright compliance as a control problem in AI training-data pipelines: a rights-to-controls architecture for Kazakhstan and the European Union.** F1000Research (submitted, 2026).

It contains the underlying data, the extended data and the analysis code of the study.
Legal cut-off date of the analysis: **14 October 2026**; web-archive captures and source checks: 26–27 October 2026.

## Contents

| Path | Content | Role |
|---|---|---|
| `extended_data/Document_S1_Doctrinal_analysis.pdf` (`.docx`) | Doctrinal analysis of the legal conditions (Sections A.1–A.7), reasoning behind the scenario outcomes (A.8, Table S11) and what holds under each reading of Art. 23(4) of the Kazakh AI Law (Table S10) | Extended data |
| `extended_data/Document_S2_Procedures_and_analyses.pdf` (`.docx`) | Full account of the procedures and analyses that Sections 3–5 of the article summarise (Sections B.1–B.11), and further paragraphs of the full text that the article keeps in a shorter form (Section B.12) | Extended data |
| `extended_data/Tables_S1-S9.xlsx` | Workbook with a README sheet, Tables S1–S9 and a Summary sheet (tallies, sensitivity analyses, agreement statistics; formulas over the tables) | Underlying data |
| `csv/` | The same tables as CSV files (UTF-8), one file per table | Underlying data (open format) |
| `Code_S1/` | Analysis code and its inputs and outputs ("Code S1" in the article); see `Code_S1/README.txt` for every file | Analysis code and underlying data |

### Tables (CSV and workbook)

| Table | File in `csv/` | Content |
|---|---|---|
| S1 | `TableS1_legal_source_register.csv` | Register of legislation, guidance, voluntary and technical instruments, case law and data sources, with identifiers, dates, status at the cut-off date and source |
| S2a | `TableS2a_codebook.csv` | Codebook and decision rules |
| S2b | `TableS2b_coded_answers.csv` | The 127 coded statements, with class, absence flag and seven cross-cutting variables |
| S3 | `TableS3_scenario_sheets.csv` | The twelve scenarios (S1–S12) |
| S3b | `TableS3b_scenario_components.csv` | The 30 scenario components with outcomes and bases |
| S4 | `TableS4_conflicting_readings_log.csv` | Log of conflicting readings (CR1–CR12) and entries of the working policy register |
| S5 | `TableS5_pilot_signal_snapshot.csv` | Pilot: capture identifiers, signals, site type, snapshot age and decision records for 120 sampled origins |
| S6 | `TableS6_reproducibility_check.csv` | Rule-reproducibility check: original codes, two re-codings, final codes after adjudication |
| S7 | `TableS7_hazard_analysis.csv` | Hazard analysis (STPA): unsafe control actions |
| S8 | `TableS8_traceability.csv` | Traceability matrix |
| S9 | `TableS9_common_pile_gates.csv` | Walkthrough of the documented sources of the Common Pile v0.1 |

Tables S10 and S11 are in Document S1.

### Code S1

| Folder | Supports (article) | Main files |
|---|---|---|
| `Code_S1/pilot/` | Sections 3.6, 3.7, 4.4 and 4.6; Tables 6 and 8–10; Figure 3 | `build_frame.py`, `pilot.js`, `analyse.py`, `pilot_stats.py`, `decision_model.py`, `export_dmn.py`, `copy_lifecycle.py`, `staleness.py`, `make_fig3.py`, with their input and output files (`frame.json`, `sample.json`, `pilot_raw.json`, `pilot_rows.csv`, `*_results.json`, `*.dmn`, `decision_record.schema.json`) |
| `Code_S1/recoding/` | Sections 3.4 and 3.10; Table S6 | `agreement.py`, `keyword_baseline.py`, `codebook_diff.py`, `template_to_json.py`; materials given to the re-coders; `coder_A.json`, `coder_B.json` |
| `Code_S1/corpus/` | Section 4.6; Table S9 | `common_pile_gates.py`, `common_pile_gates_results.json` |
| `Code_S1/verification_protocols/`, `Code_S1/author_verification_log.txt` | Section 3.10 | Record of the authors' verification steps and re-runs |

## Reproducing the analyses

Requirements: Python 3.8 or later with the standard library only; `openpyxl` for `recoding/template_to_json.py`; `matplotlib` and `Pillow` for `pilot/make_fig3.py` (run with Python 3.13, openpyxl 3.1, matplotlib 3.11, Pillow 12). `pilot/pilot.js` runs in a desktop browser. No proprietary software is needed.

Run each script in the folder that holds it; `Code_S1/README.txt` gives the command for every script and names the output file that it reproduces. The sample of the pilot was drawn without recording the seed of the generator, so the draw itself cannot be repeated; the frame and the sample are provided as data, and every later step is reproducible from them. Captures can be added to the Wayback Machine later, so a new run of `pilot.js` may differ slightly; the analysis is exactly reproducible from `pilot_raw.json`.

## Sources of third-party data

- **Legal texts**: official portals (Әділет, EUR-Lex, Gesetze im Internet, Légifrance); see Table S1 for identifiers, versions and addresses.
- **Sampling frame**: Chrome UX Report (CrUX) country lists, release of September 2026, as cached in the repository `zakird/crux-top-lists` (commit 35ba243 of 13 October 2026). CrUX datasets by Google are licensed under the Creative Commons Attribution 4.0 International License.
- **Website signals**: publicly archived captures in the Internet Archive's Wayback Machine; the capture timestamp of every observation is in Table S5. The files contain only short factual extracts (robots.txt lines, meta tags, homepage titles and descriptions).
- **Open corpus**: the published documentation of the Common Pile v0.1 (Kandpal et al., 2025).

## Rule-reproducibility check

`Code_S1/recoding/coder_A.json`, `Code_S1/recoding/coder_B.json` and `csv/TableS6_reproducibility_check.csv` (Table S6 of the workbook) contain the outputs of the two re-coders of the rule-reproducibility check. All other data files are the authors' work. The re-coders and the check are described in Section 3.10 of the article.

## Terminology

Some file headers written before the article was prepared for F1000Research say "Supplementary Materials"; they refer to this extended data set. Section, table and figure numbers are those of the article.

## Licences

- Data, tables and documents (`extended_data/`, `csv/`, and the data files in `Code_S1/`): Creative Commons Attribution 4.0 International (CC BY 4.0), see `LICENSE-DATA.md`.
- Source code (`*.py`, `*.js` in `Code_S1/`): MIT License, see `LICENSE`.

## How to cite

Omarova AB, Malikova ShB, Nurahmetova GG, Tursynkulova D, Abdirazak BY. Copyright compliance as a control problem in AI training-data pipelines: coding data, pilot data, extended data and analysis code [Dataset]. Zenodo; 2026. The DOI is shown on the repository record of this dataset.

## Funding

Science Committee of the Ministry of Science and Higher Education of the Republic of Kazakhstan, grant AP23489796, "Problems of regulating the legal regime of big data: domestic and international experience".

## Contact

Aiman B. Omarova — aiman.omarova@narxoz.kz

Sholpan B. Malikova — sholpan.malikova@narxoz.kz

Both corresponding authors: School of Law and Public Administration, Narxoz University, Almaty, 050035, Kazakhstan.


### Revision of the submission package (26 November 2026)

The manuscript author list, dataset citation metadata, corresponding-author contacts and supplementary-document author bylines have been updated. Original copyright notices and historical author attributions in execution records are retained pending confirmation of rights and contributions. The figure-generation script for Figure 3 was adjusted only for layout, font size and export formats; source data and numerical results are unchanged.
