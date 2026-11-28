# -*- coding: utf-8 -*-
"""Staleness of reservation snapshots: how often a gate decision recorded at collection is out of date at a later run.

Usage: python3 staleness.py [decision_model_results.json] [out.json]

Input: the decisions of the executable decision table (decision_model.py) at the 2025 and the 2026 robots.txt snapshot of
each pilot origin whose two snapshots are at least 180 days apart, for a crawler named in none of the files and for each
of the seven named AI-training user agents, and whether the robots.txt rules on AI training changed at all.

Model: changes at a site arrive as a Poisson process with a constant rate lambda per site-year, the same for every site and
independent between sites. Only whether a site changed at least once between its two snapshots is observed (interval
censoring), so lambda is estimated by maximum likelihood, P(change in t) = 1 - exp(-lambda t), with a 95% profile-likelihood
interval; the crude rate (changes / exposure) and its exact Poisson limits are reported for comparison. The probability
that a decision recorded at collection is out of date at a run dt days later is p(dt) = 1 - exp(-lambda * dt / 365.25).
The diffusion of new user-agent tokens and shared robots.txt templates make changes neither stationary nor independent,
so the estimates describe the period observed; intervals between snapshots range from about six to thirteen months, so
shares for shorter horizons are extrapolations of the model. The output lists every change, a sensitivity analysis that
counts a cluster of identical changes once, and the share of sites changed by length of the interval. Because the rate
differs between kinds of site, the EU sample is also split by site type (site_types.json, read from the folder of this
script) and by whether the 2025 file already disallowed an AI-training user agent, with a likelihood-ratio test of a
common rate; the pooled rate is an average over the mix of sites in this sample. Standard library only.
"""
import collections, json, math, os, sys


def _gammainc_lower_reg(a, x):
    """Regularised lower incomplete gamma P(a, x) (series and continued fraction, Numerical Recipes)."""
    if x <= 0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(10000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return s * math.exp(-x + a * math.log(x) - gln)
    b, c, d = x + 1 - a, 1e300, 1.0 / (x + 1 - a)
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - gln) * h


def chi2_ppf(q, k):
    """Quantile of the chi-square distribution with k degrees of freedom (bisection on P(k/2, x/2))."""
    lo, hi = 0.0, max(10.0, 10.0 * k)
    while _gammainc_lower_reg(k / 2.0, hi / 2.0) < q:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if _gammainc_lower_reg(k / 2.0, mid / 2.0) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def rate(events, exposure_years):
    """Crude rate (events per site-year) with exact (Garwood) Poisson limits; kept for comparison."""
    lo = 0.0 if events == 0 else chi2_ppf(0.025, 2 * events) / 2 / exposure_years
    hi = chi2_ppf(0.975, 2 * events + 2) / 2 / exposure_years
    return dict(events=events, exposure_site_years=round(exposure_years, 2), rate=events / exposure_years, ci95=[lo, hi])


def _loglik(lam, obs):
    """Log-likelihood of a constant rate lam for interval-censored observations [(t_years, changed), ...]:
    a site changes at least once in t with probability 1 - exp(-lam t)."""
    ll = 0.0
    for t, y in obs:
        ll += math.log(-math.expm1(-lam * t)) if y else -lam * t
    return ll


def mle_rate(obs):
    """Maximum-likelihood rate per site-year and 95% profile-likelihood interval for interval-censored observations.
    Because only whether a site changed at least once is observed, the crude rate (changes / exposure) is biased
    downwards; the likelihood accounts for this."""
    k = sum(1 for _, y in obs if y)
    exposure = sum(t for t, _ in obs)
    crude = rate(k, exposure)
    if k == 0:
        lam = 0.0
    elif k == len(obs):
        raise ValueError('every site changed: the rate is not identified')
    else:
        score = lambda l: sum(t * math.exp(-l * t) / -math.expm1(-l * t) for t, y in obs if y) - sum(t for t, y in obs if not y)
        lo, hi = 1e-9, 1.0
        while score(hi) > 0:
            hi *= 2
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if score(mid) > 0 else (lo, mid)
        lam = (lo + hi) / 2
    llmax = 0.0 if k == 0 else _loglik(lam, obs)
    crit = chi2_ppf(0.95, 1) / 2
    inside = lambda l: llmax - (_loglik(l, obs) if l > 0 else (-math.inf if k else 0.0)) <= crit
    def bound(a, b):          # a inside, b outside the interval
        for _ in range(200):
            m = (a + b) / 2
            a, b = (m, b) if inside(m) else (a, m)
        return (a + b) / 2
    lower = 0.0 if k == 0 else bound(lam, 1e-12)
    hi = max(lam, 1e-6) * 2 + 1.0
    while inside(hi):
        hi *= 2
    upper = bound(lam, hi)
    return dict(events=k, sites=len(obs), exposure_site_years=round(exposure, 2), rate=lam, ci95=[lower, upper],
                crude_rate=crude['rate'], crude_ci95_garwood=crude['ci95'])


