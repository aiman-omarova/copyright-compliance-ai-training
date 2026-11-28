NOTE ON THIS VERSION (November 2026). This folder is part of the extended data of the article as
submitted to F1000Research. Section, table and figure numbers cited below are those of the article.
Where files in this folder say "Supplementary Materials", they mean this extended data set; the
scripts and their stored outputs are unchanged, so that the outputs remain reproducible byte for byte.
Paths: the tables are in ../csv/ and ../extended_data/ (see the top-level README.md).

Code S1. Scripts and data for the pilot measurement (Sections 3.6 and 4.4, Table 6, Table S5),
the executable decision table and copy-lifecycle model (Sections 3.7 and 4.5-4.6, Tables 8-10),
the staleness analysis (Section 4.6, Figure 3), the walkthrough of an open corpus (Section 4.6,
Table S9) and the rule-reproducibility check (Section 3.10, Table S6)

Article: Copyright Compliance as a Control Problem in AI Training-Data Pipelines: A
Rights-to-Controls Architecture for Kazakhstan and the European Union. Requirements: Python 3.8
or later (standard library only, plus openpyxl for template_to_json.py and matplotlib with
Pillow for make_fig3.py; tested with Python 3.13, openpyxl 3.1, matplotlib 3.11 and Pillow 12);
a desktop browser for pilot.js. Run every command in the folder that holds
the script.


CSV ownership and reproducibility
--------------------------------
All CSV files in the csv/ folder except TableS6_reproducibility_check.csv
are the authors’ primary work (coding, scenarios, pilot results, analyses).
They are reproducible from the documented rules and public sources.
Only TableS6_reproducibility_check.csv and recoding/coder_A.json,
coder_B.json contain outputs of the two re-coders (Section 3.10 of the article).
See author_verification_log.txt for the independent verification record
(sample re-coding, script re-runs, source spot-checks).



