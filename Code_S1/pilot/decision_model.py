# -*- coding: utf-8 -*-
"""Executable version of the decision table for the collection and training gates (Table 8 of the article), with the
policy register kept apart from the law.

Usage: python3 decision_model.py [pilot_rows.json] [out.json]

Table 8 has condition rows (1-14), override rows (15-17), a default row (18) that supplies the statutory basis, and a
re-check trigger (19). Every row carries its legal premise (the text of the last column of Table 8), and every cell the
decision, the class of the premise on which it rests (N, I, G or P) and the conflicting readings of Table S4 (CR) that it
names; CR4 is split into its four sub-questions CR4a-CR4d. The two Kazakh columns carry the two readings of CR4c (KZF,
functional reading of AI Law Art. 1(14); KZL, literal reading of the format requirement of the Kazakh Rules).

Law and policy. A cell states its decision under one reading of each open premise on which it rests ('base') and, in
'alt', the decision under the competing reading of Table S4. The register keys (PREMISES) are these open premises, each
belonging to a conflicting reading. A policy register maps keys to the reading the organisation adopts ('base' or 'alt');
keys it leaves out are unsettled. For a source with conditions C, overrides O and regime r, the gate decision under one
assignment of readings is the most restrictive of (a) the cells of the condition rows in C not set aside by an override in
O and (b) the basis, the least restrictive of the bases that the overrides in O and the default row supply (a basis that
fails under the assignment, such as Art. 4 if generative training is not TDM, gives EXCLUDE: a licence is needed).
Over the assignments of the unsettled keys the gate returns the decision if all assignments agree; ALLOW CONDITIONALLY
if every assignment allows use, with or without conditions; and HOLD otherwise. With an empty register the function
states what the coded law alone decides; with the working register (WORKING_REGISTER, the authors' policy, P) it gives
the decisions used in the article. Every key moves every cell in one direction, so the set of decisions over the
assignments is bounded by the assignments with all keys at their lower and at their upper readings (checked in verify;
a brute-force enumeration is kept as the reference implementation). The one-direction property is an assumption of the
coding, not a property of the law: verify() re-checks it whenever cells change.

Evidence about a source (EVIDENCE) settles the factual part of a premise for that source and takes precedence over the
register, which applies only where no evidence is recorded: for CR12, evidence that the rightholders set a signal, or
that it was set for them, means that the premise does not arise; evidence that it was set by an operator who holds no
rights and does not act for them means that, under the competing reading of CR12, the row does not restrict the source.

trace() returns the decision record: the binding rows, the rows set aside and by which override, the basis on which an
allowed or held source would be used, the readings that the binding rows and the basis name, the register entries on
which the decision relies (reversing one changes the decision) and the open premises on which a HOLD rests.

The script
1. checks the table: well-formed cells; one direction per register key; a logged reading or missing evidence behind
   every HOLD under the working register; CR4c behind every cell that differs between the two Kazakh readings; every
   register entry used; and, exhaustively for all 2^14 combinations of condition rows and 2^3 combinations of overrides
   under each regime, that the gate under the working register equals the brute-force reference (and, for the feasible
   combinations, also under an empty register). Monotonicity in conditions and overrides and the reachability of every
   row follow from the construction; they are checked as tests of the implementation, not of the legal premises;
2. runs regression tests derived from the scenario components of Table S3b (16 tests, 17 components), with expected
   decisions under the working register and, where the coded outcome is conditional on a reading, under the law alone;
3. tests the table on the 81 pilot origins with a 2026 snapshot against the separate classification in analyse.py
   (back-to-back test of two implementations by the same authors), and reports which rows the pilot exercises;
4. runs a mutation analysis: every cell of rows 1-14, and every basis cell of rows 15-18, under each regime is replaced, one
   at a time, by each other decision, and the tests of steps 2 and 3 are re-run (mutation score, and the cells whose
   mutants no test detects);
5. re-runs the pilot decisions under alternative registers and settings (Table 10 of the article), measures change
   impact by reversing one register entry at a time and by querying the decision records for each reading, for every
   combination of sample (EU, Kazakh) and regime, and writes
   the decision record of every pilot origin under each regime (Table S5), the decisions at the 2025 and 2026 snapshots
   (staleness analysis) and the worked example of Section 4.6.
"""
import collections, itertools, json, sys

EX, HOLD, AC, AB, RE = 'EXCLUDE', 'HOLD', 'ALLOW CONDITIONALLY', 'ALLOW WITH BASIS', 'RECHECK'
RANK = {AB: 0, AC: 1, HOLD: 2, EX: 3}          # the most restrictive applicable decision prevails
REGIMES = ('EU', 'KZF', 'KZL')                 # EU law; Kazakh law, functional reading of AIL Art. 1(14) and literal reading of the Rules
CLASSES = {'N', 'I', 'G', 'P', 'V'}

# Conflicting readings (Table S4) named by the cells of the gate rows, and those that shape other controls
READINGS = collections.OrderedDict([
    ('CR1', 'Reach of AI Law Art. 23(4): every training-related copy (Reading A), none (B) or only the copies a run requires (C)'),
    ('CR3', 'Whether generative training is TDM within DSM Arts. 3-4'),
    ('CR4a', 'Natural-language reservations and prohibitions'),
    ('CR4c', 'Whether the format requirements of the Kazakh Rules condition the validity of a prohibition (the two Kazakh columns)'),
    ('CR4d', 'Reach of robots.txt rules: rules naming other crawlers and blanket disallows'),
    ('CR5', 'Research status of organisations in commercial partnerships'),
    ('CR8', 'Kazakh opt-out and the Berne prohibition of formalities'),
    ('CR9', 'Kazakh permission and copies from unauthorised sources'),
    ('CR10', 'Moment at which a prohibition or reservation is assessed for content already collected'),
    ('CR11', 'Kazakh personal-data prohibition and corpora collected for their works'),
    ('CR12', 'Whether a signal set by a website operator that holds no rights in the content, or added by default through an infrastructure service, is a reservation or prohibition of the rightholders'),
])
OTHER_GATES = collections.OrderedDict([
    ('CR2', 'scope of data libraries: manufacturer attribution at creation and transfer (provision gate)'),
    ('CR4b', 'licence restriction as a reservation for online content: infringement or contractual breach (remedies)'),
    ('CR6', 'location of training acts (training manifest)'),
    ('CR7', 'remedy for training in breach of a Kazakh prohibition (accountability)'),
])

# Register keys: the open premises of the gate rows. 'base' is the reading under which a cell takes the decision stated in
# it, 'alt' the competing reading of Table S4. CR4c is carried by the two Kazakh columns, CR5 by the documentation behind
# the research override and CR10 by the re-check trigger, so they are not register keys.
PREMISES = collections.OrderedDict([
    ('CR1', dict(cr='CR1', base='Reading A or C: the copies that a training run requires are covered by the permission',
                 alt='Reading B: every copy needs authorisation')),
    ('CR3', dict(cr='CR3', base='generative training is TDM within DSM Arts. 3-4', alt='it is not covered by Arts. 3-4')),
    ('CR4a', dict(cr='CR4a', base='a natural-language reservation or prohibition qualifies', alt='it does not qualify')),
    ('CR4a/terms', dict(cr='CR4a', base='terms of service are reviewed before collection, because a reservation in them would already cover the collection copy',
                        alt='terms are reviewed before training and the copies deleted if the terms reserve or restrict the use (risk accepted for the collection copy)')),
    ('CR4d/blanket', dict(cr='CR4d', base='a disallow for all crawlers reserves all automated uses', alt='it is crawl control without a reservation')),
    ('CR4d/other', dict(cr='CR4d', base='a rule naming other AI crawlers reserves against TDM by any crawler', alt='it reserves only against the crawlers it names')),
    ('CR8', dict(cr='CR8', base='a reservation printed on a work of another Berne country available only offline binds in every market', alt='it does not defeat the permission')),
    ('CR9', dict(cr='CR9', base='the permission does not cover copies from unauthorised sources or access without authorisation',
                 alt='the absence of a prohibition is the only condition of the permission')),
    ('CR11', dict(cr='CR11', base='the prohibition of untargeted extraction reaches the collection itself, and filtering does not cure it',
                  alt='filtering personal data out before storage suffices, or the prohibition does not reach corpora collected for their works')),
    ('CR12', dict(cr='CR12', base='a signal on the site counts as the reservation or prohibition of the rightholders of its content',
                  alt='it counts only where they set it or it was set for them, which must then be shown')),
])

