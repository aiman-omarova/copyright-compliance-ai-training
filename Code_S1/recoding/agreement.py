# -*- coding: utf-8 -*-
"""Rule-reproducibility check (revision 2): agreement of two re-coders with the original coding.

Usage: python agreement.py <key_classes.json> <key_components.json> <coder_A.json> <coder_B.json> <out_stats.json> [<key label>]
The key label (default "original") names the reference coding in the printed report, e.g. "final" when the keys
come from template_to_json.py. Prints percent agreement, Cohen's kappa and Gwet's AC1 (with bootstrap 95% CIs) for statement classes and component
outcomes, for each re-coder against the original coding and between the re-coders, and lists disagreements.
"""
import json, random, sys, collections

KC, KO, FA, FB, OUT = sys.argv[1:6]
KEYLAB = sys.argv[6] if len(sys.argv) > 6 else 'original'
key_c = json.load(open(KC))
key_o = {k: v['outcome'] for k, v in json.load(open(KO)).items()}
key_of = {k: v.get('cond', '—') for k, v in json.load(open(KO)).items()}
A = json.load(open(FA))
B = json.load(open(FB))
ac, bc = A['statements'], B['statements']
ao = {k: v['outcome'] for k, v in A['components'].items()}
bo = {k: v['outcome'] for k, v in B['components'].items()}
aof = {k: v.get('cond', '—') for k, v in A['components'].items()}
bof = {k: v.get('cond', '—') for k, v in B['components'].items()}


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    k = (po - pe) / (1 - pe) if pe < 1 else float('nan')
    return po, k


CATS = {'class': ['N', 'I', 'G', 'V'], 'outcome': ['D', 'C', 'U']}


