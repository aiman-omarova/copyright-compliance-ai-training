# -*- coding: utf-8 -*-
"""Pilot analysis: archived AI-training reservation signals for sampled origins (CrUX Sept 2026 national top-1000, ccTLD)."""
import json, datetime as dt, math, random, csv, sys
D = json.load(open('pilot_raw.json'))
# Class 1: the documented training crawlers, each matched by its own product token (RFC 9309). The deprecated name
# anthropic-ai is not counted as ClaudeBot: the one origin that disallows it without disallowing ClaudeBot
# (www.joueclub.fr) allows ClaudeBot by name in another group (pilot_stats.py, section 13).
CORE = {'gptbot': 'GPTBot', 'claudebot': 'ClaudeBot', 'ccbot': 'CCBot', 'google-extended': 'Google-Extended',
        'applebot-extended': 'Applebot-Extended', 'meta-externalagent': 'Meta-ExternalAgent', 'bytespider': 'Bytespider'}
# The managed robots.txt of one CDN provider (Cloudflare), prepended for customers who enable the feature: these eight
# user agents disallowed and the Content-signal rule below (developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/)
MANAGED_AGENTS = {'amazonbot', 'applebot-extended', 'bytespider', 'ccbot', 'claudebot', 'google-extended', 'gptbot', 'meta-externalagent'}
MANAGED_SIGNAL = 'search=yes,ai-train=no,use=reference'
def managed_template(rec):
    """True if the robots.txt capture contains the provider's managed block (its agent list and Content-signal rule)."""
    return (MANAGED_AGENTS <= set(rec.get('aiFull') or []) and
            any(x.replace(' ', '').lower() == MANAGED_SIGNAL for x in rec.get('contentSignal') or []))
def ts(s):
    return dt.datetime.strptime(s, '%Y%m%d%H%M%S') if s else None
T2, T1 = dt.datetime(2026, 10, 14), dt.datetime(2025, 10, 14)
W2 = (dt.datetime(2026, 1, 1), dt.datetime(2026, 12, 14))    # 2026 snapshot window: capture closest to 14 Oct 2026 within 1 Jan-14 Dec 2026
W1 = (dt.datetime(2025, 6, 1), dt.datetime(2025, 12, 31))    # 2025 snapshot window: capture closest to 14 Oct 2025 within 1 Jun-31 Dec 2025
MINGAP = dt.timedelta(days=180)
def capok(rec, target, requested):
    cap = rec.get('cap')
    if not cap or cap == requested:      # no capture (Wayback did not redirect)
        return False
    w = W2 if target == T2 else W1
    return w[0] <= ts(cap) <= w[1]
def robots_state(rec):
    """'text' (robots.txt served), 'none' (captured 404/410: no robots.txt), 'blocked' (403/5xx), 'html' (HTML served instead)"""
    s = rec.get('status')
    if rec.get('html'): return 'none'      # HTML served at /robots.txt (soft 404): no robots.txt
    if s == 200 and 'nGroups' in rec: return 'text'
    if s in (404, 410): return 'none'
    return 'blocked'
def core_full(rec):
    return sorted({CORE[a] for a in rec.get('aiFull', []) if a in CORE})
def generic(rec, home, td):
    out = []
    if any('ai-train=no' in x.replace(' ', '') for x in rec.get('contentSignal') or []): out.append('Content-Signal ai-train=no (robots.txt)')
    if any('train-ai=n' in x.replace(' ', '') for x in rec.get('contentUsage') or []): out.append('Content-Usage train-ai=n (robots.txt)')
    if home and home.get('tdmMeta'): out.append('TDMRep meta (HTML)')
    if home and home.get('tdmHeader'): out.append('TDMRep HTTP header')
    if home and home.get('noai'): out.append('noai meta (HTML)')
    if td and td.get('caps'): out.append('TDMRep file (JSON)')
    return out