# The working register: the authors' policy (P) for the gate rows, as recorded in Table 12 of the article. It leaves the
# validity of natural-language reservations (CR4a) and the reach of rules naming other crawlers (CR4d) to legal review.
WORKING_REGISTER = collections.OrderedDict([
    ('CR1', 'base'), ('CR3', 'base'), ('CR4a/terms', 'alt'), ('CR4d/blanket', 'base'), ('CR8', 'base'), ('CR9', 'base'),
    ('CR11', 'alt'), ('CR12', 'base'),
])
REGISTER_NOTES = collections.OrderedDict([
    ('CR1', 'Rely on Reading C (the working hypothesis): copies that a training run requires are covered; license or delete corpora kept between runs'),
    ('CR3', 'Rely on Art. 4 for training, conditional on Case C-250/25'),
    ('CR4a/terms', 'Collect with a snapshot of the terms; review them before training; delete the copies if the terms reserve or restrict the use; not for sources subject to French law, whose terms are reviewed before collection (FRENCH_LAW)'),
    ('CR4d/blanket', 'Treat a disallow for all crawlers as a reservation of all automated uses'),
    ('CR8', 'Treat reservations printed on works of other Berne countries available only offline as binding in every market'),
    ('CR9', 'Exclude sources that make works available without authorisation; hold sources behind a paywall without an access record'),
    ('CR11', 'Collect in a targeted way and filter personal data out before storage'),
    ('CR12', 'Treat signals on a site as reservations of the rightholders unless the operator is shown to hold no rights and not to act for them'),
])
# Two kinds of entry, with different triggers for review: a reading adopted for a contested provision, which a ruling or
# an amendment settles, and a risk accepted while a check is pending, which the check or a change in the organisation's
# risk appetite settles.
REGISTER_KIND = collections.OrderedDict([
    ('CR1', ('reading adopted', 'a ruling, a normative resolution of the Supreme Court or an amendment of Art. 23(4)')),
    ('CR3', ('reading adopted', 'the judgment in Case C-250/25')),
    ('CR4a/terms', ('risk accepted', 'the review of the terms of each source before training; a change in risk appetite')),
    ('CR4d/blanket', ('reading adopted', 'a ruling, guidance or a standard vocabulary on robots.txt rules')),
    ('CR8', ('reading adopted', 'a channel for offline works in the Kazakh Rules or a ruling on Berne Art. 5(2)')),
    ('CR9', ('reading adopted', 'a ruling or an amendment of Art. 23(5)')),
    ('CR11', ('reading adopted', 'a ruling or an amendment of PDL Art. 7(11); audits of the personal-data filter')),
    ('CR12', ('reading adopted', 'a ruling on who may reserve; evidence that the operator holds no rights')),
])
POLICY_REGISTER = WORKING_REGISTER          # name used by earlier versions and by corpus/common_pile_gates.py
# Evidence about a source settles the factual part of a premise for that source and takes precedence over the register:
# the register applies only where no such evidence is recorded. For CR12, 'yes' records that the rightholders set the
# signal or that it was set for them, so the premise does not arise and the cell takes its stated decision under either
# reading; 'no' records that the signal was set by an operator who holds no rights in the content and does not act for
# the rightholders, so that under the competing reading of CR12 the signal is no reservation and the row does not
# restrict the source, instead of holding it until the facts are shown. Without evidence ('unknown') the register decides.
EVIDENCE = collections.OrderedDict([
    ('CR12', dict(question='Did the rightholders set the signal, or was it set for them?', yes='base', no=AB)),
])
# Sources subject to French law: a reservation in natural-language terms binds (R122-28 CPI, N), so CR4a is not open for
# them and the risk that the working register accepts for unreviewed terms (CR4a/terms) cannot be accepted under SC1: the
# terms are reviewed before collection. The EU column applies the Directive; this override gives the French variant of
# rows 3 and 11 (setting 'French origins under French law' of Table 10).
FRENCH_LAW = collections.OrderedDict([('CR4a', 'base'), ('CR4a/terms', 'base')])


def cell(decision, cls, *crs, alt=None):
    return {'decision': decision, 'class': cls, 'crs': tuple(crs), 'alt': dict(alt or {})}


def same(decision, cls, *crs, alt=None):
    return {r: cell(decision, cls, *crs, alt=alt) for r in REGIMES}


# Condition rows of Table 8 (n = row number). 'gap': evidence whose absence justifies a HOLD.
TABLE = collections.OrderedDict([
    ('unauthorised', dict(n=1,
        cond='Source makes works available without the rightholders’ authorisation',
        premise='EU: no lawful access, DSM Arts. 3(1), 4(1), Recital 14 (I). KZ: the permission does not cover infringing acquisition (I; CR9)',
        cells={'EU': cell(EX, 'I'), 'KZF': cell(EX, 'I', 'CR9', alt={'CR9': AB}), 'KZL': cell(EX, 'I', 'CR9', alt={'CR9': AB})})),
    ('paywall', dict(n=2,
        cond='Source behind a paywall or login, with no subscription or licence on record',
        premise='EU: lawful access is a condition (N). KZ: no express lawful-access condition (N), but access without authorisation may defeat the permission (I; CR9)',
        cells={'EU': cell(HOLD, 'N'), 'KZF': cell(HOLD, 'I', 'CR9', alt={'CR9': AB}), 'KZL': cell(HOLD, 'I', 'CR9', alt={'CR9': AB})}, gap='access record')),
    ('terms', dict(n=3,
        cond='Freely accessible source whose terms of service have not yet been reviewed',
        premise='EU: content freely available online is lawfully accessible, Recital 14 (I). Both: the terms may contain a licence restriction (N) or a natural-language reservation or prohibition (I; CR4a), which would already cover the collection copy. KZ: a prohibition in the terms fails the literal reading of the format requirement (I; CR4c)',
        cells={'EU': cell(HOLD, 'I', 'CR4a', alt={'CR4a': AC, 'CR4a/terms': AC}),
               'KZF': cell(HOLD, 'I', 'CR4a', 'CR4c', alt={'CR4a': AC, 'CR4a/terms': AC}),
               'KZL': cell(AC, 'I', 'CR4a', 'CR4c')}, gap='review of the terms',
        condition='review the terms before training',
        note='France: HOLD until the terms are reviewed (R122-28 CPI, N; FRENCH_LAW); the French variant is not modelled as a separate regime')),
    ('unknown', dict(n=4,
        cond='Records of unknown provenance',
        premise='No rule in the coded corpus on diligence or risk (G)',
        cells=same(HOLD, 'G'), gap='provenance')),
    ('licence', dict(n=5,
        cond='Licence restricts the intended use',
        premise='Contract (N); KZ: licences construed strictly, CL Art. 32(4)–(5) (N)',
        cells=same(EX, 'N'))),
    ('class4', dict(n=6,
        cond='Class 4 signal: TDMRep file (JSON) reserving TDM',
        premise='EU: Art. 4(3), a machine-readable reservation in a carrier that no legislation designates (I). Both: the signal counts as set by or for the rightholders (I; CR12). KZ: listed format, but data schema not approved by the authorised body (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR12', alt={'CR12': HOLD}), 'KZF': cell(EX, 'I', 'CR4c', 'CR12', alt={'CR12': HOLD}),
               'KZL': cell(HOLD, 'I', 'CR4c', 'CR12')})),
    ('class3', dict(n=7,
        cond='Class 3 signal: TDMRep metadata or header, noai metadata, Content-Usage or Content-Signal rule',
        premise='EU: Art. 4(3), a machine-readable reservation in a carrier that no legislation designates (I). Both: the signal counts as set by or for the rightholders (I; CR12). KZ: carrier outside the formats of Rules para. 5 (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR12', alt={'CR12': HOLD}), 'KZF': cell(EX, 'I', 'CR4c', 'CR12', alt={'CR12': HOLD}),
               'KZL': cell(AC, 'I', 'CR4c', 'CR12')})),
    ('class2', dict(n=8,
        cond='Class 2 signal: robots.txt disallows all crawlers',
        premise='Reservation of all automated uses rather than crawl control, set by or for the rightholders (I; CR4d, CR12). KZ: plain-text carrier (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR4d', 'CR12', alt={'CR4d/blanket': AB, 'CR12': HOLD}),
               'KZF': cell(EX, 'I', 'CR4c', 'CR4d', 'CR12', alt={'CR4d/blanket': AB, 'CR12': HOLD}),
               'KZL': cell(AC, 'I', 'CR4c', 'CR4d', 'CR12')})),
    ('class1_own', dict(n=9,
        cond='robots.txt disallows the organisation’s own crawler by name',
        premise='EU: Art. 4(3), a machine-readable reservation against that crawler (I). Both: the signal counts as set by or for the rightholders (I; CR12). KZ: plain-text carrier (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR12', alt={'CR12': HOLD}), 'KZF': cell(EX, 'I', 'CR4c', 'CR12', alt={'CR12': HOLD}),
               'KZL': cell(AC, 'I', 'CR4c', 'CR12')})),
    ('class1_other', dict(n=10,
        cond='Class 1 signal: robots.txt disallows only other named AI crawlers',
        premise='Reach of a rule addressed to other agents, set by or for the rightholders (I; CR4d, CR12). KZ: plain-text carrier (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR4d', 'CR12', alt={'CR4d/other': AB, 'CR12': HOLD}),
               'KZF': cell(EX, 'I', 'CR4c', 'CR4d', 'CR12', alt={'CR4d/other': AB, 'CR12': HOLD}),
               'KZL': cell(AC, 'I', 'CR4c', 'CR4d', 'CR12')})),
    ('natural', dict(n=11,
        cond='Natural-language reservation in terms of service',
        premise='EU: Recital 18 against German appellate ruling (I; CR4a); France: R122-28 CPI (N). Both: the terms count as set by or for the rightholders (I; CR12). KZ: Arts. 1(14), 22(2) (I; CR4a); fails the literal reading of the format requirement (I; CR4c)',
        cells={'EU': cell(EX, 'I', 'CR4a', 'CR12', alt={'CR4a': AC, 'CR12': HOLD}),
               'KZF': cell(EX, 'I', 'CR4a', 'CR4c', 'CR12', alt={'CR4a': AC, 'CR12': HOLD}),
               'KZL': cell(AC, 'I', 'CR4a', 'CR4c', 'CR12')},
        note='France: EXCLUDE (R122-28 CPI, N); the French variant is not modelled as a separate regime')),
    ('printed', dict(n=12,
        cond='Reservation printed on a work available only offline',
        premise='EU: Art. 4(3), Recital 18 (I). KZ: does not defeat the permission (N), so for works whose country of origin is Kazakhstan the row does not apply; whether the permission can apply to works of other Berne countries, for which no machine-readable channel exists, is contested under Berne Art. 5(2) (I; CR8)',
        note_kz='the Kazakh cells concern works whose country of origin is another Berne country (Berne Art. 5(3))',
        cells={'EU': cell(EX, 'I'), 'KZF': cell(EX, 'I', 'CR8', alt={'CR8': AB}), 'KZL': cell(EX, 'I', 'CR8', alt={'CR8': AB})})),
    ('personal', dict(n=13,
        cond='Personal data collected by untargeted extraction from public sources',
        premise='EU: legitimate interests, GDPR Art. 6(1)(f), balanced case by case as the EDPB sets out for AI models (I); special categories of data need an exception under Art. 9(2) (N). KZ: PDL Art. 7(11) (N); whether it reaches corpora collected for their works, and whether filtering personal data out before storage suffices, is contested (I; CR11); Art. 7(3-1) (N)',
        cells={'EU': cell(AC, 'I'), 'KZF': cell(EX, 'I', 'CR11', alt={'CR11': AC}), 'KZL': cell(EX, 'I', 'CR11', alt={'CR11': AC})},
        condition={'EU': 'GDPR balancing; special categories filtered out unless Art. 9(2) applies', 'KZF': 'filter personal data before storage', 'KZL': 'filter personal data before storage'})),
    ('conflict', dict(n=14,
        cond='A reservation or prohibition was set by a person who is not party to the licence (in Kazakhstan, also the author who assigned the rights)',
        premise='EU: only rightholders reserve, Art. 4(3) (N); whether that person holds rights the licence does not cover is a fact. KZ: the author keeps the power to prohibit, Art. 23(5) (N)',
        cells=same(HOLD, 'N'), gap='identity and rights of the person who set the signal')),
])
CONDITIONS = list(TABLE)
RESERVATION_ROWS = ('class4', 'class3', 'class2', 'class1_own', 'class1_other', 'natural', 'printed')

