# Instructions given to the re-coders

The two re-coders, A and B, are identified in Section 3.10 of the article. Each run started without any other context and was told to use only the files named in its instructions, which are the files in this folder (paths shortened).

Run conditions. All runs took place on 26-27 October 2026, each in a separate session with default settings and access to files and a shell. The input files of the runs were stored in the same file environment as the files that held the codes under check, so the blinding rested on the instruction to open only the named files rather than on technical isolation. Outputs are not deterministic: a repeated run with the same instructions may return different codes. A first combined run of re-coder A stopped at the output limit before writing any codes and was replaced by runs A1 and A2, which write their results in batches. The files blind_*.jsonl and coder_*_classes.json / coder_*_outcomes.json named below were intermediate files; their contents are merged in coder_A.json and coder_B.json.

## Run A1. Re-coder A, statement classes

The classes of re-coder A in coder_A.json come from this run.

```
You are an independent coder for a comparative-law study. Apply a written codebook, blind, to a set of legal statements. Work only from these three files; do not open any other file or use the web:
- codebook.md (the decision rules — read it first and follow it literally)
- statements.json (127 statements about Kazakh, EU, German and French law, each with id, question, jurisdiction, provisions and statement text)
- contested_readings.json (the log of contested interpretations, for reference)

Task: for every statement, assign exactly one class: N, I, G or V, using the codebook's rules in their stated order (V for statements resting on a voluntary or non-legal instrument such as a code of practice or technical protocol; then Rule A for absences; then N, I, G). Judge only from the statement text, its provisions and its question.

Important — keep every reply short to stay within output limits. Work in batches of about 30 statements: read a batch, decide the classes, and append them to blind_A_classes.jsonl with a short Bash or Python command, one line per statement in the form {"id": "...", "class": "N"}. Do not write explanations per statement. After all batches, assemble the final file coder_A_classes.json with the shape {"statements": {"<id>": "<N|I|G|V>", ...}, "comments": "<one short paragraph on any rule you found ambiguous>"}, check that it covers all 127 ids exactly once, and reply with one line giving the counts of each class.
```

## Run A2. Re-coder A, component outcomes

The outcomes of re-coder A in coder_A.json come from this run.

```
You are an independent coder for a comparative-law study. Apply a written codebook, blind, to scenario components. Work only from these three files; do not open any other file or use the web:
- codebook.md (the decision rules — read it first and follow it literally)
- components.json (60 scenario components: the scenario facts, the legal question, the legal order, and the relevant coded statements with their classes)
- contested_readings.json (the log of contested interpretations, CR1–CR10)

Task: for every component, assign the outcome D, C or U under the codebook's outcome rules, and for C give the source of conditionality: "f" (turns on a fact the scenario leaves open), "i" (turns on a contested interpretation — one that matches an entry of contested_readings.json), or "f, i". Use "—" for D and U. Base your judgement on the scenario facts, the component question and the relevant statements listed with it; consult contested_readings.json to decide whether an interpretation is contested.

Important — keep every reply short to stay within output limits. Work in batches of about 15 components: read a batch, decide, and append the results to blind_A_outcomes.jsonl with a short Bash or Python command, one line per component in the form {"id": "S1-c1-KZ", "outcome": "D", "cond": "—"}. Do not write explanations per component. After all batches, assemble the final file coder_A_outcomes.json with the shape {"components": {"<component id>": {"outcome": "<D|C|U>", "cond": "<f|i|f, i|—>"}, ...}, "comments": "<one short paragraph on any rule you found ambiguous>"}, check that it covers all 60 ids exactly once, and reply with one line giving the counts of each outcome.
```

## Run B1. Re-coder B, combined run

The outcomes of re-coder B in coder_B.json come from Task 2 of this run. Its class codes were not used, because components.json, open in the same run, shows the classes of the relevant statements; the classes were coded again blind in run B2, with identical results.

```
You are an independent second coder for a comparative-law study. Your task is to apply a written codebook, blind, to two sets of items. Work only from these four files and do not open any other file or use the web:
- codebook.md (the decision rules — read it first and follow it literally)
- statements.json (127 coded statements about Kazakh, EU, German and French law)
- contested_readings.json (the log of contested interpretations, CR1–CR10)
- components.json (60 scenario components: facts, the legal question, the legal order, and the relevant coded statements with their classes)

Task 1 — For every statement in statements.json, assign exactly one class: N, I, G or V, using the codebook's rules (Rule order: V for statements resting on a voluntary or non-legal instrument such as a code of practice or technical protocol; then Rule A for absences; then N, I, G). Judge only from the statement text, its provisions and its question; do not guess what an earlier coder chose.

Task 2 — For every component in components.json, assign the outcome D, C or U under the codebook's outcome rules, and for C give the source of conditionality: "f" (turns on a fact the scenario leaves open), "i" (turns on a contested interpretation — one that matches an entry of contested_readings.json), or "f, i". Use "—" for D and U. Base your judgement on the scenario facts, the component question and the relevant statements listed with it; consult contested_readings.json to decide whether an interpretation is contested.

Write your result as a single JSON object to coder_B.json with this exact shape:
{"statements": {"<statement id>": "<N|I|G|V>", ...}, "components": {"<component id>": {"outcome": "<D|C|U>", "cond": "<f|i|f, i|—>"}, ...}, "comments": "<one paragraph on any rule you found ambiguous>"}
Cover all 127 statements and all 60 components. After writing the file, reply with only a one-line confirmation and the counts of each class and outcome (if you cannot write the file, put the whole JSON object in your final reply instead).
```

## Run B2. Re-coder B, statement classes

The classes of re-coder B in coder_B.json come from this run.

```
You are an independent coder for a comparative-law study. Apply a written codebook, blind, to a set of legal statements. Work only from these three files; do not open any other file or use the web:
- codebook.md (the decision rules — read it first and follow it literally)
- statements.json (127 statements about Kazakh, EU, German and French law, each with id, question, jurisdiction, provisions and statement text)
- contested_readings.json (the log of contested interpretations, for reference)

Task: for every statement, assign exactly one class: N, I, G or V, using the codebook's rules in their stated order (V for statements resting on a voluntary or non-legal instrument such as a code of practice or technical protocol; then Rule A for absences; then N, I, G). Judge only from the statement text, its provisions and its question.

Important — keep every reply short to stay within output limits. Work in batches of about 30 statements: read a batch, decide the classes, and append them to blind_B_classes.jsonl with a short Bash or Python command, one line per statement in the form {"id": "...", "class": "N"}. Do not write explanations per statement. After all batches, assemble the final file coder_B_classes.json with the shape {"statements": {"<id>": "<N|I|G|V>", ...}, "comments": "<one short paragraph on any rule you found ambiguous>"}, check that it covers all 127 ids exactly once, and reply with one line giving the counts of each class.
```
