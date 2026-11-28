# -*- coding: utf-8 -*-
"""Export the decision table of the collection and training gates (Table 8; decision_model.py) in the XML format of the
Decision Model and Notation standard (DMN 1.3, OMG), and check the export.

The export holds one decision table with the regime (EU, KZF, KZL), the 14 condition rows, the three override rows and
the evidence recorded for the source on CR12 (yes, no or unknown; EVIDENCE of decision_model.py) as inputs, and the gate
decision as output. Each condition row gives one rule per regime: the row applies (true), no
override that sets it aside under that regime applies (false), and the output is the cell under the register; where
the cell depends on the evidence, the rule is split by its value. The basis
gives one rule per regime and per combination of the overrides that supply a basis under that regime, with the least
restrictive basis as output (the statutory permission of row 18 where no override applies). Under the PRIORITY hit
policy, with the output values listed from EXCLUDE to ALLOW WITH BASIS, the table returns the most restrictive output of
the matching rules, which is equation (1) of the article: d = max({T(c, r, rho) : c in C minus S(O, r)} union {B(O, r, rho)}).
A FIRST variant lists the same rules from the most to the least restrictive output, for engines without PRIORITY.
Row 19 (re-check) is a trigger, not a decision, and is not exported.

A register is fixed when the file is written: cells resting on premises the register leaves open take the common
decision of their readings (ALLOW CONDITIONALLY where every reading allows use, HOLD otherwise), as in decision_model.py.
Changing a register entry therefore means writing the file again.

The check reads only the exported XML (rules, unary tests "-", true, false and string literals, the hit policy and the
priority order of the output values) and evaluates it for all 2^14 combinations of conditions, 2^3 combinations of
overrides, three regimes and three values of the evidence (1,179,648 cases), against decide() of decision_model.py. It is
an evaluator written by the same authors, not a third-party DMN engine.

Usage: python3 export_dmn.py [outdir]
Writes gate_working_register.dmn and gate_coded_law_alone.dmn (PRIORITY) and prints the result of the check as JSON.
"""
import itertools, json, os, sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decision_model as M

NS = 'https://www.omg.org/spec/DMN/20191111/MODEL/'
ORDER = [M.EX, M.HOLD, M.AC, M.AB]               # output priority, most restrictive first
COND_VAR = {k: 'c%02d' % M.TABLE[k]['n'] for k in M.CONDITIONS}
OVR_VAR = {k: 'o%02d' % M.OVERRIDES[k]['n'] for k in M.OVERRIDES}
EV_VAR = {k: 'e_' + k.lower() for k in M.EVIDENCE}
EV_VALUES = ('yes', 'no', 'unknown')
lit = lambda s: '"%s"' % s


def _ev(value_by_key):
    """{'CR12': 'unknown'} -> evidence argument of decision_model.decide()."""
    return {k: v for k, v in value_by_key.items() if v != 'unknown'}


def _rules(register):
    """(regime, {variable: unary test}, output, annotation) for every rule."""
    rules = []
    for r in M.REGIMES:
        for k in M.CONDITIONS:
            row = M.TABLE[k]
            tests = {'regime': lit(r), COND_VAR[k]: 'true'}
            for o, ov in M.OVERRIDES.items():
                if r in ov['regimes'] and k in ov['regimes'][r]['removes']:
                    tests[OVR_VAR[o]] = 'false'
            crs = ', '.join(row['cells'][r]['crs'])
            note = 'Row %d%s' % (row['n'], ' (%s)' % crs if crs else '')
            evk = [e for e in M.EVIDENCE if e in row['cells'][r]['alt']]
            outs = {vals: M._cell_under(k, r, register, _ev(dict(zip(evk, vals)))) for vals in itertools.product(EV_VALUES, repeat=len(evk))}
            if len(set(outs.values())) == 1:
                rules.append((r, tests, outs[next(iter(outs))], note))
            else:
                for vals, out in outs.items():
                    t2 = dict(tests, **{EV_VAR[e]: lit(v) for e, v in zip(evk, vals)})
                    rules.append((r, t2, out, note + '; evidence ' + ', '.join('%s %s' % ev for ev in zip(evk, vals))))
        basis = [o for o in M.OVERRIDES if r in M.OVERRIDES[o]['regimes']]
        for present in itertools.product((False, True), repeat=len(basis)):
            on = tuple(o for o, p in zip(basis, present) if p)
            tests = {'regime': lit(r)}
            tests.update({OVR_VAR[o]: ('true' if p else 'false') for o, p in zip(basis, present)})
            note = 'Basis: ' + (', '.join('row %d' % M.OVERRIDES[o]['n'] for o in on) + ' or row 18' if on else 'row 18 (statutory permission)')
            rules.append((r, tests, M.decide([], r, on, register), note))
    return rules