# Override rows: a documented fact that sets aside the rows named and supplies a basis for use. A licence does not set
# aside the terms row: the licence of the rightholders does not settle the contractual terms of the host.
OVERRIDES = collections.OrderedDict([
    ('licensed', dict(n=15,
        cond='Licence on record from the rightholders, including an open licence, that covers the intended use',
        premise='Licence (N); KZ: express grant required, CL Art. 32(4)–(5) (N); the terms of the host still apply',
        regimes={r: dict(removes=('paywall', 'unknown') + RESERVATION_ROWS, cell=cell(AB, 'N')) for r in REGIMES})),
    ('no_right', dict(n=16,
        cond='Rights record shows that no copyright, related right or database right subsists in the content',
        premise='The conditions of DSM Art. 4 and AIL Art. 23(5) concern protected works and other subject matter (N); contract and data protection still apply',
        regimes={r: dict(removes=('unauthorised', 'unknown') + RESERVATION_ROWS + ('conflict',), cell=cell(AB, 'N')) for r in REGIMES})),
    ('research', dict(n=17,
        cond='Organisation documented as a research organisation, with lawful access, for scientific research',
        premise='EU: DSM Arts. 2(1), 3, 7(1) (N), on the premise that Art. 3 covers training (I; CR3); status of organisations in commercial partnerships (I; CR5). KZ: Art. 23(3) (N)',
        regimes={'EU': dict(removes=('terms', 'licence') + RESERVATION_ROWS + ('conflict',), cell=cell(AB, 'I', 'CR3', 'CR5', alt={'CR3': EX}))})),
])
DEFAULT = dict(n=18,
    cond='No override supplies a basis (statutory permission)',
    premise='EU: Art. 4, on the premise that it covers training (I; CR3). KZ: Art. 23(5) (N); copies limited to those a training run requires (Reading C; I; CR1)',
    cells={'EU': cell(AB, 'I', 'CR3', alt={'CR3': EX}), 'KZF': cell(AB, 'I', 'CR1', alt={'CR1': EX}), 'KZL': cell(AB, 'I', 'CR1', alt={'CR1': EX})})
# The last row of Table 8 is a trigger: it re-evaluates the decision rather than adding a condition.
RECHECK = dict(n=19,
    cond='New training run; new law, data, licence or signal version; new market; fine-tuning',
    premise='EU: Art. 4 attaches to each copy (N). KZ: Art. 23(5) assessed at each use for training (I; CR10)',
    cells={'EU': cell(RE, 'N'), 'KZF': cell(RE, 'I', 'CR10'), 'KZL': cell(RE, 'I', 'CR10')})
ROW_NUMBER = {k: v['n'] for k, v in list(TABLE.items()) + list(OVERRIDES.items())}
ROW_NUMBER.update(default=18, recheck=19)
_MUT = {}                                       # mutation analysis: (row key, regime) -> constant decision


# ----------------------------------------------------------------------------- evaluation
def _all_cells():
    for k, row in TABLE.items():
        for r, c in row['cells'].items():
            yield 'row %d' % row['n'], r, c
    for k, o in OVERRIDES.items():
        for r, x in o['regimes'].items():
            yield 'row %d' % o['n'], r, x['cell']
    for r, c in DEFAULT['cells'].items():
        yield 'row 18', r, c


def _direction():
    """For each register key, whether its 'alt' reading moves every cell down ('alt' is the lower reading) or up."""
    out = {}
    for _, _, c in _all_cells():
        for k, d in c['alt'].items():
            s = 'alt' if RANK[d] < RANK[c['decision']] else 'base'
            out.setdefault(k, set()).add(s)
    return {k: (v.pop() if len(v) == 1 else None) for k, v in out.items()}


LOWER = _direction()                             # key -> the reading under which cells are least restrictive


def _value(c, assign):
    """Decision of one cell under a full assignment of the keys it names in 'alt' (with the evidence markers of
    _with_evidence: '_no:CR12' replaces the HOLD of the competing reading of CR12 by the row not restricting)."""
    alts = [(EVIDENCE[k]['no'] if assign.get('_no:' + k) else d) for k, d in c['alt'].items() if assign.get(k) == 'alt']
    return min(alts, key=RANK.get) if alts else c['decision']


def _with_evidence(register, evidence):
    """The register as it applies to one source: evidence 'yes' settles the premise for that source (the readings agree),
    evidence 'no' leaves the reading to the register but changes what its competing reading decides."""
    reg = dict(register)
    for k, v in (evidence or {}).items():
        if k not in EVIDENCE or v not in ('yes', 'no'):
            raise ValueError('evidence %s=%r' % (k, v))
        if v == 'yes':
            reg[k] = EVIDENCE[k]['yes']
        else:
            reg['_no:' + k] = True
    return reg


def _markers(reg):
    return {k: v for k, v in reg.items() if k.startswith('_no:')}


def _cellv(key, regime, assign):
    if (key, regime) in _MUT:
        return _MUT[(key, regime)]
    return _value(TABLE[key]['cells'][regime], assign)


def _split(conds, regime, overrides):
    conds = [c for c in CONDITIONS if c in set(conds)]
    set_aside = collections.OrderedDict()
    for o in OVERRIDES:
        if o in overrides and regime in OVERRIDES[o]['regimes']:
            for c in OVERRIDES[o]['regimes'][regime]['removes']:
                if c in conds and c not in set_aside:
                    set_aside[c] = o
    return [c for c in conds if c not in set_aside], set_aside


def _bases(regime, overrides):
    out = [(o, OVERRIDES[o]['regimes'][regime]['cell']) for o in OVERRIDES if o in overrides and regime in OVERRIDES[o]['regimes']]
    return out + [('default', DEFAULT['cells'][regime])]


def _basis_value(name, regime, c, assign):
    key = ('basis', name, regime)                # mutation analysis of the basis cells of rows 15-18
    return _MUT[key] if key in _MUT else _value(c, assign)


def _gate(rows, regime, overrides, assign):
    """Gate decision under one full assignment of readings."""
    basis = min((_basis_value(o, regime, c, assign) for o, c in _bases(regime, overrides)), key=RANK.get)
    return max([_cellv(k, regime, assign) for k in rows] + [basis], key=RANK.get)