def stale(lam, days):
    return 1 - math.exp(-lam * days / 365.25)


def max_age(lam, share):
    """Largest snapshot age (days) at which the expected share of out-of-date decisions stays below `share`."""
    return -math.log(1 - share) / lam * 365.25 if lam > 0 else float('inf')


TARGETS = [0.05, 0.10]                     # tolerated shares of out-of-date decisions (maximum age of a stored snapshot, U3)


AGENTS = ['GPTBot', 'ClaudeBot', 'CCBot', 'Google-Extended', 'Applebot-Extended', 'Meta-ExternalAgent', 'Bytespider']
HORIZONS = [30, 90, 180, 214, 365]          # 214 days: the median interval between the EU snapshots
# Sites whose identical new rules were captured on the same day (two magazines of one publisher; pilot_stats.json,
# 'clusters'): for a sensitivity analysis the second is dropped, so that the cluster counts once.
CLUSTERS = [('https://www.bunte.de', 'https://www.tvspielfilm.de')]


def lr_test(groups):
    """Likelihood-ratio test of one common rate against a rate per group (chi-square, groups - 1 df)."""
    pooled = [o for g in groups for o in g]
    ll = lambda obs: 0.0 if not any(y for _, y in obs) else _loglik(mle_rate(obs)['rate'], obs)
    stat = 2 * (sum(ll(g) for g in groups) - ll(pooled))
    df = len(groups) - 1
    return dict(statistic=stat, df=df, p=1 - _gammainc_lower_reg(df / 2.0, stat / 2.0))


