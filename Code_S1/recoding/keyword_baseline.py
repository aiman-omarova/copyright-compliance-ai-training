# -*- coding: utf-8 -*-
"""Keyword baseline for the statement classes (Section 3.4 of the article): how much of the agreement between the original
classes and the re-codings could be reached from cues in the wording of the statements alone.

Usage: python3 keyword_baseline.py statements.json key_classes.json [coder_A.json coder_B.json] [out.json]
The rule was written after the re-codings were known, and is deliberately simple: V if the provisions name a voluntary instrument or technical
protocol; G if the statement refers to the boundary of the coded corpus; I if it contains a hedging or
interpretive cue; N otherwise. Standard library only.
"""
import json, re, sys

V_CUES = re.compile(r'Code of Practice|RFC \d+|TDMRep|Content-Usage|Content-Signal|ISO/IEC|C2PA|CAWG|protocol', re.I)
G_CUES = re.compile(r'corpus|not coded|uncoded', re.I)          # G marks the boundary of the coded corpus (absences are N under Rule A)
I_CUES = re.compile(r'\b(disputed|contested|unsettled|open|unclear|doubtful|arguabl\w*|likely|probabl\w*|should|may|might|could|whether|'
                    r'read(?:ing|s)?|interpret\w*|literal|functional|teleolog\w*|appears?|seems?|suggests?|presumably|on balance|'
                    r'depends?|turns? on|in practice|to the extent|it is not clear)\b', re.I)


def classify(s):
    if V_CUES.search(s['provisions'] or '') or V_CUES.search(s['statement'][:60]):
        return 'V'
    if G_CUES.search(s['statement']):
        return 'G'
    if I_CUES.search(s['statement']):
        return 'I'
    return 'N'


def main(st_file, key_file, coders=(), out=None):
    st = json.load(open(st_file, encoding='utf-8'))
    key = json.load(open(key_file, encoding='utf-8'))
    key = key.get('statements', key)
    pred = {s['id']: classify(s) for s in st}
    n = len(pred)
    res = dict(n=n, rule_agreement_with_original=sum(pred[i] == key[i] for i in pred) / n,
               always_N=sum(key[i] == 'N' for i in pred) / n,
               confusion={'%s->%s' % (key[i], pred[i]): 0 for i in pred})
    for i in pred:
        res['confusion']['%s->%s' % (key[i], pred[i])] += 1
    for c in coders:
        cc = json.load(open(c, encoding='utf-8'))['statements']
        res['rule_agreement_with_' + c.split('/')[-1].split('.')[0]] = sum(pred[i] == cc[i] for i in pred) / n
    if out:
        json.dump(res, open(out, 'w'), indent=1)
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    out = a.pop() if a and a[-1].endswith('.json') and len(a) in (3, 5) else None
    print(json.dumps(main(a[0], a[1], a[2:4], out), indent=1))