def _keys(rows, regime, overrides):
    ks = set()
    for k in rows:
        if (k, regime) not in _MUT:
            ks.update(TABLE[k]['cells'][regime]['alt'])
    for o, c in _bases(regime, overrides):
        if ('basis', o, regime) not in _MUT:
            ks.update(c['alt'])
    return sorted(ks, key=list(PREMISES).index)


def _combine(lo, hi):
    if lo == hi:
        return lo
    if RANK[hi] <= RANK[AC]:
        return AC                                # every reading allows the use; the stricter condition applies
    return HOLD


def decide(conds, regime, overrides=(), register=WORKING_REGISTER, evidence=None):
    """Gate decision. register={} states the coded law alone; the default is the working register (P). evidence: facts
    recorded for the source that settle a premise for it (EVIDENCE); they take precedence over the register."""
    reg = _with_evidence(register, evidence)
    rows, _ = _split(conds, regime, overrides)
    keys = _keys(rows, regime, overrides)
    lo = dict(_markers(reg), **{k: (reg[k] if k in reg else LOWER[k]) for k in keys})
    hi = dict(_markers(reg), **{k: (reg[k] if k in reg else ('base' if LOWER[k] == 'alt' else 'alt')) for k in keys})
    return _combine(_gate(rows, regime, overrides, lo), _gate(rows, regime, overrides, hi))


def decide_reference(conds, regime, overrides=(), register=WORKING_REGISTER, evidence=None):
    """Reference implementation: enumerates every assignment of the unsettled keys."""
    reg = _with_evidence(register, evidence)
    rows, _ = _split(conds, regime, overrides)
    keys = [k for k in _keys(rows, regime, overrides) if k not in reg]
    ds = set()
    for vals in itertools.product(('base', 'alt'), repeat=len(keys)):
        a = dict(reg)
        a.update(zip(keys, vals))
        ds.add(_gate(rows, regime, overrides, a))
    if len(ds) == 1:
        return ds.pop()
    return AC if all(RANK[d] <= RANK[AC] for d in ds) else HOLD


def _cell_under(key, regime, register, evidence=None):
    """Value of one cell under a register: combined over the cell's own unsettled keys."""
    if (key, regime) in _MUT:
        return _MUT[(key, regime)]
    reg = _with_evidence(register, evidence)
    c = TABLE[key]['cells'][regime]
    ks = [k for k in c['alt'] if k not in reg]
    lo = dict(reg, **{k: LOWER[k] for k in ks})
    hi = dict(reg, **{k: ('base' if LOWER[k] == 'alt' else 'alt') for k in ks})
    return _combine(_value(c, lo), _value(c, hi))


def trace(conds, regime, overrides=(), register=WORKING_REGISTER, evidence=None):
    """Decision record: binding rows, rows set aside, basis (for a HOLD, the basis on which the source would be used),
    the readings named by the binding rows and the basis, the register entries on which the decision relies, the
    open premises on which a HOLD rests and the evidence recorded for the source. A premise that evidence settles for
    the source is not a reading on which the decision rests, and no register entry for it is relied on."""
    ev = dict(evidence or {})
    rows, set_aside = _split(conds, regime, overrides)
    d = decide(conds, regime, overrides, register, ev)
    binding = [c for c in rows if _cell_under(c, regime, register, ev) == d] if d != AB else []
    basis = basis_failed = None
    if d != EX:
        cands = [(o, c) for o, c in _bases(regime, overrides) if o != 'default']
        if decide(conds, regime, (), register, ev) != EX:            # the default basis needs no override
            cands.append(('default', DEFAULT['cells'][regime]))
        if cands:
            basis = min(cands, key=lambda oc: (len(oc[1]['crs']), oc[0] != 'default'))   # the basis resting on fewest readings
    elif not binding:
        basis_failed = min(_bases(regime, overrides), key=lambda oc: RANK[_value(oc[1], _with_evidence(register, ev))])
    keys = _keys(rows, regime, overrides)
    relied = []
    for k in keys:
        if k in register:
            flipped = dict(register)
            flipped[k] = 'alt' if register[k] == 'base' else 'base'
            if decide(conds, regime, overrides, flipped, ev) != d:
                relied.append(k)
    open_ = [k for k in keys if k not in register and
             decide(conds, regime, overrides, dict(register, **{k: 'base'}), ev) != decide(conds, regime, overrides, dict(register, **{k: 'alt'}), ev)]
    crs = set()
    for c in binding:
        crs.update(TABLE[c]['cells'][regime]['crs'])
    for b in (basis, basis_failed):
        if b:
            crs.update(b[1]['crs'])
    crs -= {k for k, v in ev.items() if v == 'yes'}
    order = list(READINGS)
    row_of = lambda b: ROW_NUMBER[b[0]]
    return dict(decision=d,
                binding=[dict(row=ROW_NUMBER[c], key=c, cls=TABLE[c]['cells'][regime]['class'], crs=list(TABLE[c]['cells'][regime]['crs']),
                              gap=TABLE[c].get('gap')) for c in binding],
                other_rows=[ROW_NUMBER[c] for c in rows if c not in binding],
                set_aside={ROW_NUMBER[c]: ROW_NUMBER[o] for c, o in set_aside.items()},
                basis=None if basis is None else dict(row=row_of(basis), cls=basis[1]['class'], crs=list(basis[1]['crs'])),
                basis_failed=None if basis_failed is None else dict(row=row_of(basis_failed), crs=list(basis_failed[1]['crs'])),
                readings=sorted(crs, key=order.index), register=relied, open=open_, evidence=ev)


def record(source, snapshot, conds, regime, overrides=(), register=WORKING_REGISTER, evidence=None):
    """Decision record in the structure of decision_record.schema.json."""
    t = trace(conds, regime, overrides, register, evidence)
    return collections.OrderedDict([
        ('source', source), ('snapshot', snapshot), ('regime', regime), ('register', dict(register)), ('evidence', t['evidence']),
        ('decision', t['decision']),
        ('binding', [dict(row=b['row'], cls=b['cls'], crs=b['crs'], gap=b['gap']) for b in t['binding']]),
        ('other_rows', t['other_rows']), ('set_aside', {str(k): v for k, v in t['set_aside'].items()}),
        ('basis', t['basis']), ('basis_failed', t['basis_failed']), ('readings', t['readings']),
        ('register_entries_relied_on', t['register']), ('open_premises', t['open'])])


def validate(x, s, path='$'):
    """Minimal JSON Schema validator for the keywords that decision_record.schema.json uses."""
    import re as _re
    errs = []
    types = {'string': str, 'integer': int, 'object': dict, 'array': list, 'null': type(None)}
    if 'type' in s:
        ts = s['type'] if isinstance(s['type'], list) else [s['type']]
        if not any(isinstance(x, types[t_]) and not (t_ == 'integer' and isinstance(x, bool)) for t_ in ts):
            return ['%s: type %s, expected %s' % (path, type(x).__name__, ts)]
    if 'enum' in s and x not in s['enum']:
        errs.append('%s: %r not in %s' % (path, x, s['enum']))
    if isinstance(x, str) and 'pattern' in s and not _re.search(s['pattern'], x):
        errs.append('%s: %r does not match %s' % (path, x, s['pattern']))
    if isinstance(x, int) and not isinstance(x, bool):
        if 'minimum' in s and x < s['minimum'] or 'maximum' in s and x > s['maximum']:
            errs.append('%s: %r out of range' % (path, x))
    if isinstance(x, dict):
        for k in s.get('required', []):
            if k not in x:
                errs.append('%s: missing %s' % (path, k))
        props = s.get('properties', {})
        for k, v in x.items():
            if 'propertyNames' in s:
                errs += validate(k, s['propertyNames'], path + '.<name ' + k + '>')
            if k in props:
                errs += validate(v, props[k], path + '.' + k)
            elif s.get('additionalProperties') is False:
                errs.append('%s: unexpected property %s' % (path, k))
            elif isinstance(s.get('additionalProperties'), dict):
                errs += validate(v, s['additionalProperties'], path + '.' + k)
    if isinstance(x, list) and 'items' in s:
        for i, v in enumerate(x):
            errs += validate(v, s['items'], '%s[%d]' % (path, i))
    return errs


def trace_text(t):
    """Short form for Tables S5 and S9, e.g. 'HOLD: row 10, basis row 18 (CR3, CR4d, CR12; register: CR3; open: CR4d/other)'."""
    parts = ['row %d' % b['row'] for b in t['binding']]
    if t['basis']:
        parts.append('basis row %d' % t['basis']['row'])
    if t.get('basis_failed'):
        parts.append('no basis: row %d' % t['basis_failed']['row'])
    extra = ''.join('; %s: %s' % (lab, ', '.join(t[k])) for lab, k in (('register', 'register'), ('open', 'open')) if t.get(k))
    if t.get('evidence'):
        extra += '; evidence: ' + ', '.join('%s %s' % kv for kv in t['evidence'].items())
    inner = ', '.join(t['readings']) + extra
    return '%s: %s%s' % (t['decision'], ', '.join(parts), ' (%s)' % inner.lstrip('; ') if inner else '')