def write(path, register, name, hit_policy='PRIORITY'):
    ET.register_namespace('', NS)
    q = lambda t: '{%s}%s' % (NS, t)
    defs = ET.Element(q('definitions'), {'id': 'rcm_gate', 'name': 'Rights-to-Controls Matrix: collection and training gate (%s)' % name,
                                         'namespace': 'urn:rights-to-controls-matrix:gate'})
    variables = [('regime', 'string', 'Legal regime: EU law; Kazakh law, functional (KZF) or literal (KZL) reading of the Rules')]
    variables += [(COND_VAR[k], 'boolean', '%d. %s' % (M.TABLE[k]['n'], M.TABLE[k]['cond'])) for k in M.CONDITIONS]
    variables += [(OVR_VAR[o], 'boolean', '%d. %s' % (M.OVERRIDES[o]['n'], M.OVERRIDES[o]['cond'])) for o in M.OVERRIDES]
    variables += [(EV_VAR[e], 'string', 'Evidence recorded for the source on %s: %s (yes, no or unknown)' % (e, M.EVIDENCE[e]['question'])) for e in M.EVIDENCE]
    for v, t, label in variables:
        d = ET.SubElement(defs, q('inputData'), {'id': 'in_' + v, 'name': v, 'label': label})
        ET.SubElement(d, q('variable'), {'id': 'var_in_' + v, 'name': v, 'typeRef': t})
    dec = ET.SubElement(defs, q('decision'), {'id': 'gate', 'name': 'gate decision'})
    ET.SubElement(dec, q('description')).text = ('Gate decision under the %s (Table 8 of the article). Row 19 (re-check) is a trigger and is not exported. '
                                                 'Generated by export_dmn.py from decision_model.py.' % name)
    ET.SubElement(dec, q('variable'), {'id': 'var_gate', 'name': 'gate decision', 'typeRef': 'string'})
    for v, _, _ in variables:
        ir = ET.SubElement(dec, q('informationRequirement'), {'id': 'ir_' + v})
        ET.SubElement(ir, q('requiredInput'), {'href': '#in_' + v})
    dt = ET.SubElement(dec, q('decisionTable'), {'id': 'gate_table', 'hitPolicy': hit_policy})
    for v, t, label in variables:
        i = ET.SubElement(dt, q('input'), {'id': 'col_' + v, 'label': label})
        ie = ET.SubElement(i, q('inputExpression'), {'id': 'expr_' + v, 'typeRef': t})
        ET.SubElement(ie, q('text')).text = v
        if v == 'regime':
            ET.SubElement(ET.SubElement(i, q('inputValues'), {'id': 'values_regime'}), q('text')).text = ','.join(lit(r) for r in M.REGIMES)
        if v in EV_VAR.values():
            ET.SubElement(ET.SubElement(i, q('inputValues'), {'id': 'values_' + v}), q('text')).text = ','.join(lit(x) for x in EV_VALUES)
    out = ET.SubElement(dt, q('output'), {'id': 'col_decision', 'name': 'gate decision', 'typeRef': 'string'})
    ET.SubElement(ET.SubElement(out, q('outputValues'), {'id': 'values_decision'}), q('text')).text = ','.join(lit(d) for d in ORDER)
    ET.SubElement(dt, q('annotation'), {'name': 'Row of Table 8 and conflicting readings'})
    rules = _rules(register)
    if hit_policy == 'FIRST':
        rules = sorted(rules, key=lambda x: ORDER.index(x[2]))       # stable: the order of the rows is kept within an output
    for n, (r, tests, output, note) in enumerate(rules, 1):
        rule = ET.SubElement(dt, q('rule'), {'id': 'rule_%d' % n})
        for v, _, _ in variables:
            ET.SubElement(ET.SubElement(rule, q('inputEntry'), {'id': 'rule_%d_%s' % (n, v)}), q('text')).text = tests.get(v, '-')
        ET.SubElement(ET.SubElement(rule, q('outputEntry'), {'id': 'rule_%d_out' % n}), q('text')).text = lit(output)
        ET.SubElement(ET.SubElement(rule, q('annotationEntry')), q('text')).text = note
    ET.indent(defs, space='  ')
    ET.ElementTree(defs).write(path, encoding='UTF-8', xml_declaration=True)
    return len(rules)