rows = []
for r in D:
    # pilot_raw.json uses the compact keys o and td; the raw output of pilot.js uses origin and tdmrep
    r.setdefault('o', r.get('origin')); r.setdefault('td', r.get('tdmrep') or {})
    t2, t1, home, td = r['t2'], r['t1'], r['home'], r['td']
    ok2 = capok(t2, T2, '20261014000000'); ok1 = capok(t1, T1, '20251014000000')
    homeok = bool(home and home.get('cap') and home.get('cap') != '20261014000000' and W2[0] <= ts(home['cap']) <= W2[1] and home.get('status') == 200)
    st2 = robots_state(t2) if ok2 else 'no capture'
    st1 = robots_state(t1) if ok1 else 'no capture'
    cf2 = core_full(t2) if st2 == 'text' else []
    cf1 = core_full(t1) if st1 == 'text' else []
    star2 = bool(t2.get('starFull')) if st2 == 'text' else False
    gen = generic(t2 if st2 == 'text' else {}, home if homeok else None, td)
    other_ai = sorted(set(t2.get('aiFull', [])) - set(CORE)) if st2 == 'text' else []
    # 2025 snapshot (robots.txt only; homepages were read for 2026 only)
    t1ok = st1 in ('text', 'none')
    cf1_, star1, gen1 = (cf1, bool(t1.get('starFull')) if st1 == 'text' else False, generic(t1 if st1 == 'text' else {}, None, None)) if t1ok else (None, None, None)
    other1 = (sorted(set(t1.get('aiFull', [])) - set(CORE)) if st1 == 'text' else []) if t1ok else None
    gap_days = (ts(t2['cap']) - ts(t1['cap'])).days if (st2 in ('text', 'none') and t1ok) else None
    lag_days = (T2 - ts(t2['cap'])).days if st2 in ('text', 'none') else None
    changed = None
    if st2 in ('text', 'none') and st1 in ('text', 'none') and ts(t2['cap']) - ts(t1['cap']) >= MINGAP:
        g1 = generic(t1 if st1 == 'text' else {}, None, None)
        g2 = generic(t2 if st2 == 'text' else {}, None, None)
        changed = (cf1 != cf2) or (bool(t1.get('starFull')) != bool(t2.get('starFull'))) or (g1 != g2)
    # ---- legal status of the signal environment at t2 for a trainer whose crawler is not named in robots.txt
    any_ai = bool(cf2)            # class 1: site-wide disallow for at least one documented training crawler
    listed_format = 'TDMRep file (JSON)' in gen          # only carrier in a format listed in Rules para. 5
    generic_sig = bool(gen)
    if not (st2 in ('text', 'none')):
        eu = kzf = kzl = 'HOLD (no snapshot)'
    else:
        # EU (DSM Art. 4(3)): generic machine-readable reservation -> EXCLUDE; site-wide disallow for all agents -> EXCLUDE (reservation of all automated access, I);
        # disallow addressed only to named AI crawlers -> HOLD (scope of agent-specific reservation, I); nothing -> ALLOW CONDITIONALLY (terms not reviewed; lawful access)
        if generic_sig or star2: eu = 'EXCLUDE'
        elif any_ai: eu = 'HOLD'
        else: eu = 'ALLOW COND.'
        # KZ functional reading (AIL Art. 1(14)): any automated-readable prohibition counts
        if generic_sig or star2: kzf = 'EXCLUDE'
        elif any_ai: kzf = 'HOLD'
        else: kzf = 'ALLOW COND.'
        # KZ format-literal reading (Rules para. 5): only XML/JSON/RDF/CSV/YAML/JSON-LD carriers count; robots.txt, HTML meta and HTTP headers do not
        if listed_format: kzl = 'HOLD'      # JSON carrier, schema not approved by the authorised body
        else: kzl = 'ALLOW COND.'
    rows.append(dict(c=r['c'], origin=r['o'], robots_t2=st2, cap_t2=t2.get('cap') if ok2 else None, robots_t1=st1, cap_t1=t1.get('cap') if ok1 else None,
                     core_disallowed_t2=';'.join(cf2), other_ai_disallowed_t2=';'.join(other_ai), star_full_t2=star2, generic_signals_t2=';'.join(gen),
                     home_cap=home.get('cap') if homeok else None, changed=changed, decision_EU=eu, decision_KZ_functional=kzf, decision_KZ_literal=kzl,
                     lag_days_t2=lag_days, gap_days=gap_days, core_disallowed_t1=None if cf1_ is None else ';'.join(cf1_),
                     other_ai_disallowed_t1=None if other1 is None else ';'.join(other1), star_full_t1=star1,
                     generic_signals_t1=None if gen1 is None else ';'.join(gen1),
                     managed_template_t2=managed_template(t2) if st2 == 'text' else False,
                     managed_template_t1=(managed_template(t1) if st1 == 'text' else False) if t1ok else None))