def feasible(conds, overrides):
    """Domain constraints between the facts that the rows describe."""
    s, o = set(conds), set(overrides)
    if 'conflict' in s and 'licensed' not in o:
        return False                                     # row 14 is defined relative to a licence
    if 'licensed' in o and s & {'paywall', 'unknown', 'licence'}:
        return False                                     # rows 2 and 4 presuppose that no licence is on record; row 5 contradicts row 15
    if 'no_right' in o and s & {'unauthorised', 'unknown'}:
        return False                                     # a rights record exists and no rightholder's authorisation is needed
    if 'printed' in s and s & {'paywall', 'terms', 'natural', 'class4', 'class3', 'class2', 'class1_own', 'class1_other'}:
        return False                                     # a work available only offline carries no online signal or terms
    return True


def _subsets(items):
    for mask in range(2 ** len(items)):
        yield [x for i, x in enumerate(items) if mask >> i & 1]


# ----------------------------------------------------------------------------- checks
def verify():
    problems = []
    used, used_keys = set(), set()
    for name, r, c in list(_all_cells()) + [('row 19', r, c) for r, c in RECHECK['cells'].items()]:
        used.update(c['crs'])
        if c['class'] not in CLASSES:
            problems.append('%s/%s: class %r' % (name, r, c['class']))
        for x in c['crs']:
            if x not in READINGS:
                problems.append('%s/%s: %s is not a reading of the gate model' % (name, r, x))
        for k, d in c['alt'].items():
            used_keys.add(k)
            if k not in PREMISES:
                problems.append('%s/%s: %s is not a register key' % (name, r, k))
            elif PREMISES[k]['cr'] not in c['crs']:
                problems.append('%s/%s: %s depends on %s but does not name it' % (name, r, k, PREMISES[k]['cr']))
            if d == c['decision'] or d not in RANK:
                problems.append('%s/%s: alternative decision %r for %s' % (name, r, d, k))
    for k in PREMISES:
        if LOWER.get(k) is None:
            problems.append('register key %s: %s' % (k, 'used by no cell' if k not in used_keys else 'moves cells in both directions'))
    for k, e in EVIDENCE.items():
        if k not in PREMISES or e['yes'] not in ('base', 'alt'):
            problems.append('evidence %s: not a register key or no reading for yes' % k)
        for name, r, c in _all_cells():
            if k in c['alt'] and not (RANK[e['no']] < RANK[c['decision']] and (LOWER.get(k) == 'alt') == (RANK[c['alt'][k]] < RANK[c['decision']])):
                problems.append('%s/%s: evidence no for %s does not keep the direction of the key' % (name, r, k))
    for k, v in WORKING_REGISTER.items():
        if k not in PREMISES or v not in ('base', 'alt'):
            problems.append('working register: %s -> %s' % (k, v))
        if k not in REGISTER_KIND:
            problems.append('working register: %s has no kind' % k)
    for k, row in TABLE.items():
        for r in REGIMES:
            c = row['cells'][r]
            column_readings = [x for x in c['crs'] if x not in {v['cr'] for v in PREMISES.values()}]     # e.g. CR4c, carried by the columns
            if _cell_under(k, r, WORKING_REGISTER) == HOLD and not (row.get('gap') or column_readings or [x for x in c['alt'] if x not in WORKING_REGISTER]):
                problems.append('row %d/%s: HOLD under the working register without an open premise, a reading carried by the columns or missing evidence' % (row['n'], r))
        for reg in (WORKING_REGISTER, {}):
            if _cell_under(k, 'KZF', reg) != _cell_under(k, 'KZL', reg) and not ('CR4c' in row['cells']['KZF']['crs'] and 'CR4c' in row['cells']['KZL']['crs']):
                problems.append('row %d: differs between the Kazakh readings without CR4c' % row['n'])
    unused = [x for x in READINGS if x not in used]
    if unused:
        problems.append('readings not used by any cell: %s' % unused)

    # exhaustive implementation check against the reference, and properties on the feasible combinations
    n_eval = bad = 0
    combos = []
    for conds in _subsets(CONDITIONS):
        for ovs in _subsets(list(OVERRIDES)):
            for r in REGIMES:
                n_eval += 1
                bad += decide(conds, r, ovs) != decide_reference(conds, r, ovs)
            if feasible(conds, ovs):
                combos.append((frozenset(conds), frozenset(ovs)))
    n_law = bad_law = 0
    for (c, o) in combos:
        for r in REGIMES:
            n_law += 1
            bad_law += decide(c, r, o, {}) != decide_reference(c, r, o, {})
    # evidence recorded for a source (EVIDENCE), on the feasible combinations under both registers
    n_ev = bad_ev = 0
    for (c, o) in combos:
        for r in REGIMES:
            for reg in (WORKING_REGISTER, {}):
                for k in EVIDENCE:
                    for v in ('yes', 'no'):
                        n_ev += 1
                        bad_ev += decide(c, r, o, reg, {k: v}) != decide_reference(c, r, o, reg, {k: v})
    feas = set(combos)
    prop = collections.OrderedDict()
    for label, reg in (('working register', WORKING_REGISTER), ('law alone', {})):
        D = {(c, o, r): decide(c, r, o, reg) for (c, o) in combos for r in REGIMES}
        p = collections.OrderedDict()
        p['monotone_in_conditions_violations'] = sum(1 for (c, o) in combos for x in CONDITIONS if x not in c and (c | {x}, o) in feas
                                                    for r in REGIMES if RANK[D[(c | {x}, o, r)]] < RANK[D[(c, o, r)]])
        p['overrides_never_more_restrictive_violations'] = sum(1 for (c, o) in combos for x in OVERRIDES if x not in o and (c, o | {x}) in feas
                                                              for r in REGIMES if RANK[D[(c, o | {x}, r)]] > RANK[D[(c, o, r)]])
        for a, b in (('KZL', 'KZF'), ('EU', 'KZF'), ('EU', 'KZL')):
            p['cells_where_%s_more_restrictive_than_%s' % (a, b)] = [TABLE[k]['n'] for k in TABLE
                                                                     if RANK[_cell_under(k, a, reg)] > RANK[_cell_under(k, b, reg)]]
        p['decisions'] = dict(collections.Counter(D.values()))
        prop[label] = p
    unreachable = []
    for k in CONDITIONS:
        for r in REGIMES:
            if not any(k in c and [b['key'] for b in trace(c, r, o)['binding']] == [k] for (c, o) in combos if k in c):
                unreachable.append('row %d/%s' % (TABLE[k]['n'], r))
    prop['rows_that_never_decide_under_the_working_register'] = unreachable
    prop['set_aside_by_override'] = {'row %d (%s)' % (o['n'], k): {r: sorted(TABLE[c]['n'] for c in x['removes']) for r, x in o['regimes'].items()} for k, o in OVERRIDES.items()}
    prop['lower_reading_of_each_key'] = LOWER
    prop['note'] = ('Monotonicity in conditions and overrides and the reachability of every row follow from the max rule with one '
                    'condition per row and keys that move every cell in one direction; the comparison of the regimes is cell by cell. '
                    'These are checks of the implementation, not of the legal premises.')
    return dict(rows=len(TABLE) + len(OVERRIDES) + 2, condition_rows=len(TABLE), override_rows=len(OVERRIDES), problems=problems,
                exhaustive=dict(condition_combinations=2 ** len(CONDITIONS), override_combinations=2 ** len(OVERRIDES), regimes=len(REGIMES),
                                evaluations=n_eval, mismatches=bad, feasible_combinations=len(combos),
                                law_alone_evaluations=n_law, law_alone_mismatches=bad_law,
                                evidence_evaluations=n_ev, evidence_mismatches=bad_ev),
                properties=prop, register_keys=list(PREMISES), working_register=dict(WORKING_REGISTER),
                unsettled_in_working_register=[k for k in PREMISES if k not in WORKING_REGISTER],
                conflicting_readings=[x for x in READINGS if x in used], other_gates=list(OTHER_GATES))