1. pilot/  Archival snapshot of training-related signals at 120 popular websites; the
   executable decision table, the copy-lifecycle model and the staleness analysis

  build_frame.py    Rebuilds frame.json from the files data/country/{kz,de,fr}/202609.csv.gz
                    of the repository zakird/crux-top-lists (commit 35ba243 of
                    13 October 2026): python3 build_frame.py <checkout> frame.json
  frame.json        Sampling frame. For Kazakhstan (kz), Germany (de) and France (fr):
                    "cc", the origins of the September 2026 Chrome UX Report country
                    list (bucket of the 1000 most visited origins) on the national
                    country-code domain, in list order; "by", the same origins grouped
                    by registered domain (kz 262, de 492, fr 317 domains).
  sample.json       The drawn sample: 60 kz, 30 de and 30 fr registered domains,
                    drawn by simple random sampling with a pseudo-random generator,
                    and the origin taken for each domain (the registered domain itself
                    if listed, otherwise its www host, otherwise the alphabetically
                    first origin). The seed of the draw was not kept; the sample is
                    therefore given as data, and every later step can be reproduced
                    from it.
  pilot.js          Collection script, run once on 26-27 October 2026 in a browser tab
                    open at https://web.archive.org/ (same-origin requests to the
                    Wayback Machine). Replace the placeholder __ORIGINS__ with the
                    contents of origins.json, paste the script into the developer
                    console and wait until window.__pilot.done equals
                    window.__pilot.total; then save
                    JSON.stringify(window.__pilot.results) as a JSON file.
                    For every origin it requests the robots.txt capture closest to
                    14 October 2026 and to 14 October 2025, the homepage capture closest
                    to 14 October 2026 (HTML metadata and archived HTTP headers) and,
                    via the CDX API, any 2025-2026 capture of /.well-known/tdmrep.json.
                    Archived content is read with the id_ modifier (original bytes).
                    It checks 32 user-agent tokens; the seven AI-training user agents of
                    signal class 1 are a subset (see analyse.py).
  origins.json      The 120 [country, origin] pairs fed to pilot.js (same as sample.json).
  pilot_raw.json    Output of pilot.js as used in the article, compacted in the browser
                    before it was saved: keys origin and tdmrep renamed o and td, and
                    fields that the analysis does not use dropped (the Memento date and
                    content type of each capture, the HTML link elements and the
                    content of TDMRep files). One record per origin: c, o, t2, t1, home,
                    td. analyse.py reads both this file and the uncompacted output of
                    pilot.js. Captures can be added to the Wayback Machine later, so a
                    re-run may differ slightly; the analysis below is exactly
                    reproducible from this file.
  analyse.py        Analysis. Run "python3 analyse.py" in this folder. Each crawler
                    is matched by its own product token (RFC 9309): the deprecated
                    name anthropic-ai is not counted as ClaudeBot (pilot_stats.py,
                    section 13). It applies the
                    capture windows (2026 snapshot within 1 Jan-14 Dec 2026, which in
                    effect ends at the date of collection, 26-27 Oct 2026; 2025 snapshot
                    within 1 Jun-31 Dec 2025; at least 180 days apart for the change
                    measure), counts a change when the two robots.txt snapshots differ
                    in the AI-training user agents disallowed site-wide, in a blanket
                    disallow or in a Content-Usage or Content-Signal line (homepage
                    signals were captured for 2026 only), assigns signal classes 0-4,
                    derives the decision at the collection gate under EU law and under
                    the functional and literal Kazakh readings (decision rules of
                    Table 8, for a crawler not named in robots.txt and with terms of
                    service not yet reviewed), and computes shares with Wilson 95%
                    confidence intervals. It also records the age of each 2026 snapshot
                    at the cut-off date, the interval between the two snapshots and the
                    signals of the 2025 snapshot, and flags captures that contain the
                    managed robots.txt block of one CDN provider (Cloudflare: its eight
                    disallowed crawlers and its Content-signal rule; columns
                    managed_template_t1 and managed_template_t2). Parsing rules: a group
                    counts as a site-wide disallow if it contains Disallow: / or /*,
                    whatever Allow lines it also contains; partial disallows are
                    recorded but not counted; a capture served as HTML counts as no
                    file; a capture with an error status is excluded.
                    Writes pilot_rows.json and pilot_rows.csv (one row per origin; the
                    basis of Table S5) and pilot_summary.json (the basis of Table 6).
  pilot_rows.json, pilot_rows.csv, pilot_summary.json
                    Outputs of analyse.py as used in the article.
  site_types.json   Type of each of the 81 origins with a 2026 snapshot: news or media
                    publisher, or other site, assigned by the authors from the title and
                    description of the archived homepage (see the note in the file).
  titles.json       The archived homepage titles and descriptions on which
                    site_types.json rests (16 origins had no readable homepage and one
                    more gave neither title nor description; these 17 were typed from
                    the site's name and publisher). For 10 of the 16 the archive
                    answered 500 or 503 at this second read although pilot.js had read
                    a capture of the same homepage with status 200 during collection,
                    so these errors were probably transient (see the note in the
                    file). The types were assigned by one author who was not blind to
                    the signals.
  pilot_stats.py    Further statistics of Sections 3.6 and 4.4 and Table 6: flow of the
                    sample and exclusions, age of the 2026 snapshots and the days on
                    which they were captured (23 of 81 on 1 May 2026), shares recomputed
                    for snapshots within 90 days of the cut-off, Fisher's exact tests
                    between the samples, a frame-weighted EU estimate, stratification
                    by site type, an extended class 1 counting all 32 user-agent
                    tokens, clusters of identical rules captured on the same day,
                    the origins whose 2026 file contains the CDN block, the TDMRep
                    file captures, the origins on service subdomains (kz 13 of 60,
                    12 of them without a snapshot; fr 7 of 30, 4 without; de 1 of 30)
                    with the shares recomputed without them, the deprecated name
                    anthropic-ai (disallowed at 12 EU origins; counting it as
                    ClaudeBot would add www.joueclub.fr, which allows ClaudeBot by
                    name in another group, to class 1), the differences between the EU and Kazakh
                    shares with Newcombe 95% intervals (hybrid score method), and a
                    check of the random draw: every sampled domain is in the frame,
                    every origin follows the stated rule, and the positions of the
                    sampled domains in the frame are compared with a uniform draw
                    (one-sample Kolmogorov-Smirnov test); frame-weighted EU estimates
                    for every share of Table 6 (eu_weighted_table6: none differs from
                    the pooled share by as much as one percentage point); and the
                    shares and decisions without the four snapshots captured after
                    the cut-off date (without_snapshots_after_cutoff: class 1 at 17
                    of 48 EU and 1 of 29 Kazakh origins). The fifth argument may be
                    omitted when pilot_raw.json is in the folder. Run:
                      python3 pilot_stats.py pilot_rows.json frame.json site_types.json pilot_stats.json pilot_raw.json
  pilot_stats.json  Output of the command above, as reported in the article.
  decision_model.py Executable version of the decision table (Table 8): condition rows
                    1-14, override rows 15-17 (licence, a rights record showing that no
                    right subsists (key no_right), research status under EU law),
                    default row 18 and re-check trigger 19, with
                    the conflicting reading CR4 split into its sub-questions CR4a-CR4d
                    and the premise on who set a signal (CR12) behind rows 6-11.
                    Every row carries the legal premise of Table 8 and every cell the
                    decision, the class of the premise on which it rests and the
                    conflicting readings of Table S4 on which it depends.
                    Law and policy are kept apart. A cell that rests on a contested
                    premise holds the decision under each reading of it (PREMISES:
                    'base' and 'alt' for each register key, e.g. CR12 or CR4d/blanket).
                    A policy register assigns a reading to each key; WORKING_REGISTER
                    is the authors' illustrative policy (Table 12 of the article),
                    which settles eight keys and leaves two open (CR4a for natural-
                    language reservations; CR4d/other for rules naming other
                    crawlers). REGISTER_KIND states whether each entry adopts a
                    reading or accepts a risk (CR4a/terms: the collection copy is
                    made before the terms are reviewed), and each entry names the
                    event that should prompt its review. For Kazakhstan, row 12
                    (a reservation printed on a work available only offline) does not
                    apply to works whose country of origin is Kazakhstan; for works of
                    other Berne countries it rests on CR8. Where the register leaves a key open, the gate returns
                    the common decision of all readings, ALLOW CONDITIONALLY where all
                    allow use, and HOLD otherwise; register={} gives the coded law
                    alone, under which every pilot decision is HOLD. Because each key
                    moves every cell in one direction, two assignments (all lower,
                    all upper) decide this; decide_reference() checks it by brute
                    force. Every decision is returned with its decision record:
                    binding rows, rows set aside, basis for use (for a HOLD, the basis
                    on which the source would be used once released), readings on
                    which it rests, register entries on which it relies (those whose
                    reversal would change it), premises left open and the evidence
                    recorded for the source.
                    Evidence (EVIDENCE) settles the factual part of a premise for one
                    source and takes precedence over the register, which applies only
                    where no evidence is recorded. So far it covers CR12: 'yes' (the
                    rightholders set the signal, or it was set for them: the premise
                    does not arise, and the cell takes its stated decision); 'no' (an
                    operator without rights set it: under the competing reading of
                    CR12 the row then does not restrict the source, instead of holding
                    it until the facts are shown). Call decide(..., evidence={'CR12':
                    'yes'}). That each register key moves every cell in one direction
                    is an assumption of the coding; verify() re-checks it on every run.
                    Run:
                      python3 decision_model.py pilot_rows.json decision_model_results.json
                    (about one minute). The script
                    (1) checks the table (missing evidence, an open premise or a
                        column reading behind every HOLD under the working register,
                        CR4c behind every cell that differs between the two Kazakh
                        readings, every register key used and moving cells in one
                        direction) and, for all 2^14 combinations of condition rows and
                        2^3 combinations of overrides under each of the three regimes
                        (393,216 evaluations), that the gate returns one decision equal
                        to the brute-force reference, under the working register and,
                        on the 13,376 combinations that the domain constraints admit,
                        under the coded law alone and, under both registers, with
                        evidence 'yes' and 'no' on CR12 (160,512 evaluations).
                        Monotonicity in conditions and
                        overrides and the reachability of every row follow from the max
                        rule with one condition per row; they are checked only as tests
                        of the implementation, and the ordering of the regimes is
                        reported cell by cell. None of this validates the legal
                        premises;
                    (2) runs 16 regression tests derived from 17 scenario components of
                        Table S3b, with expected decisions derived by the authors from
                        the coded outcomes, under the working register and under the
                        coded law alone; S7-c1 is tested under EU law only. S3-c1,
                        S7-c1 and S8-c3 record as evidence that the rightholders set
                        the signal, as their facts state, so the coded law alone
                        excludes these sources under EU law, as the coded outcomes
                        require;
                    (3) compares its decisions for the 81 origins with a 2026 snapshot
                        with those of analyse.py (243 decisions). The two scripts were
                        written by the same authors, so this is a back-to-back test of
                        two implementations, not an independent check;
                    (4) mutation analysis: replaces each cell of rows 1-14, one at a
                        time and under each regime, by each other decision (126
                        mutants) and reports which the regression tests (83) and the
                        back-to-back test (99 together) detect; no mutant of rows 2 and
                        14 or of the Kazakh cells of row 6 is detected. The same for the
                        basis cells of rows 15-18 (basis_rows: 30 mutants, 8 detected,
                        all in row 18): under the working register row 18 supplies a
                        basis anyway, so the basis of an override decides only where
                        the statutory basis fails, which no test exercises;
                    (5) re-runs the pilot decisions under the settings of Table 10
                        (SETTINGS: no register; open premises settled against or in
                        favour of use; single register entries reversed; French law for
                        the French origins under EU law, FRENCH_LAW: a reservation in
                        the terms binds, so their terms are reviewed before collection;
                        personal data at every origin under either reading of CR11; all
                        32 user-agent tokens), measures change impact by reversing each register
                        entry and by querying the records for the entries and open
                        premises they name, for all six combinations of sample (EU,
                        Kazakh) and regime (e.g. reversing CR3 changes 47 EU-sample
                        and 27 Kazakh-sample decisions under EU law); the two measures
                        agree (query_matches_reversal;
                        this holds by construction, since a record lists exactly the
                        entries whose single reversal changes the decision), counts
                        the decisions that the rule "the most restrictive decision of
                        both markets" gives up against each market alone
                        (two_market_rule), and writes the decision record of every
                        origin (Table S5), the decisions at the 2025 and 2026
                        snapshots (input of staleness.py) and the worked example of
                        Section 4.6;
                    (6) joint changes (joint_changes): a decision can change when two
                        register entries are reversed together although neither
                        reversal alone changes it, and such a decision names neither
                        entry in its record. The script counts these decisions for the
                        pilot (none of 243), for the scenario tests (none) and for
                        every combination of conditions and overrides that the domain
                        constraints admit under the three regimes (1,936 of 40,128
                        decisions, about 5%; mostly CR9 with CR12), and checks that a
                        query on the readings that the records name finds all of
                        them.
  decision_model_results.json
                    Output of the command above, as reported in the article. It
                    includes the decision records of the pilot in text form (records;
                    Table S5) and as structured records (records_structured: source,
                    snapshot, regime, register, evidence, decision, binding rows,
                    rows set aside, basis, readings, register entries relied on,
                    open premises), which the script checks against
                    decision_record.schema.json (records_schema_check: 243 records,
                    no error).
  decision_record.schema.json
                    JSON Schema (draft 2020-12) of the decision record, for reuse in
                    a pipeline; decision_model.py validates the records with a
                    minimal validator for the keywords the schema uses.
  export_dmn.py     Exports the decision table in the XML format of the Decision Model
                    and Notation standard (DMN 1.3, OMG) and checks the export (Section
                    3.7). One decision table: inputs regime ("EU", "KZF", "KZL"), c01-c14
                    (condition rows), o15-o17 (override rows) and e_cr12 (evidence on
                    CR12: "yes", "no" or "unknown"), boolean except the regime and the
                    evidence; output the gate decision; hit policy PRIORITY with the output
                    values ordered EXCLUDE, HOLD, ALLOW CONDITIONALLY, ALLOW WITH BASIS, so
                    that the most restrictive output of the matching rules is returned.
                    Each condition row gives one rule per regime (the row applies and no
                    override that sets it aside applies); the basis gives one rule per
                    regime and combination of the overrides that supply a basis; a
                    condition rule is split by the value of e_cr12 where its output
                    depends on it (under the coded law alone). The
                    register is fixed when the file is written: cells resting on premises
                    it leaves open take the common decision of their readings. The check
                    reads only the exported XML and evaluates it, with the PRIORITY hit
                    policy and with a FIRST variant whose rules are ordered from the most to
                    the least restrictive output, for all 1,179,648 combinations of
                    conditions, overrides, regimes and evidence against decide() of
                    decision_model.py (no mismatch). The evaluator was written by the
                    authors; the files have not been run in a third-party DMN engine.
                    Row 19 (re-check) is a trigger and is not exported. Run (about 90
                    seconds): python3 export_dmn.py .
  gate_working_register.dmn, gate_coded_law_alone.dmn
                    The exported decision table under the working register and under the
                    coded law alone (no register).
  decision_table_draft.csv
                    The earlier, hand-written version of the decision table in which
                    the consistency review described in Section 4.6, carried out by the authors, found five defects: no default row; no row for a robots.txt rule
                    that names the organisation's own crawler; a paywall row that let
                    collection proceed under Kazakh law; two decisions in the cell of
                    the printed-reservation row; and the premises of the class 1 and
                    research rows not traced to the log (CR4d, CR5).
  copy_lifecycle.py Copy-lifecycle model (Table 9): the requirement of each transition of
                    a copy (collect, derive, train, retain, reuse, memorise, output,
                    share, delete) under EU law (Arts. 3 and 4 of the DSM Directive) and
                    under Readings A-C of Art. 23(4) of the Kazakh AI Law. It derives the
                    transitions of an EU-calibrated set-up that need a licence in
                    Kazakhstan under each reading (proposition P1, Section 4.3) and tests
                    the model against the three retention components of the scenarios.
                    Deletion is not an act of exploitation (requirement '-'); its field
                    'duty' states when deletion is required (Table 9).
                    Run: python3 copy_lifecycle.py copy_lifecycle_results.json
  copy_lifecycle_results.json
                    Output of the command above, as reported in the article.
  staleness.py      Staleness analysis (Section 4.6, Figure 3): rate of change of the
                    robots.txt rules on AI training and of the gate decisions per
                    site-year, as the maximum-likelihood estimate for interval-censored
                    observations under a constant rate per site (only whether a site
                    changed at least once between its two snapshots is observed:
                    P = 1 - exp(-rate x interval)), with 95% profile-likelihood
                    intervals; the crude rate (sites changed / exposure) with Garwood
                    limits is kept for comparison. Also the share of decisions out of
                    date after a given snapshot age, per named AI user agent and for a
                    crawler named in no file; a sensitivity series that counts the two
                    sites of one publisher (identical rules captured on the same day)
                    once; the changes by length of the interval between the snapshots
                    (181-405 days, so shares for younger snapshots are extrapolated);
                    rates by stratum (news and media publishers against other sites,
                    from site_types.json in the folder of the script; sites that did
                    or did not disallow an AI-training crawler in 2025), with a
                    likelihood-ratio test of a common rate; shares at snapshot ages
                    of 30, 90, 180, 214 (the median interval between the snapshots)
                    and 365 days; read the other way, the maximum age of a stored
                    snapshot for a tolerated share (5% or 10%) of out-of-date
                    decisions, at the estimated rate and at the upper limit of its
                    interval (max_snapshot_age_days; an extrapolation outside the
                    observed intervals, not reported in the article and not a
                    recommended value); and the list of changes. The model assumes
                    independent sites and a constant rate within a stratum. Run:
                      python3 staleness.py decision_model_results.json staleness_results.json
  staleness_results.json
                    Output of the command above, as reported in the article.
  make_fig3.py      Draws Figure 3 from staleness_results.json: the share of EU origins
                    changed since the stored snapshot, (a) any change of the rules on
                    AI training, by site type; (b) change of the gate decision, by
                    crawler; points with 95% intervals at 214 and 365 days. Requires matplotlib and Pillow. Run:
                      python3 make_fig3.py staleness_results.json Figure3_staleness.png
                    (writes the PNG at 600 dpi and a PDF and an SVG next to it).


2. recoding/  Re-coding of statement classes and component outcomes

  codebook.md               Decision rules given to the re-coders (Table S2a as of
                            the re-coding).
  statements.json           The 127 coded statements without their classes.
  components.json           The 60 component outcomes to be coded (30 components x
                            2 legal orders), with the scenario facts, the component
                            question and the relevant statements with their original
                            classes.
  contested_readings.json   The log of conflicting readings given to the re-coders
                            (CR1-CR10; CR11 was added at adjudication, CR4 was later
                            split into CR4a-CR4d, and CR12 was logged later).
  prompts.md                The instructions given to the two re-coders, the conditions
                            of the runs and which run produced which codes.
  key_classes.json,         The original codes before adjudication (the reference for
  key_components.json       the agreement statistics reported in Section 3.10).
  coder_A.json, coder_B.json
                            The codes of re-coder A and re-coder B (Section 3.10 of the
                            article), with their comments on ambiguous rules.
  agreement.py              Percent agreement, Cohen's kappa and Gwet's AC1 with
                            bootstrap 95% confidence intervals (2000 resamples of
                            items, seed 20261027), for each re-coder against the
                            reference and between the re-coders; agreement on the
                            source of conditionality and on a five-category outcome
                            scale (D, C(f), C(i), C(f,i), U); lists every
                            disagreement. Run:
                              python3 agreement.py key_classes.json key_components.json coder_A.json coder_B.json stats.json
  stats.json                Output of the command above, as reported in the article.
  keyword_baseline.py       Keyword baseline for the classes (Section 3.10), written
                            after the re-codings: a simple rule
                            (V if a voluntary instrument or protocol is named, G if
                            the corpus boundary is mentioned, I if an interpretive or
                            hedging cue occurs, N otherwise) reproduces 78% of the
                            original classes, against 67% for coding every statement
                            N. Run:
                              python3 keyword_baseline.py statements.json key_classes.json coder_A.json coder_B.json
  template_to_json.py       Converts a filled expert re-coding template (Excel) into
                            the input format of agreement.py, for an independent
                            coding by a legal expert.
  coding_changes.txt        Change log of the coding after the re-coding, generated
                            by comparing the files given to the re-coders with the
                            extended data (Tables S2a and S2b) as published: one rule extended
                            (Rule A), two added (Rule S and the flags column of Table
                            S2b), six statements reworded without a change of class,
                            and the two classes changed at adjudication.
  codebook_diff.py          Generates coding_changes.txt. Run in this folder:
                              python3 codebook_diff.py codebook.md ../../csv/TableS2a_codebook.csv statements.json key_classes.json ../../csv/TableS2b_coded_answers.csv coding_changes.txt

Final codes after adjudication, with the adjudication note for every item on which a
re-coder differed, are in Table S6 of the extended data. The hazard analysis
(Table S7), the traceability matrix (Table S8) and the corpus walkthrough (Table S9) are in
the same workbook.


3. corpus/  Walkthrough of the documented sources of an open corpus (Section 4.6, Table S9)

  common_pile_gates.py      Applies the collection gate of Table 8 (decision_model.py)
                            to the 30 sources of the Common Pile v0.1 as documented by
                            its authors (Kandpal et al. 2025: Appendix B, Tables 5 and
                            7; sizes of the filtered Comma v0.1 dataset). A licence or
                            dedication by the rightholders applies override row 15;
                            public-domain status under US law is not a rights record
                            under EU or Kazakh law, so those sources are decided on the
                            statutory permission (row 18) after a review of the host's
                            terms (row 3); every source is taken to contain personal
                            data (row 13). Conditions that the documentation does not
                            record are treated as absent. The licence override does
                            not set aside the terms of the host (row 3). Decisions are
                            given under the working register and counted under the
                            coded law alone. For each source the script
                            also lists the condition rows still in force after the
                            override and those whose variables the documentation
                            records (record coverage, Section 2.7), and divides the
                            sources that rest on public-domain status under US law
                            by kind of content (PD_KIND: patent documents, court
                            decisions, documents of US federal bodies, books and
                            heritage collections), whose status under EU and Kazakh
                            law turns on different provisions that were not coded.
                            Standard library
                            only. Run in this folder:
                              python3 common_pile_gates.py ../pilot/decision_model.py common_pile_gates_results.json
  common_pile_gates_results.json
                            Output of the command above, as reported in the article.
                            The sizes listed per source sum to 1,841.6 GB (the paper's
                            table states a total of 1,838.3 GB).
