# -*- coding: utf-8 -*-
"""Further statistics of the pilot (Sections 3.6 and 4.4 of the article): timing of the archived snapshots, exclusions,
comparisons between the samples with Fisher's exact test, frame-weighted EU estimates, stratification by site type,
composition of the Kazakh signals, an extended list of AI user agents, clusters of identical rules, portal subdomains,
capture days of the 2026 snapshots and the deprecated user-agent name anthropic-ai.

Usage: python3 pilot_stats.py [pilot_rows.json] [frame.json] [site_types.json] [out.json] [pilot_raw.json]
Standard library only.
"""
import collections, json, math, statistics, sys


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0.0, (c - h) / d), min(1.0, (c + h) / d)]


def fisher(a, b, c, d):
    """Two-sided Fisher exact test for the 2x2 table [[a, b], [c, d]] (sum of probabilities <= that of the observed table)."""
    n1, n2, k = a + b, c + d, a + c
    N = n1 + n2
    p = lambda x: math.comb(n1, x) * math.comb(n2, k - x) / math.comb(N, k)
    p0 = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, k - n2), min(n1, k) + 1) if p(x) <= p0 * (1 + 1e-9)))


def share(k, n):
    return dict(k=k, n=n, p=None if n == 0 else k / n, ci95=wilson(k, n))


def newcombe(k1, n1, k2, n2):
    """Difference of two proportions with Newcombe's hybrid score interval (method 10), from the Wilson limits."""
    p1, p2 = k1 / n1, k2 / n2
    (l1, u1), (l2, u2) = wilson(k1, n1), wilson(k2, n2)
    d = p1 - p2
    return dict(diff=d, ci95=[d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)])


def ks_uniform(us):
    """One-sample Kolmogorov-Smirnov test of positions in [0, 1] against the uniform distribution (asymptotic p-value
    with the Stephens correction)."""
    xs = sorted(us)
    n = len(xs)
    d = max(max((i + 1) / n - x, x - i / n) for i, x in enumerate(xs))
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101))
    return dict(n=n, D=d, p=min(1.0, max(0.0, p)))