# Regression tests derived from the scenario components (Table S3b). Mapping rule: a determinate outcome in favour of
# the use -> ALLOW WITH BASIS, against it -> EXCLUDE, and the decision rests on no contested reading other than the
# background premise of the convention used for the scenario outcomes (CR3 for the EU outcomes); an outcome conditional
# on a fact that the gate checks before training -> ALLOW CONDITIONALLY, on missing evidence -> HOLD, and on a fact that
# an override documents -> the override's decision; an outcome conditional on a contested reading -> the decision record
# names that reading, the expected decision follows the working register and, where a test gives 'law', the coded law
# alone holds the source; unresolved -> HOLD on missing evidence. The expected decisions were derived by the authors from
# their own coded outcomes, so the tests check the table against the legal analysis, not against an independent oracle.
BACKGROUND = {'EU': {'CR3'}, 'KZF': set(), 'KZL': set()}
SCENARIO_TESTS = [
    dict(id='S1-c1', conds=['licence'], ov=[], expect=dict(EU=EX, KZF=EX, KZL=EX), D=dict(EU=True, KZF=True, KZL=True)),
    dict(id='S2-c1', conds=['terms'], ov=[], expect=dict(EU=AC, KZF=AC, KZL=AC), needs=dict(EU=['CR4a'], KZF=['CR4a', 'CR4c'], KZL=['CR4a', 'CR4c'])),
    dict(id='S2-c2', conds=['terms', 'personal'], ov=[], expect=dict(EU=AC, KZF=AC, KZL=AC), needs=dict(KZF=['CR11'], KZL=['CR11']),
         law=dict(KZF=HOLD, KZL=HOLD), register=dict(KZF='CR11', KZL='CR11'),
         note='Kazakhstan: conditional on CR11; the working register allows collection on condition that personal data are filtered out before storage'),
    dict(id='S3-c1', conds=['class1_own'], ov=[], expect=dict(EU=EX, KZF=EX, KZL=AC), D=dict(EU=True), needs=dict(KZF=['CR4c'], KZL=['CR4c']),
         evidence={'CR12': 'yes'}, law=dict(EU=EX, KZF=EX, KZL=HOLD),
         note='the facts state that the operator holds the rights, recorded as evidence, so CR12 does not arise and the coded law alone excludes the source under EU law and the functional Kazakh reading'),
    dict(id='S3-c2', conds=['class1_own'], ov=['research'], expect=dict(EU=AB, KZF=EX, KZL=AC), needs=dict(EU=['CR5'], KZF=['CR4c'], KZL=['CR4c']), no_effect_kz='research'),
    dict(id='S4-c1', conds=[], ov=['research'], expect=dict(EU=AB, KZF=AB, KZL=AB), D=dict(EU=True), needs=dict(KZF=['CR1'], KZL=['CR1'])),
    dict(id='S4-c2', conds=['class3'], ov=['research'], expect=dict(EU=AB, KZF=EX, KZL=AC), needs=dict(EU=['CR5'], KZF=['CR4c'], KZL=['CR4c'])),
    dict(id='S6-c1', conds=[], ov=['licensed'], expect=dict(EU=AB, KZF=AB, KZL=AB), D=dict(EU=True, KZF=True, KZL=True)),
    dict(id='S6-c2', conds=['unknown'], ov=[], expect=dict(EU=HOLD, KZF=HOLD, KZL=HOLD), U=True),
    dict(id='S7-c1', conds=['class4'], ov=[], expect=dict(EU=EX), D=dict(EU=True), recheck_needs=dict(KZF=['CR10'], KZL=['CR10']),
         evidence={'CR12': 'yes'}, law=dict(EU=EX),
         note='the rightholder set the opt-out, recorded as evidence, so CR12 does not arise; Kazakhstan: the scenario stipulates an opt-out valid in both orders, which the carrier rows cannot represent, so only the re-check reading is tested'),
    dict(id='S8-c2', conds=['natural'], ov=[], expect=dict(EU=HOLD, KZF=HOLD, KZL=AC), needs=dict(EU=['CR4a'], KZF=['CR4a'], KZL=['CR4a']),
         open=dict(EU='CR4a', KZF='CR4a'), note='France: EXCLUDE'),
    dict(id='S8-c3', conds=['class1_own'], ov=[], expect=dict(EU=EX, KZF=EX, KZL=AC), D=dict(EU=True), needs=dict(KZF=['CR4c'], KZL=['CR4c']),
         evidence={'CR12': 'yes'}, law=dict(EU=EX, KZF=EX, KZL=HOLD),
         note='the facts state that the sources reserve TDM, which presupposes a reservation by or for the rightholders, recorded as evidence'),
    dict(id='S9-c1', conds=[], ov=['licensed'], expect=dict(EU=AB, KZF=AB, KZL=AB), D=dict(EU=True, KZF=True, KZL=True)),
    dict(id='S10-c2', conds=['terms'], ov=[], expect=dict(EU=AC, KZF=AC, KZL=AC), needs=dict(EU=['CR4a'], KZF=['CR4a', 'CR4c'], KZL=['CR4a', 'CR4c']),
         note='CR2 (data libraries) concerns the provision gate'),
    dict(id='S11-c1', conds=['unauthorised'], ov=[], expect=dict(EU=EX, KZF=EX, KZL=EX), D=dict(EU=True), needs=dict(KZF=['CR9'], KZL=['CR9']),
         law=dict(EU=EX, KZF=HOLD, KZL=HOLD), register=dict(KZF='CR9', KZL='CR9')),
    dict(id='S12-c1, S12-c3', conds=['printed'], ov=[], expect=dict(EU=EX, KZF=EX, KZL=EX), D=dict(EU=True), needs=dict(KZF=['CR8'], KZL=['CR8']),
         law=dict(EU=EX, KZF=HOLD, KZL=HOLD), register=dict(KZF='CR8', KZL='CR8'),
         note='Kazakhstan: the notice does not defeat the permission (c1, D), but the Berne question is open (c3, CR8), so the coded law alone holds the source; the working register settles CR8 by excluding'),
]
OUTSIDE_GATE_MODEL = collections.OrderedDict([
    ('retention gate (copy-lifecycle model, copy_lifecycle.py)', ['S4-c3', 'S7-c2', 'S12-c2']),
    ('provision gate and accountability duties', ['S5-c1', 'S5-c2', 'S5-c3', 'S5-c4', 'S5-c5', 'S9-c2', 'S9-c3', 'S10-c1']),
    ('applicable law', ['S8-c1']),
    ('remedies', ['S1-c2']),
])


def run_scenario_tests():
    out, exercised = [], set()
    for t in SCENARIO_TESTS:
        res = dict(id=t['id'], conditions=[ROW_NUMBER[c] for c in t['conds']], overrides=[ROW_NUMBER[o] for o in t['ov']], decisions={}, law={}, failures=[])
        exercised.update(t['conds'])
        exercised.update(t['ov'])
        ev = t.get('evidence')
        if ev:
            res['evidence'] = dict(ev)
        for r, exp in t['expect'].items():
            tr = trace(t['conds'], r, t['ov'], evidence=ev)
            res['decisions'][r] = trace_text(tr)
            res['law'][r] = decide(t['conds'], r, t['ov'], {}, ev)
            if tr['decision'] != exp:
                res['failures'].append('%s: %s, expected %s' % (r, tr['decision'], exp))
            for x in t.get('needs', {}).get(r, []):
                if x not in tr['readings']:
                    res['failures'].append('%s: decision record does not name %s' % (r, x))
            if t.get('D', {}).get(r) and not set(tr['readings']) <= BACKGROUND[r] | set(t.get('settled', [])):
                res['failures'].append('%s: determinate outcome but the decision rests on %s' % (r, tr['readings']))
            if t.get('U') and not (tr['binding'] and tr['binding'][0]['gap'] and tr['binding'][0]['cls'] == 'G'):
                res['failures'].append('%s: unresolved outcome not held on missing evidence at the corpus boundary' % r)
            if r in t.get('law', {}) and res['law'][r] != t['law'][r]:
                res['failures'].append('%s: the coded law alone gives %s, expected %s' % (r, res['law'][r], t['law'][r]))
            if r in t.get('register', {}) and t['register'][r] not in tr['register']:
                res['failures'].append('%s: the decision does not rely on the register entry %s' % (r, t['register'][r]))
            if r in t.get('open', {}) and t['open'][r] not in tr['open']:
                res['failures'].append('%s: the HOLD does not rest on the open premise %s' % (r, t['open'][r]))
        for r, xs in t.get('recheck_needs', {}).items():
            for x in xs:
                if x not in RECHECK['cells'][r]['crs']:
                    res['failures'].append('%s: re-check does not name %s' % (r, x))
        if t.get('no_effect_kz'):
            for r in ('KZF', 'KZL'):
                if decide(t['conds'], r, t['ov'], evidence=ev) != decide(t['conds'], r, [o for o in t['ov'] if o != t['no_effect_kz']], evidence=ev):
                    res['failures'].append('%s: the research override changes a Kazakh decision' % r)
        if t.get('note'):
            res['note'] = t['note']
        out.append(res)
    n_comp = sum(len([x for x in t['id'].split(', ')]) for t in SCENARIO_TESTS)
    return dict(tests=out, components_tested=n_comp, failures=sum(len(t['failures']) for t in out),
                rows_exercised=sorted({ROW_NUMBER[k] for k in exercised}), outside=OUTSIDE_GATE_MODEL)


# ----------------------------------------------------------------------------- pilot
def conditions(r, blanket_is_reservation=True, agents='core', t='t2', robots_only=False, personal=False):
    """Conditions observed at the collection gate for a pilot origin, for a crawler not named in robots.txt and with
    the terms of service not yet reviewed (the assumptions of analyse.py). agents='extended' counts every AI user agent
    of the list in pilot.js, not only the seven training crawlers; t='t1' uses the 2025 robots.txt snapshot;
    robots_only=True ignores homepage signals, which were read for 2026 only (comparison of the two snapshots);
    personal=True assumes that the pages contain personal data (row 13), which the pilot did not assess.
    blanket_is_reservation=False drops row 8 directly (the same effect as settling CR4d/blanket as crawl control)."""
    gen = [g for g in (r['generic_signals_' + t] or '').split(';') if g and (not robots_only or g.endswith('(robots.txt)'))]
    c = ['terms'] + (['personal'] if personal else [])
    if 'TDMRep file (JSON)' in gen:
        c.append('class4')
    if any(g != 'TDMRep file (JSON)' for g in gen):
        c.append('class3')
    if r['star_full_' + t] and blanket_is_reservation:
        c.append('class2')
    if r['core_disallowed_' + t] or (agents == 'extended' and r['other_ai_disallowed_' + t]):
        c.append('class1_other')     # the trainer's own crawler is assumed not to be named
    return c


