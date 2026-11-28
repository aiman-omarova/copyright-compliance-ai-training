# -*- coding: utf-8 -*-
"""Rebuild the sampling frame (frame.json) from the Chrome UX Report country lists.

Usage: python3 build_frame.py <crux-top-lists checkout> <out frame.json>
Input files: data/country/{kz,de,fr}/202609.csv.gz of the repository zakird/crux-top-lists
(commit 35ba243 of 13 October 2026; columns origin, rank). The frame keeps the origins in the
bucket of the 1000 most visited origins (rank 1000) whose host ends with the national
country-code domain, in file order ("cc"), and groups them by registered domain ("by"): the last
two labels of the host, or the last three where the second-level label is one of the Kazakh
second-level domains com, edu, gov, mil, net or org.
"""
import csv, gzip, json, os, sys

REPO, OUT = sys.argv[1:3]
SLD_KZ = {'com', 'edu', 'gov', 'mil', 'net', 'org'}


def registered(host, cc):
    parts = host.split('.')
    if cc == 'kz' and len(parts) >= 3 and parts[-2] in SLD_KZ:
        return '.'.join(parts[-3:])
    return '.'.join(parts[-2:])


frame = {}
for cc in ('kz', 'de', 'fr'):
    with gzip.open(os.path.join(REPO, 'data', 'country', cc, '202609.csv.gz'), 'rt', encoding='utf-8') as fh:
        rows = [r for r in csv.DictReader(fh) if r['rank'] == '1000']
    origins = [r['origin'] for r in rows if r['origin'].split('://', 1)[1].split(':')[0].endswith('.' + cc)]
    by = {}
    for o in origins:
        by.setdefault(registered(o.split('://', 1)[1].split(':')[0], cc), []).append(o)
    frame[cc] = {'cc': origins, 'by': by}
    print(cc, len(origins), 'origins,', len(by), 'registered domains')
json.dump(frame, open(OUT, 'w'), indent=1, ensure_ascii=False)