def main(rows_file, frame_file, types_file, out, raw_file=None):
    rows = json.load(open(rows_file))
    frame = json.load(open(frame_file))
    types = {k: v for k, v in json.load(open(types_file)).items() if not k.startswith('_')}
    snap = [r for r in rows if r['robots_t2'] in ('text', 'none')]
    C = {'KZ': ('kz',), 'DE': ('de',), 'FR': ('fr',), 'EU': ('de', 'fr')}
    sel = lambda xs, g: [r for r in xs if r['c'] in C[g]]
    core = lambda r: bool(r['core_disallowed_t2'])
    ext = lambda r: bool(r['core_disallowed_t2'] or r['other_ai_disallowed_t2'])
    anysig = lambda r: bool(r['core_disallowed_t2'] or r['star_full_t2'] or r['generic_signals_t2'])
    aispec = lambda r: bool(r['core_disallowed_t2'] or r['generic_signals_t2'])          # excludes blanket disallows only
    res = collections.OrderedDict()

    # 1. sample flow and exclusions
    flow = {}
    for g in ('KZ', 'DE', 'FR'):
        xs = sel(rows, g)
        flow[g] = dict(sampled=len(xs), snapshot=len(sel(snap, g)),
                       no_capture=sum(1 for r in xs if r['robots_t2'] == 'no capture'),
                       blocked=[r['origin'] for r in xs if r['robots_t2'] == 'blocked'],
                       not_robots_text=[r['origin'] for r in xs if r['robots_t2'] == 'html'])
    res['flow'] = flow

    # 2. timing of the 2026 snapshots relative to the cut-off date (14 Oct 2026)
    timing = {}
    for g in ('KZ', 'DE', 'FR', 'EU'):
        lag = sorted(r['lag_days_t2'] for r in sel(snap, g))
        q = statistics.quantiles(lag, n=4)
        timing[g] = dict(n=len(lag), median=statistics.median(lag), q1=q[0], q3=q[2], min=lag[0], max=lag[-1],
                         within_30=sum(1 for x in lag if abs(x) <= 30), within_90=sum(1 for x in lag if abs(x) <= 90),
                         after_cutoff=sum(1 for x in lag if x < 0), more_than_150=sum(1 for x in lag if x > 150))
    allag = sorted(r['lag_days_t2'] for r in snap)
    qa = statistics.quantiles(allag, n=4)
    timing['all'] = dict(n=len(allag), median=statistics.median(allag), q1=qa[0], q3=qa[2], within_30=sum(1 for x in allag if abs(x) <= 30),
                         within_90=sum(1 for x in allag if abs(x) <= 90), more_than_90_before=sum(1 for x in allag if x > 90))
    res['timing_2026'] = timing

    # 3. shares, with the snapshot window narrowed to captures within 90 days of the cut-off
    def shares(xs):
        return dict(n=len(xs), class1=share(sum(map(core, xs)), len(xs)), class1_extended=share(sum(map(ext, xs)), len(xs)),
                    any_signal=share(sum(map(anysig, xs)), len(xs)), ai_specific=share(sum(map(aispec, xs)), len(xs)))
    res['shares'] = {g: shares(sel(snap, g)) for g in ('KZ', 'DE', 'FR', 'EU')}
    near = [r for r in snap if abs(r['lag_days_t2']) <= 90]
    res['shares_within_90_days'] = {g: shares(sel(near, g)) for g in ('KZ', 'EU')}

    # 4. frame-weighted EU estimate (DE and FR weighted by the number of registered domains in the frame)
    W = {c: len(frame[c]['by']) for c in ('de', 'fr')}
    def weighted(f, xs):
        p = {c: sum(1 for r in xs if r['c'] == c and f(r)) / sum(1 for r in xs if r['c'] == c) for c in ('de', 'fr')}
        return (p['de'] * W['de'] + p['fr'] * W['fr']) / (W['de'] + W['fr'])
    eu = sel(snap, 'EU')
    pairs = [r for r in rows if r['changed'] is not None]
    res['eu_weighted'] = dict(frame_domains=W, class1=weighted(core, eu), any_signal=weighted(anysig, eu),
                              changed=weighted(lambda r: r['changed'], [r for r in pairs if r['c'] in ('de', 'fr')]),
                              unweighted=dict(class1=sum(map(core, eu)) / len(eu), any_signal=sum(map(anysig, eu)) / len(eu)))

    # 5. comparisons between the samples (two-sided Fisher exact tests)
    kz = sel(snap, 'KZ')
    tests = collections.OrderedDict()
    for name, f in (('class1', core), ('any_signal', anysig), ('ai_specific', aispec)):
        a, c = sum(map(f, eu)), sum(map(f, kz))
        tests[name] = dict(EU=[a, len(eu)], KZ=[c, len(kz)], p=fisher(a, len(eu) - a, c, len(kz) - c))
    pe = [r for r in pairs if r['c'] in ('de', 'fr')]
    pk = [r for r in pairs if r['c'] == 'kz']
    a, c = sum(1 for r in pe if r['changed']), sum(1 for r in pk if r['changed'])
    tests['changed'] = dict(EU=[a, len(pe)], KZ=[c, len(pk)], p=fisher(a, len(pe) - a, c, len(pk) - c))
    res['fisher'] = tests

    # 6. stratification by site type
    strat = collections.OrderedDict()
    for t in ('news', 'other'):
        e = [r for r in eu if types[r['origin']] == t]
        k = [r for r in kz if types[r['origin']] == t]
        s = dict(EU=dict(n=len(e), class1=sum(map(core, e)), any_signal=sum(map(anysig, e)), ai_specific=sum(map(aispec, e))),
                 KZ=dict(n=len(k), class1=sum(map(core, k)), any_signal=sum(map(anysig, k)), ai_specific=sum(map(aispec, k))))
        s['fisher_ai_specific_p'] = fisher(s['EU']['ai_specific'], len(e) - s['EU']['ai_specific'], s['KZ']['ai_specific'], len(k) - s['KZ']['ai_specific'])
        strat[t] = s
    res['by_site_type'] = strat
    res['site_types_missing'] = [r['origin'] for r in snap if r['origin'] not in types]

    # 7. composition of the Kazakh signals
    res['kz_signals'] = [dict(origin=r['origin'], class1=r['core_disallowed_t2'], blanket=r['star_full_t2'], generic=r['generic_signals_t2'],
                              type=types[r['origin']]) for r in kz if anysig(r)]

    # 8. extended list of AI user agents: origins added to class 1
    res['extended_agents_added'] = [dict(origin=r['origin'], agents=r['other_ai_disallowed_t2']) for r in snap if ext(r) and not core(r)]

    # 9. clusters: origins whose 2026 rules name the same agents and were captured on the same day
    key = lambda r: (r['core_disallowed_t2'], r['other_ai_disallowed_t2'], r['star_full_t2'], r['generic_signals_t2'], (r['cap_t2'] or '')[:8])
    groups = collections.defaultdict(list)
    for r in snap:
        if anysig(r):
            groups[key(r)].append(r['origin'])
    res['clusters'] = [v for v in groups.values() if len(v) > 1]
    ch = [r['origin'] for r in pe if r['changed']]
    res['changes_counting_clusters_once'] = dict(changed=len(ch) - sum(len([o for o in g if o in ch]) - 1 for g in res['clusters'] if sum(1 for o in g if o in ch) > 1),
                                                 pairs=len(pe) - sum(len([o for o in g if o in ch]) - 1 for g in res['clusters'] if sum(1 for o in g if o in ch) > 1))

    # 10. TDMRep files: captures found by the CDX query
    # 9b. robots.txt files that contain a CDN provider's managed block (analyse.py, managed_template_t2)
    res['managed_template_2026'] = [r['origin'] for r in snap if r.get('managed_template_t2')]
    res['tdmrep_file_captures'] = sum(1 for r in snap if 'TDMRep file (JSON)' in (r['generic_signals_t2'] or ''))

    # 11. portal subdomains: sampled origins whose host is neither the registered domain nor its www host
    # (the registered domain as in build_frame.py); most of them were never archived
    res['portal_subdomains'] = collections.OrderedDict()
    for g in ('KZ', 'DE', 'FR'):
        xs = [r for r in sel(rows, g) if host(r['origin']) not in (registered(host(r['origin']), r['c']), 'www.' + registered(host(r['origin']), r['c']))]
        res['portal_subdomains'][g] = dict(sampled=len(sel(rows, g)), subdomains=len(xs),
                                           without_snapshot=sum(1 for r in xs if r['robots_t2'] not in ('text', 'none')),
                                           origins=[r['origin'] for r in xs])
    res['no_snapshot_other_origins'] = {g: sum(1 for r in sel(rows, g) if r['robots_t2'] not in ('text', 'none') and r['origin'] not in res['portal_subdomains'][g]['origins'])
                                        for g in ('KZ', 'DE', 'FR')}
    portal = {o for g in res['portal_subdomains'].values() for o in g['origins']}
    res['shares_without_portal_subdomains'] = collections.OrderedDict(
        (g, dict(sampled=sum(1 for r in sel(rows, g) if r['origin'] not in portal), **shares([r for r in sel(snap, g) if r['origin'] not in portal])))
        for g in ('KZ', 'EU'))

    # 12. capture days of the 2026 robots.txt snapshots: the archive captured many origins on the same days
    days = collections.Counter(r['cap_t2'][:8] for r in snap)
    top = days.most_common(1)[0]
    res['snapshot_days_2026'] = dict(n=len(snap), distinct_days=len(days), most_frequent_day=top[0], on_most_frequent_day=top[1],
                                     between_20260428_and_20260518=sum(v for d, v in days.items() if '20260428' <= d <= '20260518'),
                                     top_days=days.most_common(5))

    # 13. the deprecated user-agent name anthropic-ai, which analyse.py does not count as ClaudeBot: RFC 9309 matches a
    # crawler by its own product token; counting the name as ClaudeBot is reported as a sensitivity check
    if raw_file:
        raw = {r.get('o') or r.get('origin'): r for r in json.load(open(raw_file))}
        t2_ = lambda r: raw[r['origin']]['t2']
        anth = lambda r: r['robots_t2'] == 'text' and 'anthropic-ai' in (t2_(r).get('aiFull') or [])
        res['deprecated_name_anthropic_ai'] = collections.OrderedDict(
            (g, dict(n=len(xs), disallowing_the_name=sum(map(anth, xs)), class1=sum(map(core, xs)),
                     class1_if_counted_as_ClaudeBot=sum(1 for r in xs if core(r) or anth(r)),
                     added_if_counted=[r['origin'] for r in xs if anth(r) and not core(r)],
                     ClaudeBot_allowed_by_name=[r['origin'] for r in xs if anth(r) and 'claudebot' in (t2_(r).get('aiAllow') or [])]))
            for g, xs in (('KZ', kz), ('EU', eu)))
    # 14. differences between the samples with 95% confidence intervals (Newcombe); the p-values above are descriptive,
    # because archive coverage is not random
    pe_ = [r for r in rows if r['changed'] is not None and r['c'] in ('de', 'fr')]
    pk_ = [r for r in rows if r['changed'] is not None and r['c'] == 'kz']
    news = lambda xs, ty: [r for r in xs if types[r['origin']] == ty]
    res['differences_EU_minus_KZ'] = collections.OrderedDict([
        ('class1', newcombe(sum(map(core, eu)), len(eu), sum(map(core, kz)), len(kz))),
        ('ai_specific, news and media publishers', newcombe(sum(map(aispec, news(eu, 'news'))), len(news(eu, 'news')), sum(map(aispec, news(kz, 'news'))), len(news(kz, 'news')))),
        ('ai_specific, other sites', newcombe(sum(map(aispec, news(eu, 'other'))), len(news(eu, 'other')), sum(map(aispec, news(kz, 'other'))), len(news(kz, 'other')))),
        ('changed', newcombe(sum(1 for r in pe_ if r['changed']), len(pe_), sum(1 for r in pk_ if r['changed']), len(pk_)))])

    # 15. check of the random draw (the seed was not kept): every sampled registered domain is in the frame, the origin
    # follows the selection rule, and the positions of the sampled domains in the frame are consistent with a uniform draw
    draw = collections.OrderedDict()
    for g, cc in (('KZ', 'kz'), ('DE', 'de'), ('FR', 'fr')):
        by = frame[cc]['by']
        keys = list(by)
        doms = [(registered(host(r['origin']), cc), r['origin']) for r in sel(rows, g)]
        def rule(dom):
            cands = by[dom]
            hosts = [host(o) for o in cands]
            for want in (dom, 'www.' + dom):
                if want in hosts:
                    return [o for o in cands if host(o) == want]
            return [sorted(cands)[0]]
        draw[g] = dict(sampled=len(doms), frame_domains=len(keys), in_frame=sum(1 for d, _ in doms if d in by),
                       origin_rule_followed=sum(1 for d, o in doms if d in by and o in rule(d)),
                       ks_positions=ks_uniform([(keys.index(d) + 0.5) / len(keys) for d, _ in doms if d in by]))
    res['sample_draw_check'] = draw

    # 16. frame-weighted EU estimates for every share in Table 6, against the pooled (unweighted) shares
    rows6 = collections.OrderedDict([
        ('class1', core), ('ccbot', lambda r: 'CCBot' in (r['core_disallowed_t2'] or '').split(';')), ('class2', lambda r: bool(r['star_full_t2'])),
        ('class3', lambda r: any(g and g != 'TDMRep file (JSON)' for g in (r['generic_signals_t2'] or '').split(';'))),
        ('class4', lambda r: 'TDMRep file (JSON)' in (r['generic_signals_t2'] or '')), ('any_signal', anysig),
        ('held_or_excluded_EU_law', lambda r: r['decision_EU'] in ('HOLD', 'EXCLUDE'))])
    wt = collections.OrderedDict()
    for name, f in rows6.items():
        wt[name] = dict(weighted=weighted(f, eu), pooled=sum(map(f, eu)) / len(eu))
    wt['changed'] = dict(weighted=weighted(lambda r: r['changed'], pe), pooled=sum(1 for r in pe if r['changed']) / len(pe))
    res['eu_weighted_table6'] = dict(rows=wt, max_abs_difference_pp=round(100 * max(abs(v['weighted'] - v['pooled']) for v in wt.values()), 2))

    # 17. sensitivity to the snapshots captured after the cut-off date, which the selection rule admits up to the date of
    # collection: shares and decisions without them
    before = [r for r in snap if r['lag_days_t2'] >= 0]
    dec = lambda xs, col: dict(collections.Counter(r[col] for r in xs))
    res['without_snapshots_after_cutoff'] = collections.OrderedDict(
        (g, dict(n=len(sel(before, g)), after_cutoff=[r['origin'] for r in sel(snap, g) if r['lag_days_t2'] < 0],
                 class1=sum(map(core, sel(before, g))), any_signal=sum(map(anysig, sel(before, g))),
                 decisions_EU=dec(sel(before, g), 'decision_EU'), decisions_KZ_functional=dec(sel(before, g), 'decision_KZ_functional')))
        for g in ('KZ', 'EU'))
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    return res


# the documented training crawlers of class 1 (analyse.py, CORE), matched by their own product tokens
CORE_AGENTS = {'gptbot', 'claudebot', 'ccbot', 'google-extended', 'applebot-extended', 'meta-externalagent', 'bytespider'}
SLD_KZ = {'com', 'edu', 'gov', 'mil', 'net', 'org'}
host = lambda o: o.split('://', 1)[1].split(':')[0]


def registered(h, cc):
    """Registered domain as in build_frame.py: the last two labels, or three under a Kazakh second-level domain."""
    parts = h.split('.')
    if cc == 'kz' and len(parts) >= 3 and parts[-2] in SLD_KZ:
        return '.'.join(parts[-3:])
    return '.'.join(parts[-2:])


if __name__ == '__main__':
    a = sys.argv[1:] + [None] * 5
    r = main(a[0] or 'pilot_rows.json', a[1] or 'frame.json', a[2] or 'site_types.json', a[3] or 'pilot_stats.json', a[4] or 'pilot_raw.json')
    print(json.dumps(r, indent=1, ensure_ascii=False))
