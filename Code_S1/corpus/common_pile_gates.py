# -*- coding: utf-8 -*-
"""Walk the documented sources of the Common Pile v0.1 through the collection gate of Table 8 (Section 4.6 of the
article; Table S9).

Usage: python3 common_pile_gates.py ../pilot/decision_model.py common_pile_gates_results.json

Input: the 30 sources of the Common Pile v0.1 as documented by its authors (Kandpal et al., 2025: Appendix B for the
licensing and collection of each source; Table 5 for PII redaction; Table 7 for the size of each source in the filtered
Comma v0.1 dataset; the listed sizes sum to 1,841.6 GB, whereas the total row of that table gives 1,838.3 GB). The walkthrough is at the level of sources, not of documents, and uses only what the
documentation states. Mapping to the rows of Table 8:
  - a licence or a dedication to the public domain by the rightholders, recorded per document or through the terms of
    the platform on which they published (override row 15);
  - public-domain status under United States law (federal government works, court decisions, publication before
    1929) is not a rights record under EU or Kazakh law: whether such content is protected there depends on the term
    of protection and on exclusions of official texts, provisions that were not coded (G), so the gate cannot apply
    override row 16 and decides by the condition rows, with the statutory permission as the basis (row 18);
  - a dedication by the host of content written by others (Ubuntu IRC) is not a licence of the rightholders;
  - every source is taken to contain personal data (row 13), because the documents name or quote people; the
    documented redaction removes only e-mail addresses, phone numbers and IP addresses;
  - sources were collected from websites or APIs whose terms the documentation does not record as reviewed (row 3),
    except where the licence itself comes from the terms of the platform; a licence of the rightholders does not set
    aside the terms of the host (Table 8, row 15).
Unrecorded conditions are treated as absent, so the decisions are the most permissive that the documentation allows.
The walkthrough also measures observability in the sense of Section 2.7 of the article: for each source, which of the
condition rows still in force after its overrides depend on variables that the documentation records (RECORDED).
Standard library only; imports decision_model.py from the path given.
"""
import collections, importlib.util, json, sys