def ac1(pairs, cats):
    """Gwet's AC1 (Gwet 2008): chance agreement from the mean marginal shares over all categories of the scheme."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    cnt = collections.Counter(a for a, _ in pairs) + collections.Counter(b for _, b in pairs)
    pe = sum((cnt[k] / (2 * n)) * (1 - cnt[k] / (2 * n)) for k in cats) / (len(cats) - 1)
    return (po - pe) / (1 - pe)


def boot(pairs, reps=2000, seed=20261027, cats=None):
    rng = random.Random(seed)
    n = len(pairs)
    pos, ks, acs = [], [], []
    for _ in range(reps):
        s = [pairs[rng.randrange(n)] for _ in range(n)]
        po, k = kappa(s)
        pos.append(po)
        if k == k:
            ks.append(k)
        if cats:
            acs.append(ac1(s, cats))
    pos.sort(); ks.sort(); acs.sort()
    q = lambda xs, p: xs[min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))]
    return (q(pos, 0.025), q(pos, 0.975)), (q(ks, 0.025), q(ks, 0.975)), ((q(acs, 0.025), q(acs, 0.975)) if acs else None)


def report(label, keys, x, y, cats):
    pairs = [(x[k], y[k]) for k in keys]
    po, k = kappa(pairs)
    a = ac1(pairs, cats)
    (plo, phi), (klo, khi), (alo, ahi) = boot(pairs, cats=cats)
    print('%-34s n=%3d  agreement %.3f [%.3f, %.3f]  kappa %.3f [%.3f, %.3f]  AC1 %.3f [%.3f, %.3f]' % (label, len(pairs), po, plo, phi, k, klo, khi, a, alo, ahi))
    return dict(n=len(pairs), agree=sum(a_ == b_ for a_, b_ in pairs), po=po, po_ci=[plo, phi], kappa=k, kappa_ci=[klo, khi], ac1=a, ac1_ci=[alo, ahi])


cl_keys = sorted(key_c)
assert set(cl_keys) == set(ac) == set(bc), 'statement IDs differ'
oc_keys = sorted(key_o)
assert set(oc_keys) == set(ao) == set(bo), 'component IDs differ'
stats = {}
stats['class_A'] = report('classes: A vs ' + KEYLAB, cl_keys, key_c, ac, CATS['class'])
stats['class_B'] = report('classes: B vs ' + KEYLAB, cl_keys, key_c, bc, CATS['class'])
stats['class_AB'] = report('classes: A vs B', cl_keys, ac, bc, CATS['class'])
stats['outcome_A'] = report('outcomes: A vs ' + KEYLAB, oc_keys, key_o, ao, CATS['outcome'])
stats['outcome_B'] = report('outcomes: B vs ' + KEYLAB, oc_keys, key_o, bo, CATS['outcome'])
stats['outcome_AB'] = report('outcomes: A vs B', oc_keys, ao, bo, CATS['outcome'])
norm = lambda s: ','.join(sorted(x.strip() for x in (s or '').replace('—', '').split(',') if x.strip()))
fa = [k for k in oc_keys if key_o[k] == 'C' and ao[k] == 'C']
fb = [k for k in oc_keys if key_o[k] == 'C' and bo[k] == 'C']
stats['cond_A'] = dict(n=len(fa), agree=sum(norm(key_of[k]) == norm(aof[k]) for k in fa))
stats['cond_B'] = dict(n=len(fb), agree=sum(norm(key_of[k]) == norm(bof[k]) for k in fb))
print('conditionality flags where both say C: A %d/%d, B %d/%d' % (stats['cond_A']['agree'], stats['cond_A']['n'], stats['cond_B']['agree'], stats['cond_B']['n']))
# five-category outcome scale that separates the source of conditionality: D, C(f), C(i), C(f,i), U
ext = lambda o, c: o if o != 'C' else 'C(%s)' % norm(c)
k5, a5, b5 = ({k: ext(o[k], f[k]) for k in oc_keys} for o, f in ((key_o, key_of), (ao, aof), (bo, bof)))
for lab, x, y in (('outcome5_A', k5, a5), ('outcome5_B', k5, b5), ('outcome5_AB', a5, b5)):
    po5, kap5 = kappa([(x[k], y[k]) for k in oc_keys])
    stats[lab] = dict(n=len(oc_keys), po=po5, kappa=kap5)
print('five-category outcomes (D, C(f), C(i), C(f,i), U): A %.3f (kappa %.3f), B %.3f (kappa %.3f), A-B %.3f (kappa %.3f)' % (
    stats['outcome5_A']['po'], stats['outcome5_A']['kappa'], stats['outcome5_B']['po'], stats['outcome5_B']['kappa'], stats['outcome5_AB']['po'], stats['outcome5_AB']['kappa']))
print('class counts', KEYLAB, collections.Counter(key_c.values()), 'A', collections.Counter(ac.values()), 'B', collections.Counter(bc.values()))
print('outcome counts', KEYLAB, collections.Counter(key_o.values()), 'A', collections.Counter(ao.values()), 'B', collections.Counter(bo.values()))
print('\nclass disagreements (%s / A / B):' % KEYLAB)
dis_c = [k for k in cl_keys if not (key_c[k] == ac[k] == bc[k])]
for k in dis_c:
    print('  %-10s %s / %s / %s%s' % (k, key_c[k], ac[k], bc[k], '   <- both re-coders differ' if ac[k] != key_c[k] and bc[k] != key_c[k] else ''))
print('\noutcome disagreements (%s / A / B):' % KEYLAB)
dis_o = [k for k in oc_keys if not (key_o[k] == ao[k] == bo[k])]
for k in dis_o:
    print('  %-10s %s(%s) / %s(%s) / %s(%s)%s' % (k, key_o[k], key_of[k], ao[k], aof[k], bo[k], bof[k],
                                               '   <- both re-coders differ' if ao[k] != key_o[k] and bo[k] != key_o[k] else ''))
stats['dis_classes'] = dis_c
stats['dis_outcomes'] = dis_o
json.dump(stats, open(OUT, 'w'), indent=1)
print('\ncomments A:\n', A.get('comments', '')[:4000])
print('\ncomments B:\n', B.get('comments', '')[:4000])