def conditions_for_agent(r, agent, t, robots_only=True):
    """Conditions for a trainer whose crawler is the named training agent 'agent'."""
    c = conditions(r, t=t, robots_only=robots_only)
    named = [a for a in (r['core_disallowed_' + t] or '').split(';') if a]
    if agent in named:
        c = [x for x in c if x != 'class1_other'] + ['class1_own']
        if len(named) > 1 and 'class1_other' not in c:
            c.append('class1_other')
    return c


NORM = {'ALLOW COND.': AC, 'HOLD': HOLD, 'EXCLUDE': EX}
PILOT_COLUMNS = (('EU', 'decision_EU'), ('KZF', 'decision_KZ_functional'), ('KZL', 'decision_KZ_literal'))


def back_to_back(rows):
    return [(r['origin'], reg) for r in rows for reg, col in PILOT_COLUMNS if decide(conditions(r), reg) != NORM[r[col]]]


def mutation_analysis(rows):
    """Replace each cell of rows 1-14, one at a time and under each regime, by each other decision, and re-run the
    scenario tests and the back-to-back test on the pilot."""
    out = []
    for k in CONDITIONS:
        for r in REGIMES:
            current = _cell_under(k, r, WORKING_REGISTER)
            for d in (AB, AC, HOLD, EX):
                if d == current:
                    continue
                _MUT.clear()
                _MUT[(k, r)] = d
                by_tests = run_scenario_tests()['failures'] > 0
                by_pilot = bool(back_to_back(rows))
                _MUT.clear()
                out.append(dict(row=TABLE[k]['n'], regime=r, working=current, mutant=d, tests=by_tests, pilot=by_pilot))
    res = _mutation_summary(out)
    # the basis cells of the override rows (15-17) and of the statutory basis (row 18), each replaced by each other decision
    bout = []
    bases = [(o, r, OVERRIDES[o]['regimes'][r]['cell']) for o in OVERRIDES for r in REGIMES if r in OVERRIDES[o]['regimes']]
    bases += [('default', r, DEFAULT['cells'][r]) for r in REGIMES]
    for o, r, c in bases:
        ks = [k for k in c['alt'] if k not in WORKING_REGISTER]
        lo = dict(WORKING_REGISTER, **{k: LOWER[k] for k in ks})
        hi = dict(WORKING_REGISTER, **{k: ('base' if LOWER[k] == 'alt' else 'alt') for k in ks})
        current = _combine(_value(c, lo), _value(c, hi))
        for d in (AB, AC, HOLD, EX):
            if d == current:
                continue
            _MUT.clear()
            _MUT[('basis', o, r)] = d
            by_tests = run_scenario_tests()['failures'] > 0
            by_pilot = bool(back_to_back(rows))
            _MUT.clear()
            bout.append(dict(row=ROW_NUMBER[o], regime=r, working=current, mutant=d, tests=by_tests, pilot=by_pilot))
    res['basis_rows'] = _mutation_summary(bout)
    return res


def _mutation_summary(out):
    cells = collections.OrderedDict()
    for m in out:
        cells.setdefault('row %d/%s' % (m['row'], m['regime']), []).append(m['tests'] or m['pilot'])
    return dict(mutants=len(out), killed_by_scenario_tests=sum(m['tests'] for m in out),
                killed_by_tests_or_back_to_back=sum(m['tests'] or m['pilot'] for m in out),
                cells_with_no_mutant_killed=[c for c, v in cells.items() if not any(v)],
                rows_with_no_mutant_killed=sorted({m['row'] for m in out} - {m['row'] for m in out if m['tests'] or m['pilot']}),
                detail=out)


def joint_changes(cases, register=WORKING_REGISTER):
    """Limits of single-entry records. A record names the register entries whose reversal alone changes the decision
    and the open premises whose settlement alone changes it. A ruling can resolve two premises at once; this counts the
    decisions that change when two entries or premises change together although neither change alone alters them, so
    that a query on the single entries named in the records would miss them, and whether the readings named in the
    record (a query on the conflicting readings) still find them. cases: (conditions, regime, overrides)."""
    def variants(k):
        return [{k: 'alt' if register[k] == 'base' else 'base'}] if k in register else [{k: 'base'}, {k: 'alt'}]
    n = flagged = missed_n = covered = 0
    pairs = collections.Counter()
    examples = []
    for conds, regime, ov in cases:
        rows, _ = _split(conds, regime, ov)
        keys = _keys(rows, regime, ov)
        d0 = decide(conds, regime, ov, register)
        single = {k: any(decide(conds, regime, ov, dict(register, **v)) != d0 for v in variants(k)) for k in keys}
        n += 1
        flagged += any(single.values())
        miss = [(a, b) for a, b in itertools.combinations(keys, 2) if not (single[a] or single[b]) and
                any(decide(conds, regime, ov, dict(register, **va, **vb)) != d0 for va in variants(a) for vb in variants(b))]
        if miss:
            missed_n += 1
            pairs.update('%s + %s' % m for m in miss)
            rd = set(trace(conds, regime, ov, register)['readings'])
            ok = all(PREMISES[a]['cr'] in rd and PREMISES[b]['cr'] in rd for a, b in miss)
            covered += ok
            if len(examples) < 6:
                examples.append(dict(conditions=sorted(ROW_NUMBER[c] for c in conds), overrides=sorted(ROW_NUMBER[o] for o in ov), regime=regime,
                                     decision=d0, pairs=['%s + %s' % m for m in miss], readings_name_both=ok))
    return dict(decisions=n, with_a_single_entry_named=flagged, changed_only_by_a_joint_change=missed_n,
                of_these_found_by_the_readings=covered, pairs=dict(pairs.most_common()), examples=examples)


def two_market_rule(rows):
    """Sources lost when a pipeline serving both markets applies the most restrictive decision of two regimes: allowed,
    with or without conditions, under one regime but held or excluded under the other."""
    out = collections.OrderedDict()
    for s, samp in (('EU sample', ('de', 'fr')), ('KZ sample', ('kz',))):
        xs = [r for r in rows if r['c'] in samp]
        for a, b in (('EU', 'KZF'), ('EU', 'KZL')):
            pairs = [(decide(conditions(r), a), decide(conditions(r), b)) for r in xs]
            out['%s: %s and %s' % (s, a, b)] = collections.OrderedDict([
                ('n', len(xs)),
                ('allowed only under %s' % a, sum(1 for x, y in pairs if RANK[x] <= RANK[AC] < RANK[y])),
                ('allowed only under %s' % b, sum(1 for x, y in pairs if RANK[y] <= RANK[AC] < RANK[x]))])
    return out


SETTINGS = collections.OrderedDict([
    ('working register', dict(register=WORKING_REGISTER)),
    ('no register: the coded law alone', dict(register={})),
    ('open premises settled against use (CR4a, CR4d/other)', dict(register=dict(WORKING_REGISTER, **{'CR4a': 'base', 'CR4d/other': 'base'}))),
    ('open premises settled in favour of use (CR4a, CR4d/other)', dict(register=dict(WORKING_REGISTER, **{'CR4a': 'alt', 'CR4d/other': 'alt'}))),
    ('blanket disallows treated as crawl control (CR4d/blanket)', dict(register=dict(WORKING_REGISTER, **{'CR4d/blanket': 'alt'}))),
    ('signals count only where the rightholders set them (CR12)', dict(register=dict(WORKING_REGISTER, CR12='alt'))),
    ('terms reviewed before collection (CR4a/terms)', dict(register=dict(WORKING_REGISTER, **{'CR4a/terms': 'base'}))),
    ('French origins under French law (R122-28 CPI)', dict(register=WORKING_REGISTER, french=True)),
    ('personal data at every origin, filtering suffices (CR11)', dict(register=WORKING_REGISTER, personal=True)),
    ('personal data at every origin, strict reading of PDL Art. 7(11) (CR11)', dict(register=dict(WORKING_REGISTER, CR11='base'), personal=True)),
    ('extended list of AI user agents', dict(register=WORKING_REGISTER, agents='extended')),
])