SOURCES = [
    # name, domain, size in GB (Table 7), basis documented, category, licensor evidence, PII redaction (Table 5), collection
    ('ArXiv Abstracts', 'Scientific and scholarly', 2.4, 'metadata distributed under CC0 by arXiv policy', 'licence', 'platform terms', 'Y', 'API (OAI-PMH)'),
    ('ArXiv Papers', 'Scientific and scholarly', 19.5, 'CC BY, CC BY-SA or CC0 chosen by the authors at upload', 'licence', 'rightholders', 'Y', 'bulk download'),
    ('peS2o', 'Scientific and scholarly', 182.6, 'CC BY, CC BY-SA, CC0 or public-domain label in Semantic Scholar metadata', 'licence', 'publisher metadata', 'Y', 'API and dataset'),
    ('PubMed', 'Scientific and scholarly', 147.1, 'CC BY, CC BY-SA or CC0 designated by the journal', 'licence', 'publisher metadata', 'Y', 'bulk download'),
    ('StackExchange', 'Online forums', 89.7, 'CC BY-SA under the terms of the platform', 'licence', 'platform terms', 'Y', 'community dumps'),
    ('GitHub Archive', 'Online forums', 40.4, 'licence of the repository (Blue Oak Council approved), inherited by issues and comments under the terms of the platform', 'licence', 'platform terms', 'Y', 'public dataset'),
    ('Ubuntu IRC', 'Online forums', 5.3, 'logs archived and released into the public domain by the host', 'host dedication', 'host, not the participants', 'Y', 'bulk download'),
    ('USGPO', 'Government and legal', 36.1, 'United States federal government works', 'US public domain', '—', 'N', 'API'),
    ('USPTO', 'Government and legal', 661.1, 'patent documents released into the public domain as US government works', 'US public domain', '—', 'Y', 'public dataset'),
    ('Caselaw Access Project and Court Listener', 'Government and legal', 77.5, 'US court decisions in the public domain', 'US public domain', '—', 'Y', 'bulk download'),
    ('UK Hansard', 'Government and legal', 9.6, 'Open Parliament Licence', 'licence', 'rightholders', 'Y', 'bulk download'),
    ('Regulations.gov', 'Government and legal', 5.1, 'documents published by US federal agencies', 'US public domain', '—', 'Y', 'bulk download'),
    ('Data Provenance Initiative', 'Curated task data', 3.4, 'datasets audited as openly licensed and drawn from public-domain sources', 'licence', 'audited', 'N', 'public datasets'),
    ('Biodiversity Heritage Library', 'Public-domain books', 35.5, 'public-domain items selected by licence metadata', 'US public domain', '—', 'N', 'bulk download'),
    ('Pre-1929 Books', 'Public-domain books', 46.3, 'books published in the United States before 1929', 'US public domain', '—', 'N', 'bulk download'),
    ('Library of Congress', 'Public-domain books', 35.6, 'public-domain collection "Selected Digitized Books"', 'US public domain', '—', 'N', 'API'),
    ('Project Gutenberg', 'Public-domain books', 20.1, 'books marked public domain in the catalogue, and books over 100 years old', 'US public domain', '—', 'N', 'bulk download'),
    ('Directory of Open Access Books', 'Open educational resources', 12.0, 'CC BY or CC BY-SA, licence statement checked against a whitelist', 'licence', 'rightholders', 'Y', 'metadata feed and PDFs'),
    ('PressBooks', 'Open educational resources', 0.6, 'public domain or CC BY or CC BY-SA as listed in the catalogue', 'licence', 'catalogue listing', 'Y', 'web pages'),
    ('OERCommons', 'Open educational resources', 0.05, 'public domain or CC BY or CC BY-SA as listed on the platform', 'licence', 'catalogue listing', 'Y', 'web pages'),
    ('LibreTexts', 'Open educational resources', 3.6, 'public domain, CC BY, CC BY-SA or GFDL stated in each section', 'licence', 'rightholders', 'Y', 'web pages'),
    ('Wikimedia', 'Wikis', 57.4, 'CC BY-SA under the terms of the Wikimedia projects', 'licence', 'platform terms', 'Y', 'official dumps'),
    ('Wikiteam', 'Wikis', 13.7, 'CC BY, CC BY-SA or public domain in Internet Archive metadata; wikis with apparent licence laundering removed', 'licence', 'detected, partly checked', 'Y', 'archived dumps'),
    ('Stack V2', 'Source code', 259.9, 'open licences detected per repository', 'licence', 'detected', 'not stated', 'public dataset'),
    ('PEPs', 'Source code', 0.01, 'placed in the public domain by their authors', 'licence', 'rightholders', 'Y', 'repository'),
    ('CC YouTube', 'Transcribed audio', 18.6, 'CC BY chosen by the uploader; 2,000 channels curated against licence laundering', 'licence', 'curated', 'Y', 'platform API'),
    ('CC Common Crawl', 'Web text', 58.1, 'CC BY, CC BY-SA or CC0 detected on the page; licences of the 1,000 largest domains checked by hand', 'licence', 'detected, partly checked', 'Y', 'web crawl'),
    ('Foodista', 'Web text', 0.08, 'CC BY for the whole site', 'licence', 'rightholders', 'N', 'web pages'),
    ('News', 'Web text', 0.25, 'CC BY or CC BY-SA according to a list of open news sites', 'licence', 'list', 'Y', 'web pages'),
    ('Public Domain Review', 'Web text', 0.007, 'articles under CC BY-SA', 'licence', 'rightholders', 'Y', 'web pages'),
]
WEAK_LICENSOR = {'detected', 'detected, partly checked', 'list'}          # licence found by automatic detection or a third-party list
# Kinds of content among the sources that rest on public-domain status under US law. The provisions that would decide
# their status under EU and Kazakh law differ by kind and were not coded (G): the exclusion of official texts from
# protection (Berne Art. 2(4); Kazakh Copyright Law Art. 8; German UrhG § 5), and whether it extends to foreign official
# texts, for court decisions and documents of public bodies; the protection in the country where it is claimed of works
# that the country of origin does not protect (Berne Art. 5(2)), for US federal works and patent documents, whose texts
# are drafted by the applicants; and the term of protection with the comparison of terms (Berne Art. 7(8); Directive
# 2006/116/EC, Art. 7(1)), for books and heritage collections.
PD_KIND = collections.OrderedDict([
    ('USPTO', 'patent documents'),
    ('Caselaw Access Project and Court Listener', 'court decisions'),
    ('USGPO', 'documents of US federal bodies'),
    ('Regulations.gov', 'documents of US federal bodies'),
    ('Biodiversity Heritage Library', 'books and heritage collections'),
    ('Pre-1929 Books', 'books and heritage collections'),
    ('Library of Congress', 'books and heritage collections'),
    ('Project Gutenberg', 'books and heritage collections'),
])

