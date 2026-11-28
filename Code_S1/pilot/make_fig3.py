# -*- coding: utf-8 -*-
"""Figure 3: share of EU pilot origins at which a stored robots.txt snapshot would be out of date at a later run (staleness
model), (a) for any change of the rules on AI training, by site type, and (b) for the gate decision, by crawler.

Usage: python3 make_fig3.py staleness_results.json Figure3_staleness.png
Writes the PNG (600 dpi, 15 cm wide, RGB), a PDF, an SVG, an EPS and a TIFF next to it.
"""
import json, math, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
S = json.load(open(src))['EU sample']
fam = 'Liberation Sans' if any('Liberation Sans' in f.name for f in font_manager.fontManager.ttflist) else 'DejaVu Sans'
plt.rcParams.update({'font.family': fam, 'font.size': 8, 'axes.edgecolor': '#52514e', 'axes.labelcolor': '#0b0b0b',
                     'xtick.color': '#52514e', 'ytick.color': '#52514e', 'svg.fonttype': 'none', 'pdf.fonttype': 42, 'ps.fonttype': 42})
INK, INK2, GRID, BAND = '#0b0b0b', '#52514e', '#e4e3df', '#f2f1ee'
# validated categorical slots (light mode), fixed order; colour follows the entity across both panels:
# 1 blue = all EU sites / any change; 2 orange = ClaudeBot; 3 aqua = GPTBot, CCBot, unnamed; 4 yellow = news; 5 magenta = other
C1, C2, C3, C4, C5 = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4'
SOLID, DASH, DOT, DASHDOT = '-', (0, (5, 2)), (0, (1.2, 1.8)), (0, (6, 2, 1.2, 2))
days = list(range(0, 366, 3))
stale = lambda lam, d: 100 * (1 - math.exp(-lam * d / 365.25))
POINTS = (214, 365)                                    # median interval between the EU snapshots, and one year

anyc = S['series']['any change of the robots.txt rules on AI training']
meta = S['named_agents']['Meta-ExternalAgent']
claude = S['named_agents']['ClaudeBot']
gpt = S['named_agents']['GPTBot']
unn = S['series']['decision for a crawler named in no file (EU law)']
news, other = S['strata']['news and media publishers'], S['strata']['other sites']
assert abs(anyc['rate'] - meta['rate']) < 1e-12 and abs(gpt['rate'] - unn['rate']) < 1e-12   # the curves the labels merge are identical
byte = S['named_agents']['Bytespider']
assert (anyc['events'], claude['events'], byte['events'], unn['events'], news['events'], news['sites'], other['events'], other['sites']) == (9, 6, 5, 1, 8, 20, 1, 27)
assert S['gap_days']['median'] == 214
lo_gap = S['gap_days']['min']                          # shortest observed interval between snapshots

panels = [
    ('(a) Any change of the rules on AI training, by site type',
     [(news, C4, DASHDOT, 'news and media publishers (%d of %d sites changed)' % (news['events'], news['sites']), -4),
      (anyc, C1, SOLID, 'all %d EU sites (%d changed)' % (anyc['sites'], anyc['events']), 0),
      (other, C5, DOT, 'other sites (%d of %d changed)' % (other['events'], other['sites']), 4)]),
    ('(b) Change of the gate decision, by crawler',
     [(anyc, C1, SOLID, 'Meta-ExternalAgent (= any change), %d changes' % anyc['events'], -4),
      (claude, C2, DASH, 'ClaudeBot, %d changes (Bytespider: %d)' % (claude['events'], byte['events']), 0),
      (unn, C3, DOT, 'GPTBot, CCBot or a crawler named in no file, %d change' % unn['events'], 4)]),
]

fig, axes = plt.subplots(2, 1, figsize=(15 / 2.54, 17.8 / 2.54), dpi=600, sharey=True)
for ax, (title, curves) in zip(axes, panels):
    ax.axvspan(0, lo_gap, color=BAND, zorder=0, linewidth=0)
    ax.text(lo_gap / 2, 78, 'extrapolated:\nno interval\nshorter than\n%d days' % lo_gap, ha='center', va='top', color=INK2, fontsize=8, linespacing=1.1)
    for v, col, ls, _, off in curves:
        ax.plot(days, [stale(v['rate'], d) for d in days], color=col, linewidth=1.7, linestyle=ls, solid_capstyle='round', dash_capstyle='round')
        for d in POINTS:
            y, lo, hi = stale(v['rate'], d), stale(v['ci95'][0], d), stale(v['ci95'][1], d)
            ax.errorbar([d + off], [y], yerr=[[y - lo], [hi - y]], fmt='o', ms=2.8, color=col, ecolor=col, elinewidth=0.9, capsize=2.0, clip_on=False, zorder=3)
    ax.set_xlim(0, 372)
    ax.set_ylim(0, 80)
    ax.set_xticks([0, 90, 181, 214, 365])
    ax.set_xticklabels(['0', '90', '181', '214', '365'])
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_yticklabels(['0%', '20%', '40%', '60%', '80%'])
    ax.grid(axis='y', color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    ax.spines['left'].set_linewidth(0.6)
    ax.spines['bottom'].set_linewidth(0.6)
    ax.set_title(title, loc='left', fontsize=8, color=INK, pad=6)
    handles = [Line2D([0], [0], color=col, linewidth=1.7, linestyle=ls) for _, col, ls, _, _ in curves]
    ax.set_xlabel('Age of the stored snapshot at the run (days)', color=INK, fontsize=8, labelpad=3)
    ax.legend(handles, [lab for _, _, _, lab, _ in curves], loc='upper left', bbox_to_anchor=(0, -0.23), frameon=False,
              fontsize=8, handlelength=2.6, labelcolor=INK, borderaxespad=0.0)
for ax in axes:
    ax.set_ylabel('Share of EU origins changed since the snapshot', color=INK)
fig.text(0.12, 0.985, 'Points with bars: estimate and 95% profile-likelihood interval at 214 days\n(median interval between the snapshots) and 365 days', va='top',
         color=INK2, fontsize=8)
fig.subplots_adjust(left=0.12, right=0.97, top=0.90, bottom=0.18, hspace=0.76)
fig.savefig(out, dpi=600)
fig.savefig(out[:-4] + '.pdf')
fig.savefig(out[:-4] + '.svg')
fig.savefig(out[:-4] + '.eps', format='eps', facecolor='white')
im = Image.open(out)
im.convert('RGB').save(out, dpi=(600, 600))
im.convert('RGB').save(out[:-4] + '.tif', dpi=(600, 600), compression='tiff_lzw')           # MDPI: RGB, at least 600 dpi
print('written', out, Image.open(out).size, Image.open(out).mode)