def main(rows_file, out):
    verification = verify()
    scen = run_scenario_tests()
    rows_all = json.load(open(rows_file))
    rows = [r for r in rows_all if r['robots_t2'] in ('text', 'none')]
    exercised = collections.Counter()
    for r in rows:
        exercised.update(set(conditions(r)))
    mismatch = back_to_back(rows)
    ex_rows = sorted(TABLE[k]['n'] for k in exercised)
    tests = dict(origins=len(rows), decisions=3 * len(rows), mismatches=mismatch, rows_exercised=ex_rows,
                 rows_exercised_by_pilot_or_scenarios=sorted(set(ex_rows) | set(scen['rows_exercised'])))
    mutation = mutation_analysis(rows)

    samples = collections.OrderedDict([('EU sample', ('de', 'fr')), ('KZ sample', ('kz',))])

    def tally(regime, sample, register=WORKING_REGISTER, agents='core', personal=False, french=False):
        reg_of = lambda r: dict(register, **FRENCH_LAW) if french and regime == 'EU' and r['c'] == 'fr' else register
        out_ = collections.Counter(decide(conditions(r, True, agents, personal=personal), regime, (), reg_of(r)) for r in rows if r['c'] in sample)
        return {k: out_.get(k, 0) for k in (AB, AC, HOLD, EX) if k != AB or out_.get(AB)}

    sens = collections.OrderedDict()
    for label, kw in SETTINGS.items():
        sens[label] = {s: {reg: tally(reg, samp, **kw) for reg in REGIMES} for s, samp in samples.items()}

    # change impact: (a) decisions that change when one register entry is reversed; (b) records that name each reading.
    # Every combination of sample and regime is counted: a ruling on an EU premise also changes the decisions of the
    # Kazakh sample under EU law, for a pipeline that serves the EU market with Kazakh sources.
    PAIRS = [('EU sample, EU law', 'EU', 'EU sample'), ('KZ sample, KZ functional', 'KZF', 'KZ sample'), ('KZ sample, KZ literal', 'KZL', 'KZ sample'),
             ('EU sample, KZ functional', 'KZF', 'EU sample'), ('EU sample, KZ literal', 'KZL', 'EU sample'), ('KZ sample, EU law', 'EU', 'KZ sample')]

    def changed(register, regime, sample, personal=False):
        return sum(1 for r in rows if r['c'] in sample and
                   decide(conditions(r, personal=personal), regime, (), register) != decide(conditions(r, personal=personal), regime))

    def by_pair(register, personal=False):
        return collections.OrderedDict((lab, changed(register, reg, samples[s], personal)) for lab, reg, s in PAIRS)
    flips = collections.OrderedDict()
    for k in PREMISES:
        if k in WORKING_REGISTER:
            reg = dict(WORKING_REGISTER)
            reg[k] = 'alt' if WORKING_REGISTER[k] == 'base' else 'base'
            flips['%s reversed' % k] = by_pair(reg)
        else:
            for v in ('base', 'alt'):
                flips['%s settled: %s' % (k, v)] = by_pair(dict(WORKING_REGISTER, **{k: v}))
    flips['CR11 reversed, personal data at every origin'] = by_pair(dict(WORKING_REGISTER, CR11='base'), personal=True)

    def names(x, regime, sample):
        return sum(1 for r in rows if r['c'] in sample and x in trace(conditions(r), regime)['readings'])
    query = collections.OrderedDict()
    for x in READINGS:
        query[x] = collections.OrderedDict((lab, names(x, reg, samples[s])) for lab, reg, s in PAIRS)
    # (c) records that name a register entry as relied on, or an unsettled premise as open: the query that a ruling would run
    def listed(k, field, regime, sample):
        return sum(1 for r in rows if r['c'] in sample and k in trace(conditions(r), regime)[field])
    query_register = collections.OrderedDict()
    for k in PREMISES:
        field = 'register' if k in WORKING_REGISTER else 'open'
        query_register[k] = dict(field=field, **{lab: listed(k, field, reg, samples[s]) for lab, reg, s in PAIRS})
    # a query on the register entries and open premises returns exactly the decisions that change when one entry is reversed
    # or one open premise is settled (for open premises: settled either way, whichever changes more decisions)
    def flipped(k):
        if k in WORKING_REGISTER:
            return flips['%s reversed' % k]
        a, b = flips['%s settled: base' % k], flips['%s settled: alt' % k]
        return {lab: max(a[lab], b[lab]) for lab in a}
    query_matches_reversal = all(all(query_register[k][lab] == flipped(k)[lab] for lab in flipped(k)) for k in PREMISES)
    # (d) joint changes: decisions that change only when two entries or premises change together (missed by a query on
    # single entries), on the pilot, on the scenario tests and on every feasible combination of conditions and overrides
    scen_cases = [(tt['conds'], reg, tuple(tt['ov'])) for tt in SCENARIO_TESTS for reg in tt['expect']]
    all_cases = [(sorted(c), reg, tuple(sorted(o))) for c in _subsets(CONDITIONS) for o in _subsets(list(OVERRIDES)) if feasible(c, o) for reg in REGIMES]
    joint = collections.OrderedDict([('pilot', joint_changes([(conditions(r), reg, ()) for r in rows for reg in REGIMES])),
                                     ('scenario tests', joint_changes(scen_cases)),
                                     ('all feasible combinations', joint_changes(all_cases))])
    impact = dict(reversals=flips, records_naming=query, records_listing_register_entry=query_register,
                  query_matches_reversal=query_matches_reversal, joint_changes=joint, two_market_rule=two_market_rule(rows),
                  cr4c_columns={s: sum(1 for r in rows if r['c'] in samp and decide(conditions(r), 'KZF') != decide(conditions(r), 'KZL')) for s, samp in samples.items()})
    n = {s: sum(1 for r in rows if r['c'] in samp) for s, samp in samples.items()}

    # decision record of every pilot origin (Table S5), and decisions at both snapshots (staleness analysis)
    # structured decision records of the pilot, checked against the published schema (decision_record.schema.json)
    import os
    schema_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decision_record.schema.json')
    structured = [record(r['origin'], r['cap_t2'], conditions(r), reg) for r in rows for reg in REGIMES]
    schema = json.load(open(schema_file))
    schema_errors = [e for x in structured for e in validate(json.loads(json.dumps(x)), schema)]
    records = collections.OrderedDict()
    for r in rows:
        records[r['origin']] = {reg: trace_text(trace(conditions(r), reg)) for reg in REGIMES}
    both = [r for r in rows_all if r['changed'] is not None]
    agents = ['GPTBot', 'ClaudeBot', 'CCBot', 'Google-Extended', 'Applebot-Extended', 'Meta-ExternalAgent', 'Bytespider']
    snapshots = []
    for r in both:
        e = dict(origin=r['origin'], c=r['c'], gap_days=r['gap_days'], changed=r['changed'], class1_t1=bool(r['core_disallowed_t1']))
        for reg in REGIMES:
            e['unnamed_' + reg] = [decide(conditions(r, t='t1', robots_only=True), reg), decide(conditions(r, t='t2', robots_only=True), reg)]
        e['named_changed_EU'] = [a for a in agents if decide(conditions_for_agent(r, a, 't1'), 'EU') != decide(conditions_for_agent(r, a, 't2'), 'EU')]
        snapshots.append(e)
    example = {}
    for o in ('https://kaztag.kz',):
        r = [x for x in rows_all if x['origin'] == o][0]
        example[o] = {t: {reg: trace(conditions(r, t=t), reg) for reg in REGIMES} for t in ('t1', 't2')}
        example[o]['law alone'] = {t: {reg: decide(conditions(r, t=t), reg, (), {}) for reg in REGIMES} for t in ('t1', 't2')}
        example[o]['ClaudeBot'] = {t: {reg: trace(conditions_for_agent(r, 'ClaudeBot', t, robots_only=False), reg) for reg in REGIMES} for t in ('t1', 't2')}
    res = dict(verification=verification, scenario_tests=scen, tests=tests, mutation=mutation, n=n, sensitivity=sens, change_impact=impact,
               records=records, records_structured=structured, records_schema_check=dict(records=len(structured), errors=schema_errors),
               snapshots=snapshots, worked_example=example,
               working_register=collections.OrderedDict((k, dict(cr=PREMISES[k]['cr'], reading=v, adopted=PREMISES[k][v], policy=REGISTER_NOTES[k],
                                                                kind=REGISTER_KIND[k][0], review_when=REGISTER_KIND[k][1]))
                                                         for k, v in WORKING_REGISTER.items()),
               unsettled=collections.OrderedDict((k, dict(cr=PREMISES[k]['cr'], base=PREMISES[k]['base'], alt=PREMISES[k]['alt']))
                                                 for k in PREMISES if k not in WORKING_REGISTER))
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    return res


if __name__ == '__main__':
    res = main(sys.argv[1] if len(sys.argv) > 1 else 'pilot_rows.json', sys.argv[2] if len(sys.argv) > 2 else 'decision_model_results.json')
    v, s, t, m = res['verification'], res['scenario_tests'], res['tests'], res['mutation']
    print(json.dumps(dict(verification={k: v[k] for k in ('problems', 'exhaustive', 'unsettled_in_working_register')},
                          scenario_failures=s['failures'], components_tested=s['components_tested'],
                          pilot=dict(origins=t['origins'], decisions=t['decisions'], mismatches=t['mismatches'], rows_exercised=t['rows_exercised']),
                          mutation={k: m[k] for k in m if k != 'detail'},
                          sensitivity=res['sensitivity'], change_impact=res['change_impact']), indent=1, ensure_ascii=False))