# ----------------------------------------------------------------------------- independent evaluator of the XML
def load(path):
    """Parse an exported file: hit policy, priority order, input names and the rules as unary tests."""
    q = lambda t: '{%s}%s' % (NS, t)
    dt = ET.parse(path).getroot().find('.//' + q('decisionTable'))
    names = [i.find(q('inputExpression')).find(q('text')).text for i in dt.findall(q('input'))]
    order = [s.strip().strip('"') for s in dt.find(q('output')).find(q('outputValues')).find(q('text')).text.split(',')]
    rules = []
    for rule in dt.findall(q('rule')):
        entries = [e.find(q('text')).text.strip() for e in rule.findall(q('inputEntry'))]
        assert len(entries) == len(names)
        out = rule.find(q('outputEntry')).find(q('text')).text.strip()
        assert out.startswith('"') and out.endswith('"')
        tests = []
        for v, t in zip(names, entries):
            if t == '-':
                continue
            if t in ('true', 'false'):
                tests.append((v, t == 'true'))
            elif t.startswith('"') and t.endswith('"'):
                tests.append((v, t[1:-1]))
            else:
                raise ValueError('unsupported unary test %r' % t)
        rules.append((tuple(tests), out[1:-1]))
    return dt.get('hitPolicy'), order, names, rules


def evaluate(model, case):
    hit, order, names, rules = model
    outs = []
    for tests, out in rules:
        for v, val in tests:
            if case[v] != val:
                break
        else:
            outs.append(out)
            if hit == 'FIRST':
                break
    if not outs:
        return None
    if hit == 'FIRST':
        return outs[0]
    assert hit == 'PRIORITY'
    return min(outs, key=order.index)


def check(paths, register):
    """Evaluate the exported files (e.g. the PRIORITY file and its FIRST variant) on every case against the model."""
    models = [load(p) for p in paths]
    n = 0
    mismatches = [0] * len(models)
    examples = [[] for _ in models]
    conds, ovs = list(M.CONDITIONS), list(M.OVERRIDES)
    for r in M.REGIMES:
        for cmask in range(2 ** len(conds)):
            on_c = [c for i, c in enumerate(conds) if cmask >> i & 1]
            for omask in range(2 ** len(ovs)):
                on_o = tuple(o for i, o in enumerate(ovs) if omask >> i & 1)
                base_case = {'regime': r}
                base_case.update({COND_VAR[c]: bool(cmask >> i & 1) for i, c in enumerate(conds)})
                base_case.update({OVR_VAR[o]: bool(omask >> i & 1) for i, o in enumerate(ovs)})
                for vals in itertools.product(EV_VALUES, repeat=len(EV_VAR)):
                    ev = dict(zip(EV_VAR, vals))
                    case = dict(base_case, **{EV_VAR[e]: x for e, x in ev.items()})
                    want = M.decide(on_c, r, on_o, register, _ev(ev))
                    n += 1
                    for j, model in enumerate(models):
                        got = evaluate(model, case)
                        if got != want:
                            mismatches[j] += 1
                            if len(examples[j]) < 5:
                                examples[j].append(dict(regime=r, conditions=on_c, overrides=list(on_o), evidence=ev, dmn=got, model=want))
    return [dict(cases=n, mismatches=mismatches[j], examples=examples[j], hit_policy=models[j][0], rules=len(models[j][3])) for j in range(len(models))]


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else '.'
    res = {}
    for fname, register, name in (('gate_working_register.dmn', M.WORKING_REGISTER, 'working register'),
                                  ('gate_coded_law_alone.dmn', {}, 'coded law alone (no register)')):
        p = os.path.join(outdir, fname)
        write(p, register, name)
        tmp = p + '.first.tmp'
        write(tmp, register, name, hit_policy='FIRST')
        res[fname], res[fname + ' (FIRST variant)'] = check([p, tmp], register)
        os.remove(tmp)
    print(json.dumps(res, indent=1))
    sys.exit(1 if any(v['mismatches'] for v in res.values()) else 0)