# Whether the documentation records the variable on which each condition row of Table 8 depends (authors' reading of
# Appendix B and Table 5 of the corpus paper); row 13 depends on the source (redaction stated or not).
SIGNALS = 'no snapshot of reservation signals at collection'
RECORDED = collections.OrderedDict([
    ('unauthorised', ('in part', 'unauthorised content addressed only by checks against licence laundering at some sources')),
    ('paywall', ('yes', 'collection route documented for every source')),
    ('terms', ('per source', 'the terms of the host are recorded only where the licence comes from them')),
    ('unknown', ('yes', 'origin of the documents documented for every source')),
    ('licence', ('yes', 'licence or other basis documented for every source')),
    ('class4', ('no', SIGNALS)), ('class3', ('no', SIGNALS)), ('class2', ('no', SIGNALS)),
    ('class1_own', ('no', SIGNALS)), ('class1_other', ('no', SIGNALS)), ('natural', ('no', SIGNALS)),
    ('printed', ('no', 'notices printed in scanned works not recorded')),
    ('personal', ('per source', 'redaction of contact data (e-mail addresses, phone numbers, IP addresses) stated, or not, for each source; other personal data are not addressed')),
    ('conflict', ('no', 'reservations set by persons outside the licence not recorded')),
])


def recorded(cond, pii, licensor):
    st = RECORDED[cond][0]
    if cond == 'personal':
        return 'in part' if pii in ('Y', 'N') else 'no'
    if cond == 'terms':
        return 'yes' if licensor == 'platform terms' else 'no'
    return st