def main(dm_file, out, types_file=None):
    snaps = json.load(open(dm_file))['snapshots']
    types_file = types_file or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site_types.json')
    types = {k: v for k, v in json.load(open(types_file)).items() if not k.startswith('_')}
    res = {}
    for label, cc in (('EU sample', ('de', 'fr')), ('KZ sample', ('kz',))):
        xs = [s for s in snaps if s['c'] in cc]
        obs = lambda f: [(s['gap_days'] / 365.25, bool(f(s))) for s in xs]
        series = collections.OrderedDict([
            ('any change of the robots.txt rules on AI training', mle_rate(obs(lambda s: s['changed']))),
            ('decision for a crawler named in no file (EU law)', mle_rate(obs(lambda s: s['unnamed_EU'][0] != s['unnamed_EU'][1]))),
            ('decision for a crawler named in no file (KZ functional reading)', mle_rate(obs(lambda s: s['unnamed_KZF'][0] != s['unnamed_KZF'][1]))),
            ('decision for a crawler named in no file (KZ literal reading)', mle_rate(obs(lambda s: s['unnamed_KZL'][0] != s['unnamed_KZL'][1]))),
        ])
        named = collections.OrderedDict((a, mle_rate(obs(lambda s, a=a: a in s['named_changed_EU']))) for a in AGENTS)
        for v in list(series.values()) + list(named.values()):
            v['stale_share'] = {str(d): [stale(v['rate'], d), stale(v['ci95'][0], d), stale(v['ci95'][1], d)] for d in HORIZONS}
        rates = [v['rate'] for v in named.values()]
        mean = sum(rates) / len(rates)
        named_summary = dict(mean_rate=mean, min_rate=min(rates), max_rate=max(rates),
                             min_agents=[a for a, v in named.items() if v['rate'] == min(rates)],
                             max_agents=[a for a, v in named.items() if v['rate'] == max(rates)],
                             events_total=sum(v['events'] for v in named.values()),
                             stale_share_mean={str(d): stale(mean, d) for d in HORIZONS},
                             note='decision changes for a trainer whose crawler is the named agent, under EU law (the functional Kazakh reading gives the same decisions for robots.txt rules)')
        drop = {b for a, b in CLUSTERS}
        series['any change, clusters counted once'] = mle_rate([(s['gap_days'] / 365.25, bool(s['changed'])) for s in xs if s['origin'] not in drop])
        series['any change, clusters counted once']['stale_share'] = {str(d): [stale(series['any change, clusters counted once']['rate'], d)] for d in HORIZONS}
        # descriptive check of the constant-rate assumption: share of sites changed by length of the interval
        by_interval = collections.OrderedDict()
        for lab_, f in (('under 250 days', lambda g: g < 250), ('250 days or more', lambda g: g >= 250)):
            ys = [s for s in xs if f(s['gap_days'])]
            by_interval[lab_] = dict(sites=len(ys), changed=sum(1 for s in ys if s['changed']))
        # strata: site type, and whether the 2025 file already disallowed an AI-training user agent
        strata = collections.OrderedDict()
        for lab_, f in (('news and media publishers', lambda s: types.get(s['origin']) == 'news'),
                        ('other sites', lambda s: types.get(s['origin']) == 'other'),
                        ('AI-training agent disallowed in 2025', lambda s: s['class1_t1']),
                        ('no AI-training agent disallowed in 2025', lambda s: not s['class1_t1'])):
            ys = [(s['gap_days'] / 365.25, bool(s['changed'])) for s in xs if f(s)]
            if ys and any(y for _, y in ys) and not all(y for _, y in ys):
                v = mle_rate(ys)
            else:
                v = dict(events=sum(1 for _, y in ys if y), sites=len(ys))
                if ys and not any(y for _, y in ys):
                    v.update(mle_rate(ys))
            if 'rate' in v:
                v['stale_share'] = {str(d): [stale(v['rate'], d), stale(v['ci95'][0], d), stale(v['ci95'][1], d)] for d in HORIZONS}
            strata[lab_] = v
        assert sum(1 for s in xs if types.get(s['origin']) in ('news', 'other')) == len(xs) or label == 'KZ sample' or not types
        obs_t = lambda ty: [(s['gap_days'] / 365.25, bool(s['changed'])) for s in xs if types.get(s['origin']) == ty]
        obs_b = lambda b: [(s['gap_days'] / 365.25, bool(s['changed'])) for s in xs if s['class1_t1'] == b]
        heterogeneity = collections.OrderedDict([('site type', lr_test([obs_t('news'), obs_t('other')])),
                                                 ('AI-training agent disallowed in 2025', lr_test([obs_b(True), obs_b(False)]))])
        # read the other way: the maximum age of a stored snapshot for a tolerated share of out-of-date decisions
        # (constraint of U3, Table 11), at the estimated rate and at the upper limit of its 95% interval
        max_age_days = collections.OrderedDict()
        for lab_, v in (('news and media publishers', strata['news and media publishers']), ('other sites', strata['other sites']),
                        ('all sites, any change', series['any change of the robots.txt rules on AI training']),
                        ('decision for a crawler named in no file (EU law)', series['decision for a crawler named in no file (EU law)'])):
            if 'rate' in v and v['rate'] > 0:
                max_age_days[lab_] = {str(p): [max_age(v['rate'], p), max_age(v['ci95'][1], p)] for p in TARGETS}
        gaps = sorted(s['gap_days'] for s in xs)
        res[label] = dict(origins=len(xs), gap_days=dict(min=gaps[0], median=gaps[len(gaps) // 2] if len(gaps) % 2 else (gaps[len(gaps) // 2 - 1] + gaps[len(gaps) // 2]) / 2, max=gaps[-1]),
                          series=series, named_agents=named, named_summary=named_summary, changed_by_interval=by_interval,
                          strata=strata, heterogeneity=heterogeneity, max_snapshot_age_days=max_age_days,
                          changes=[dict(origin=s['origin'], gap_days=s['gap_days'], named_changed_EU=s['named_changed_EU'],
                                        unnamed_changed_EU=s['unnamed_EU'][0] != s['unnamed_EU'][1]) for s in xs if s['changed']],
                          model='constant rate per site-year, sites independent; maximum-likelihood estimate for interval-censored observations '
                                '(only whether a site changed at least once between its two snapshots is observed), 95% profile-likelihood intervals')
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    return res


if __name__ == '__main__':
    r = main(sys.argv[1] if len(sys.argv) > 1 else 'decision_model_results.json', sys.argv[2] if len(sys.argv) > 2 else 'staleness_results.json')
    print(json.dumps(r, indent=1, ensure_ascii=False))