json.dump(rows, open('pilot_rows.json', 'w'), indent=1, ensure_ascii=False)
def wilson(k, n, z=1.96):
    if n == 0: return (float('nan'), float('nan'))
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c - h)/d, (c + h)/d)
groups = {'KZ': [x for x in rows if x['c'] == 'kz'], 'DE': [x for x in rows if x['c'] == 'de'], 'FR': [x for x in rows if x['c'] == 'fr']}
groups['EU (DE+FR)'] = groups['DE'] + groups['FR']
def fmt(k, n):
    lo, hi = wilson(k, n)
    lo, hi = max(0.0, lo), min(1.0, hi)
    return f'{k}/{n} ({100*k/n:.0f}%; 95% CI {abs(round(100*lo)):.0f}–{round(100*hi):.0f})' if n else '0/0'
summary = {}
for g, xs in groups.items():
    n = len(xs)
    snap = [x for x in xs if x['robots_t2'] in ('text', 'none')]
    txt = [x for x in xs if x['robots_t2'] == 'text']
    core = [x for x in snap if x['core_disallowed_t2']]
    cc = [x for x in snap if 'CCBot' in x['core_disallowed_t2']]
    anyai = [x for x in snap if x['core_disallowed_t2'] or x['other_ai_disallowed_t2']]
    star = [x for x in snap if x['star_full_t2']]
    gen = [x for x in snap if x['generic_signals_t2']]
    listed = [x for x in snap if 'TDMRep file (JSON)' in x['generic_signals_t2']]
    pair = [x for x in xs if x['changed'] is not None]
    chg = [x for x in pair if x['changed']]
    # reading-dependent: origins whose KZ decision differs between the functional and the literal reading
    dep = [x for x in snap if x['decision_KZ_functional'] != x['decision_KZ_literal']]
    summary[g] = dict(n=n, snapshot=len(snap), robots_text=len(txt), core=fmt(len(core), len(snap)), ccbot=fmt(len(cc), len(snap)),
                      any_ai=fmt(len(anyai), len(snap)), star=fmt(len(star), len(snap)), generic=fmt(len(gen), len(snap)), listed=fmt(len(listed), len(snap)),
                      changed=fmt(len(chg), len(pair)), reading_dependent=fmt(len(dep), len(snap)),
                      dec_EU={k: sum(1 for x in snap if x['decision_EU'] == k) for k in ('ALLOW COND.', 'HOLD', 'EXCLUDE')},
                      dec_KZf={k: sum(1 for x in snap if x['decision_KZ_functional'] == k) for k in ('ALLOW COND.', 'HOLD', 'EXCLUDE')},
                      dec_KZl={k: sum(1 for x in snap if x['decision_KZ_literal'] == k) for k in ('ALLOW COND.', 'HOLD', 'EXCLUDE')})
json.dump(summary, open('pilot_summary.json', 'w'), indent=1, ensure_ascii=False)
for g, s in summary.items():
    print('==', g); [print('  ', k, v) for k, v in s.items()]
with open('pilot_rows.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(x) for x in rows]
