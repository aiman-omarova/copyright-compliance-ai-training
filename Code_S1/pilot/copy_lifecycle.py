# -*- coding: utf-8 -*-
"""Copy-lifecycle model of a training-data pipeline (Sections 4.3, 4.5 and 4.6 and Table 9 of the article).

Usage: python3 copy_lifecycle.py [out.json]

A copy of a work moves through states (at the source; acquired; derived; in a training run; retained after the run;
in the model's parameters; in an output; shared with another organisation; deleted). Each transition is an act whose
legal requirement differs between EU law (Art. 4 or Art. 3 of the DSM Directive) and the three readings of Art. 23(4)
of the Kazakh AI Law (Reading A: every training-related copy is exempt; B: no copy is; C: only the copies that a training
run requires). Requirement codes:
  G  permitted on the statutory basis, provided that the conditions of the collection gate hold when the act is done
     (lawful access where required, no valid reservation or prohibition: Table 8);
  L  licence or other authorisation needed;
  C  contested: the requirement depends on the reading named;
  -  not an act of exploitation (no copy of protected expression is made).
A copy is 'required by a run' when it is made for that run and deleted when the run, including its evaluation, ends;
multi-epoch training within one run reuses such copies, whereas a tokenised corpus kept between runs or experiments is
retained. The script derives, for an EU-calibrated set-up (the transitions that Art. 4 permits), the transitions that need a
licence in Kazakhstan under each reading (proposition P1), and tests the model against the retention components of the
scenarios (Table S3b: S4-c3, S7-c2, S12-c2).
"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

STATES = ['source', 'acquired', 'derived', 'run', 'retained', 'model', 'output', 'shared', 'deleted']
COLUMNS = ['EU Art. 4', 'EU Art. 3', 'KZ Reading A', 'KZ Reading B', 'KZ Reading C']

# transition: (from, to, act, requirement per column, premise)
T = collections.OrderedDict([
    ('collect', dict(frm='source', to='acquired', act='Download or scan the work for training (collection gate, Table 8)',
        req={'EU Art. 4': 'G', 'EU Art. 3': 'G', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'G'},
        premise='DSM Arts. 3(1), 4(1) (N); AIL Art. 23(4)-(5) (I; CR1)')),
    ('derive', dict(frm='acquired', to='derived', act='Clean, deduplicate and tokenise for a run (derived copies, shards)',
        req={'EU Art. 4': 'G', 'EU Art. 3': 'G', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'G'},
        premise='Reproductions for TDM, DSM Arts. 3(1), 4(1) (N), on the premise of CR3 (I); AIL Art. 23(4) (I; CR1)')),
    ('train', dict(frm='derived', to='run', act='Load the copies into a training run (batches, caches, checkpoints)',
        req={'EU Art. 4': 'G', 'EU Art. 3': 'G', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'G'},
        premise='DSM Arts. 3-4 (I; CR3); AIL Art. 23(4)-(5) (I; CR1)')),
    ('retain', dict(frm='run', to='retained', act='Keep the corpus after the run for later runs or experiments',
        req={'EU Art. 4': 'G', 'EU Art. 3': 'G', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'L'},
        premise='EU: as long as necessary for TDM, Art. 4(2), or for research with appropriate security, Art. 3(2) (N); KZ: CR1 (I)')),
    ('retain_verify', dict(frm='run', to='retained', act='Keep the corpus to verify research results',
        req={'EU Art. 4': 'L', 'EU Art. 3': 'G', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'L'},
        premise='EU: Art. 3(2) covers verification of results (N); Art. 4(2) is limited to the purposes of TDM (I); KZ: CR1 (I)')),
    ('reuse', dict(frm='retained', to='run', act='Use retained copies in a later run after a reservation or prohibition was set',
        req={'EU Art. 4': 'C:CR10', 'EU Art. 3': 'G', 'KZ Reading A': 'C:CR10', 'KZ Reading B': 'L', 'KZ Reading C': 'L'},
        premise='EU: whether a later reservation ends reliance on Art. 4 for copies made before it (I; CR10); Art. 3 is reservation-proof (N); KZ: Art. 23(5) assessed at each use (I; CR10) and CR1 (I)')),
    ('memorise', dict(frm='run', to='model', act='Model parameters memorise works (reproducible in outputs)',
        req={'EU Art. 4': 'C:CR3', 'EU Art. 3': 'C:CR3', 'KZ Reading A': 'G', 'KZ Reading B': 'L', 'KZ Reading C': 'L'},
        premise='EU: memorisation as reproduction outside TDM (I; CR3); KZ: Reading A extends to memorised content, Readings B and C do not (I; CR1)')),
    ('output', dict(frm='model', to='output', act='An output reproduces a work',
        req={c: 'L' for c in COLUMNS},
        premise='Not a training act in either order: reproduction or communication needs authorisation or another exception (I)')),
    ('share', dict(frm='retained', to='shared', act='Share or transfer the corpus to another organisation',
        req={c: 'L' for c in COLUMNS},
        premise='The TDM exceptions and the training permission cover reproduction for one’s own TDM or training, not distribution (I); KZ data libraries: manufacturer attribution, AIL Art. 27(5) (N; CR2)')),
    ('delete', dict(frm='retained', to='deleted', act='Delete copies whose purpose has ended',
        req={c: '-' for c in COLUMNS},
        # deletion is not an act of exploitation; 'duty' states when it is required (Table 9 of the article)
        duty={'EU Art. 4': 'required once TDM no longer needs the copies (DE, FR: duty)', 'EU Art. 3': 'not required',
              'KZ Reading A': 'not required', 'KZ Reading B': 'not required by the permission (every copy needs a licence; unlicensed copies infringe, CL Art. 49)',
              'KZ Reading C': 'alternative to licensing the retained corpus'},
        premise='EU: retention limited to what TDM requires, Art. 4(2) (N); DE: duty to delete, UrhG § 44b(2) (N); FR: destruction (N)')),
])

# An EU-calibrated set-up: the acts that a pipeline relying on Art. 4 performs (it keeps the corpus for later runs,
# as Art. 4(2) allows, and re-checks reservations before each run)
EU_SETUP = ['collect', 'derive', 'train', 'retain', 'memorise', 'delete']


def requirement(t, col):
    return T[t]['req'][col]


def p1_gaps():
    """Acts of the EU-calibrated set-up that need a licence or are contested in Kazakhstan under each reading:
    'kz_specific' where Art. 4 gives a statutory basis, 'shared' where the act is contested under EU law as well."""
    out = collections.OrderedDict()
    for col in ('KZ Reading A', 'KZ Reading B', 'KZ Reading C'):
        rows = [dict(transition=t, act=T[t]['act'], eu=requirement(t, 'EU Art. 4'), kz=requirement(t, col))
                for t in EU_SETUP if requirement(t, col) == 'L' or requirement(t, col).startswith('C:')]
        out[col] = dict(kz_specific=[r for r in rows if r['eu'] == 'G'], shared=[r for r in rows if r['eu'] != 'G'])
    return out


# Tests against the retention components of the scenarios (Table S3b). Expected: KZ outcome C(i) on CR1 means that the
# requirement differs between the three readings; an EU outcome D in favour of retention means G, D against it means L.
TESTS = [
    dict(id='S4-c3', transition='retain_verify', expect={'EU Art. 3': 'G'}, kz_differs=True,
         note='EU: Art. 3 permits secure retention for verification if the institute is a research organisation (CR5); otherwise Art. 4(2) does not'),
    dict(id='S7-c2', transition='reuse', expect={'EU Art. 4': 'C:CR10'}, kz_differs=True),
    dict(id='S12-c2', transition='retain', expect={}, kz_differs=True, gate=(['printed'], 'EU', 'EXCLUDE'),
         note='EU: the collection gate excludes the reserved work (Table 8, row 12), so the scans have no statutory basis and need authorisation'),
]


def run_tests():
    res = []
    for t in TESTS:
        f = []
        for col, exp in t['expect'].items():
            if requirement(t['transition'], col) != exp:
                f.append('%s: %s, expected %s' % (col, requirement(t['transition'], col), exp))
        if t.get('gate'):
            import decision_model as DM          # the statutory basis (G) presupposes that the collection gate allows the source
            conds, reg, exp = t['gate']
            if DM.decide(conds, reg) != exp:
                f.append('collection gate: %s, expected %s' % (DM.decide(conds, reg), exp))
        kz = {requirement(t['transition'], c) for c in ('KZ Reading A', 'KZ Reading B', 'KZ Reading C')}
        if t.get('kz_differs') and len(kz) < 2:
            f.append('Kazakh requirement does not differ between the readings')
        res.append(dict(id=t['id'], transition=t['transition'], requirements={c: requirement(t['transition'], c) for c in COLUMNS}, failures=f, note=t.get('note', '')))
    return res


def check():
    problems = []
    for k, t in T.items():
        if t['frm'] not in STATES or t['to'] not in STATES:
            problems.append('%s: unknown state' % k)
        if 'duty' in t and set(t['duty']) != set(COLUMNS):
            problems.append('%s: duty not stated for every column' % k)
        for c in COLUMNS:
            v = t['req'][c]
            if not (v in ('G', 'L', '-') or v.startswith('C:CR')):
                problems.append('%s/%s: code %r' % (k, c, v))
    # Reading B is never less demanding than Reading C, nor C than A (licence > contested > statutory basis)
    rank = lambda v: {'-': 0, 'G': 1}.get(v, 2 if v.startswith('C:') else 3)
    for k, t in T.items():
        a, b, c = (rank(t['req'][x]) for x in ('KZ Reading A', 'KZ Reading B', 'KZ Reading C'))
        if not (a <= c <= b):
            problems.append('%s: readings not ordered A <= C <= B' % k)
    return problems


def main(out):
    res = dict(states=STATES, columns=COLUMNS,
               transitions=collections.OrderedDict((k, dict(frm=t['frm'], to=t['to'], act=t['act'], req=t['req'], premise=t['premise'], **({'duty': t['duty']} if 'duty' in t else {})))
                                                   for k, t in T.items()),
               problems=check(), eu_setup=EU_SETUP, p1_gaps=p1_gaps(), tests=run_tests())
    res['test_failures'] = sum(len(t['failures']) for t in res['tests'])
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    return res


if __name__ == '__main__':
    r = main(sys.argv[1] if len(sys.argv) > 1 else 'copy_lifecycle_results.json')
    print(json.dumps(dict(problems=r['problems'], test_failures=r['test_failures'],
                          p1_gaps={k: {kk: [g['transition'] for g in vv] for kk, vv in v.items()} for k, v in r['p1_gaps'].items()}), indent=1))