def main(model_path, out):
    spec = importlib.util.spec_from_file_location('decision_model', model_path)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    rows, tot = [], sum(s[2] for s in SOURCES)
    # the sizes listed per source in Table 7 of the paper sum to 1,841.6 GB; the table states a total of 1,838.3 GB
    assert len(SOURCES) == 30 and abs(tot - 1841.6) < 0.05, (len(SOURCES), tot)
    for name, dom, gb, doc, cat, lic, pii, coll in SOURCES:
        ov = ['licensed'] if cat == 'licence' else []
        conds = ['personal'] + ([] if lic == 'platform terms' else ['terms'])
        rec = {r: M.trace(conds, r, ov, M.POLICY_REGISTER) for r in M.REGIMES}
        removed = set(M.OVERRIDES['licensed']['regimes']['EU']['removes']) if ov else set()
        assert all(set(M.OVERRIDES['licensed']['regimes'][r]['removes']) == removed for r in M.REGIMES) or not ov
        in_force = [c for c in M.CONDITIONS if c not in removed]
        obs = {c: recorded(c, pii, lic) for c in in_force}
        rows.append(dict(conds_keys=conds, ov_keys=ov, source=name, domain=dom, size_gb=gb, basis_documented=doc, category=cat, kind=PD_KIND.get(name), licensor_evidence=lic, pii_redaction=pii,
                         collection=coll, conditions=[M.ROW_NUMBER[c] for c in conds], overrides=[M.ROW_NUMBER[o] for o in ov],
                         decisions={r: M.trace_text(t) for r, t in rec.items()},
                         basis={r: (t['basis'] or {}).get('row') for r, t in rec.items()},
                         readings={r: t['readings'] for r, t in rec.items()},
                         rows_in_force=[M.ROW_NUMBER[c] for c in in_force],
                         rows_recorded=[M.ROW_NUMBER[c] for c in in_force if obs[c] == 'yes'],
                         rows_recorded_in_part=[M.ROW_NUMBER[c] for c in in_force if obs[c] == 'in part']))
    share = lambda xs: round(100 * sum(x['size_gb'] for x in xs) / tot, 1)
    lic = [x for x in rows if x['category'] == 'licence']
    stat = [x for x in rows if x['category'] != 'licence']
    uspd = [x for x in rows if x['category'] == 'US public domain']
    weak = [x for x in lic if x['licensor_evidence'] in WEAK_LICENSOR]
    assert sorted(PD_KIND) == sorted(x['source'] for x in uspd)
    pd_tot = sum(x['size_gb'] for x in uspd)
    kinds = collections.OrderedDict()
    for k in dict.fromkeys(PD_KIND.values()):
        xs = [x for x in uspd if x['kind'] == k]
        kinds[k] = dict(sources=len(xs), size_gb=round(sum(x['size_gb'] for x in xs), 1), share_of_us_public_domain=round(100 * sum(x['size_gb'] for x in xs) / pd_tot, 1), share=share(xs))
    official = [x for x in uspd if x['kind'] != 'books and heritage collections']
    kinds['official and government documents'] = dict(sources=len(official), size_gb=round(sum(x['size_gb'] for x in official), 1),
                                                      share_of_us_public_domain=round(100 * sum(x['size_gb'] for x in official) / pd_tot, 1), share=share(official))
    dec = collections.Counter(x['decisions'][r].split(':')[0] for x in rows for r in M.REGIMES)
    law = collections.Counter(M.decide(x['conds_keys'], r, x['ov_keys'], {}) for x in rows for r in M.REGIMES)
    for x in rows:
        del x['conds_keys'], x['ov_keys']
    summary = dict(sources=len(rows), size_gb=round(tot, 1),
                   licence_basis=dict(sources=len(lic), size_gb=round(sum(x['size_gb'] for x in lic), 1), share=share(lic)),
                   statutory_basis=dict(sources=len(stat), size_gb=round(sum(x['size_gb'] for x in stat), 1), share=share(stat),
                                        us_public_domain=dict(sources=len(uspd), size_gb=round(sum(x['size_gb'] for x in uspd), 1), share=share(uspd)),
                                        us_public_domain_by_kind=kinds,
                                        largest=max(stat, key=lambda x: x['size_gb'])['source']),
                   licence_with_weak_licensor_evidence=dict(sources=[x['source'] for x in weak], size_gb=round(sum(x['size_gb'] for x in weak), 1), share=share(weak)),
                   pii_redaction=dict(Y=sum(1 for x in rows if x['pii_redaction'] == 'Y'), N=sum(1 for x in rows if x['pii_redaction'] == 'N'),
                                      not_stated=sum(1 for x in rows if x['pii_redaction'] == 'not stated')),
                   decisions=dict(dec), every_decision_allow_conditionally=set(dec) == {M.AC},
                   decisions_under_the_coded_law_alone=dict(law),
                   signal_snapshots_recorded=0,
                   observability={g: dict(collections.Counter('%d of %d recorded, %d in part' % (len(x['rows_recorded']), len(x['rows_in_force']), len(x['rows_recorded_in_part']))
                                                              for x in xs))
                                  for g, xs in (('licence basis', lic), ('statutory basis', stat))},
                   recorded_rule=collections.OrderedDict((M.ROW_NUMBER[c], v) for c, v in RECORDED.items()))
    res = dict(source='Kandpal et al., The Common Pile v0.1 (2025): Appendix B, Tables 5-7', summary=summary, rows=rows)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    return res


if __name__ == '__main__':
    r = main(sys.argv[1] if len(sys.argv) > 1 else '../pilot/decision_model.py', sys.argv[2] if len(sys.argv) > 2 else 'common_pile_gates_results.json')
    print(json.dumps(r['summary'], indent=1, ensure_ascii=False))
