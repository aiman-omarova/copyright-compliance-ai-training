// Pilot: archived AI-training reservation signals (run on https://web.archive.org/ page)
window.__pilot = {started: Date.now(), done: 0, total: 0, results: [], errors: 0};
(async () => {
const ORIGINS = __ORIGINS__;
const AI = ['gptbot','claudebot','anthropic-ai','claude-web','ccbot','google-extended','applebot-extended',
 'meta-externalagent','facebookbot','bytespider','cohere-ai','cohere-training-data-crawler','ai2bot','ai2bot-dolma',
 'diffbot','omgilibot','omgili','timpibot','pangubot','img2dataset','amazonbot','perplexitybot','youbot',
 'imagesiftbot','duckassistbot','oai-searchbot','chatgpt-user','yandexadditional','yandexadditionalbot','gemini-deep-research','mistralai-user','petalbot'];
const P = window.__pilot; P.total = ORIGINS.length;
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function get(path, tries = 3) {
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(path, {redirect: 'follow'});
      if (r.status === 429 || r.status >= 500 && !r.headers.get('memento-datetime')) { await sleep(4000 * (i + 1)); continue; }
      const md = r.headers.get('memento-datetime');
      const h = {};
      r.headers.forEach((v, k) => { if (/^x-archive-orig-(tdm|x-robots|content-type|link)/.test(k)) h[k] = v.slice(0, 300); });
      let text = '';
      const ct = r.headers.get('content-type') || '';
      if (md) { text = await r.text(); if (text.length > 400000) text = text.slice(0, 400000); } else { await r.text(); }
      return {status: r.status, url: r.url, memento: md, ct, h, text};
    } catch (e) { await sleep(3000 * (i + 1)); }
  }
  return {status: -1, url: path, memento: null, ct: '', h: {}, text: ''};
}
function parseRobots(t) {
  const lines = t.replace(/\r/g, '').split('\n').map(l => l.replace(/#.*$/, '').trim()).filter(l => l);
  const groups = []; let cur = null, lastWasUA = false;
  const extra = {contentSignal: [], contentUsage: []};
  for (const l of lines) {
    const m = l.match(/^([A-Za-z-]+)\s*:\s*(.*)$/); if (!m) continue;
    const k = m[1].toLowerCase(), v = m[2].trim();
    if (k === 'user-agent') { if (!cur || !lastWasUA) { cur = {agents: [], rules: []}; groups.push(cur); } cur.agents.push(v.toLowerCase()); lastWasUA = true; }
    else if (k === 'allow' || k === 'disallow') { if (cur) cur.rules.push([k, v]); lastWasUA = false; }
    else if (k === 'content-signal') { extra.contentSignal.push(v); lastWasUA = false; }
    else if (k === 'content-usage') { extra.contentUsage.push(v); lastWasUA = false; }
    else { lastWasUA = false; }
  }
  const full = g => g.rules.some(([k, v]) => k === 'disallow' && (v === '/' || v === '/*'));
  const any = g => g.rules.some(([k, v]) => k === 'disallow' && v !== '');
  const aiFull = [], aiPartial = [], aiAllow = [];
  let starFull = false, starAny = false;
  for (const g of groups) {
    for (const a of g.agents) {
      const tok = a.split('/')[0].trim();
      if (tok === '*') { if (full(g)) starFull = true; if (any(g)) starAny = true; }
      else if (AI.includes(tok)) { if (full(g)) aiFull.push(tok); else if (any(g)) aiPartial.push(tok); else aiAllow.push(tok); }
    }
  }
  const aiLines = groups.filter(g => g.agents.some(a => AI.includes(a.split('/')[0].trim())))
    .map(g => 'UA: ' + g.agents.join(', ') + ' | ' + g.rules.slice(0, 6).map(r => r[0] + ' ' + r[1]).join('; ')).slice(0, 25);
  return {nGroups: groups.length, aiFull: [...new Set(aiFull)], aiPartial: [...new Set(aiPartial)], aiAllow: [...new Set(aiAllow)],
          starFull, starAny, contentSignal: extra.contentSignal.slice(0, 5), contentUsage: extra.contentUsage.slice(0, 5), aiLines};
}
function hash(s) { let h = 2166136261 >>> 0; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h.toString(16); }
function robotsRec(r) {
  const rec = {status: r.status, memento: r.memento, cap: (r.url.match(/\/web\/(\d{14})/) || [])[1] || null, ct: r.ct.slice(0, 40)};
  if (r.memento && r.status === 200 && !/html/i.test(r.ct) && r.text.length) { Object.assign(rec, parseRobots(r.text)); rec.len = r.text.length; rec.hash = hash(r.text); }
  else if (r.memento && r.status === 200 && /html/i.test(r.ct)) { rec.html = true; }
  return rec;
}
function metaRec(r) {
  const rec = {status: r.status, memento: r.memento, cap: (r.url.match(/\/web\/(\d{14})/) || [])[1] || null};
  if (r.memento) {
    const t = r.text;
    const metas = [...t.matchAll(/<meta\b[^>]*>/gi)].map(m => m[0]).filter(m => /tdm-|noai|noimageai|ai-train|robots/i.test(m)).slice(0, 8).map(s => s.slice(0, 200));
    const links = [...t.matchAll(/<link\b[^>]*rel=["']?tdm[^>]*>/gi)].map(m => m[0].slice(0, 200)).slice(0, 3);
    rec.metas = metas; rec.links = links; rec.h = r.h;
    rec.tdmMeta = metas.some(m => /name=["']?tdm-reservation["']?[^>]*content=["']?1/i.test(m) || /content=["']?1["']?[^>]*name=["']?tdm-reservation/i.test(m));
    rec.noai = metas.some(m => /noai|noimageai/i.test(m));
    rec.tdmHeader = Object.entries(r.h).filter(([k]) => /tdm-reservation/.test(k)).map(([k, v]) => v);
  }
  return rec;
}
async function tdmrep(origin) {
  const host = new URL(origin).host;
  const q = `/cdx/search/cdx?url=${encodeURIComponent(host + '/.well-known/tdmrep.json')}&output=json&from=2025&to=2026&filter=statuscode:200&limit=-3`;
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch(q); if (r.status === 429 || r.status >= 500) { await sleep(4000 * (i + 1)); continue; }
      const j = await r.json().catch(() => []);
      const caps = (j || []).slice(1).map(row => row[1]);
      if (!caps.length) return {caps: []};
      const last = caps[caps.length - 1];
      const rr = await get(`/web/${last}id_/${origin}/.well-known/tdmrep.json`);
      let parsed = null; try { parsed = JSON.parse(rr.text); } catch (e) {}
      return {caps, last, json: parsed ? JSON.stringify(parsed).slice(0, 600) : rr.text.slice(0, 200)};
    } catch (e) { await sleep(3000); }
  }
  return {caps: null};
}
async function one(c, origin) {
  const o = origin.replace(/\/$/, '');
  const [r2, r1] = [await get(`/web/20261014000000id_/${o}/robots.txt`), await get(`/web/20251014000000id_/${o}/robots.txt`)];
  const hp = await get(`/web/20261014000000id_/${o}/`);
  const td = await tdmrep(o);
  return {c, origin: o, t2: robotsRec(r2), t1: robotsRec(r1), home: metaRec(hp), tdmrep: td};
}
let idx = 0;
async function worker() {
  while (idx < ORIGINS.length) {
    const i = idx++; const [c, o] = ORIGINS[i];
    try { P.results[i] = await one(c, o); } catch (e) { P.results[i] = {c, origin: o, error: String(e)}; P.errors++; }
    P.done++; await sleep(600);
  }
}
await Promise.all([worker(), worker(), worker()]);
P.finished = Date.now();
})();
'started'
