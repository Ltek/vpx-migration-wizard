#!/usr/bin/env python3
"""VPX Migration Wizard: the HTML for the Migration guide page (``/guide``)."""

from __future__ import annotations

import json

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VPX Migration Wizard</title>
<style>
  :root { --bg:#0f131a; --card:#171d27; --card2:#121720; --border:#344158; --text:#f0f4f8; --muted:#aab7c9;
          --accent:#6cb6ff; --warn:#f0c14b; --err:#ff7b72; --ok:#56d364; --code:#0b0f15; --btn:#252f40; }
  * { box-sizing:border-box; }
  body { margin:0; padding:20px 20px 80px; background:var(--bg); color:var(--text);
         font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
  a { color:var(--accent); }
  h1 { margin:0 0 4px; font-size:22px; }
  h2 { margin:0; font-size:19px; }
  h3 { margin:0 0 6px; font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
  .muted { color:var(--muted); }
  .small { font-size:13px; }
  code { background:var(--code); padding:1px 5px; border-radius:4px; font-size:13px; word-break:break-all; }
  .topbar { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:14px; align-items:flex-start; }
  /* step bar */
  #bar { display:flex; gap:6px; overflow-x:auto; padding-bottom:6px; margin-bottom:6px; }
  .stepbtn { flex:1 0 128px; min-width:128px; text-align:left; padding:8px 10px; border-radius:10px; background:var(--card);
             border:1px solid var(--border); color:var(--text); cursor:pointer; font:inherit; display:flex; flex-direction:column; gap:3px; }
  .stepbtn:hover { border-color:var(--accent); }
  .stepbtn:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .stepbtn[aria-current=step] { background:#1d2a3f; border-color:var(--accent); box-shadow:0 0 0 1px var(--accent) inset; }
  .stepbtn .t { font-weight:600; font-size:14px; }
  .stepbtn .n { color:var(--muted); font-size:12px; }
  .mark { font-size:12px; font-weight:600; }
  .mark.done { color:var(--ok); } .mark.todo { color:var(--muted); } .mark.attention { color:var(--warn); }
  #progress { font-size:13px; margin:2px 0 8px; }
  #summary-strip { display:flex; flex-wrap:wrap; gap:4px 18px; font-size:13px; padding:8px 12px; background:var(--card2); border:1px solid var(--border); border-radius:8px; margin-bottom:12px; }
  #summary-strip b { color:var(--muted); font-weight:600; }
  #panel { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px 16px 16px; }
  .phead { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  .phead .num { color:var(--muted); font-size:19px; }
  .trio { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; margin:12px 0; }
  .blk { background:var(--card2); border:1px solid var(--border); border-radius:8px; padding:10px 12px; }
  .blk ul { margin:0; padding-left:18px; } .blk li { margin:3px 0; }
  .blk ul.chk { list-style:none; padding-left:0; }
  .blk ul.chk li { display:flex; gap:8px; } .blk ul.chk .mk { width:16px; color:var(--muted); }
  .blk ul.chk li.on .mk { color:var(--ok); font-weight:700; }
  .notice { padding:10px 12px; border-radius:8px; border:1px solid var(--warn); background:#2d2610; margin:10px 0; }
  .nav { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-top:16px; padding-top:12px; border-top:1px solid var(--border); }
  .nav .spacer { flex:1; }
  .decision { border:1px solid var(--border); border-radius:8px; padding:10px 12px; margin:8px 0 12px; background:var(--card2); }
  .cards2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:12px; margin:8px 0 12px; }
  .lcard { display:block; border:1px solid var(--border); border-radius:10px; padding:12px 14px; background:var(--card2); cursor:pointer; }
  .lcard:hover { border-color:var(--accent); }
  .lcard.sel { border-color:var(--accent); box-shadow:0 0 0 1px var(--accent) inset; background:#162033; }
  .lcard h4 { margin:0 0 4px; font-size:17px; }
  .lcard ul { margin:6px 0 0; padding-left:18px; } .lcard li { margin:3px 0; }
  .rec { font-size:11px; padding:1px 8px; border-radius:20px; border:1px solid var(--ok); color:var(--ok); margin-left:6px; vertical-align:middle; }
  .lrow { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin:8px 0; }
  .lrow > span.lab { min-width:150px; }
  .chip { font-size:13px; padding:2px 9px; border-radius:20px; background:var(--btn); border:1px solid var(--border); cursor:pointer; color:var(--text); }
  iframe.legacy { width:100%; min-height:380px; border:1px solid var(--border); border-radius:8px; background:var(--bg); }
  .num { color:var(--muted); min-width:18px; }
  .badge { font-size:12px; padding:2px 9px; border-radius:20px; border:1px solid var(--border); white-space:nowrap; }
  .b-done { color:var(--ok); border-color:var(--ok); }
  .b-todo { color:var(--muted); }
  .b-attention { color:var(--warn); border-color:var(--warn); }
  .body { padding:4px 0 0; }
  .row { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin:8px 0; }
  input[type=text], select, textarea { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:7px 9px; font:inherit; }
  input[type=text] { flex:1; min-width:220px; }
  textarea { width:100%; min-height:44px; }
  button { background:var(--btn); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:7px 13px; cursor:pointer; font:inherit; }
  button:hover { border-color:var(--accent); }
  button.primary { background:#1f6feb; border-color:#1f6feb; }
  button:disabled { opacity:.45; cursor:default; }
  .pill { border-radius:20px; padding:3px 10px; font-size:13px; }
  .pill.active { background:#1f6feb; border-color:#1f6feb; }
  .pills { display:flex; gap:6px; flex-wrap:wrap; margin:6px 0; }
  pre { background:var(--code); border:1px solid var(--border); border-radius:6px; padding:10px; overflow:auto; max-height:360px; white-space:pre-wrap; }
  table { border-collapse:collapse; width:100%; }
  th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--border); vertical-align:top; }
  th { color:var(--muted); font-weight:600; cursor:pointer; white-space:nowrap; }
  .ok { color:var(--ok); } .err { color:var(--err); } .warn { color:var(--warn); }
  .probs { display:flex; flex-wrap:wrap; gap:4px 12px; margin:6px 0; }
  .probs label { font-size:13px; white-space:nowrap; }
  .tag { font-size:12px; padding:1px 7px; border-radius:20px; background:var(--code); border:1px solid var(--border); margin-right:4px; display:inline-block; }
  #banner { display:none; padding:10px 14px; border-radius:8px; margin-bottom:12px; }
  #banner.err { display:block; background:#3b1519; border:1px solid var(--err); }
  #banner.ok { display:block; background:#12301b; border:1px solid var(--ok); }
  #jobbar { display:none; position:fixed; left:0; right:0; bottom:0; background:var(--card); border-top:1px solid var(--border); padding:10px 20px; z-index:5; }
  progress { width:240px; }
  .nm { max-width:340px; }
  @media (max-width:640px) { body { padding:12px 10px 80px; } .stepbtn { flex-basis:104px; min-width:104px; } #panel { padding:10px; } }
</style>
</head>
<body>
<div class="topbar">
  <div>
    <h1>VPX Migration Wizard</h1>
    <div class="muted small">Pick a step to see what to do, what to gather and what to decide. Progress is saved in <code id="statusfile"></code>.</div>
  </div>
  <div class="row"><button id="btn-recheck-all">Re-check everything</button><a href="/legacy" class="small" title="The original three-stage page">Original scan &amp; migrate page</a><button id="btn-quit" title="Stop the wizard's web server">Stop server</button></div>
</div>
<div id="banner"></div>
<nav id="bar" aria-label="Wizard steps"></nav>
<div id="progress" class="muted"></div>
<div id="summary-strip"></div>
<section id="panel" aria-live="polite"></section>
<div id="jobbar"><span id="jobmsg"></span> <progress id="jobprog" max="100" value="0"></progress> <button id="jobcancel">Cancel</button></div>
<script>
const CSRF = "__CSRF__";
let S = null;            // /api/guide/state
let CUR = '';            // the step shown in the panel
let TABLES = [];         // checklist rows
let PROBLEMS = [];
let filter = {result:'all', problem:'', text:'', sort:'name'};
let jobTimer = null;
let frameTimer = null;
let removalResult = null;
let installPlan = null;
let popperPlan = null;
const CABINET_WRITES = new Set(['in-go','st-apply','st-save','pp-apply','pp-hide','pp-restore-go','aud-all']);
const WHERE = {cabinet:'On the cabinet', remote:'Remote (mapped drive)', backup:'Backup copy'};

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url, body) {
  const opts = body === undefined ? {} : {method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':CSRF}, body:JSON.stringify(body)};
  const res = await fetch(url, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('Request failed (' + res.status + ')'));
  return data;
}
function banner(text, kind) {
  const b = document.getElementById('banner');
  b.className = text ? kind : '';
  b.textContent = text || '';
  if (text) window.scrollTo({top:0, behavior:'smooth'});
}
async function guard(fn) { try { banner(''); await fn(); } catch (e) { banner(e.message, 'err'); } }
const fmt = n => { let v = Number(n)||0; for (const u of ['B','KB','MB','GB','TB']) { if (v < 1024 || u === 'TB') return u === 'B' ? Math.round(v)+' B' : v.toFixed(1)+' '+u; v /= 1024; } return n+' B'; };

/* ---------- wizard frame: step bar, summary strip, panel ---------- */
const STATE_LABEL = {done:'Done', todo:'To do', attention:'Needs attention'};
function stateBadge(st) { return {done:['Done','b-done'], todo:['To do','b-todo'], attention:['Needs attention','b-attention']}[st] || [st,'']; }
const stepNo = id => S.steps.findIndex(x => x.id === id) + 1;
const curStep = () => S.steps.find(x => x.id === CUR);

function drawBar() {
  const bar = document.getElementById('bar');
  bar.innerHTML = S.steps.map((s, i) => {
    const mk = s.state === 'done' ? (s.manual ? '\u2713 Done (by you)' : '\u2713 Done') : s.state === 'attention' ? '! Needs attention' : '\u25CB To do';
    return `<button type="button" class="stepbtn" data-id="${s.id}" ${s.id === CUR ? 'aria-current="step"' : ''} title="${esc(s.summary)}">
      <span class="n">Step ${i + 1}</span><span class="t">${esc(s.label)}</span><span class="mark ${s.state}">${mk}</span></button>`;
  }).join('');
  const done = S.steps.filter(s => s.state === 'done').length;
  document.getElementById('progress').textContent = `${done} of ${S.steps.length} steps done`;
  bar.querySelectorAll('.stepbtn').forEach(b => {
    b.addEventListener('click', () => gotoStep(b.dataset.id));
    b.addEventListener('keydown', e => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const all = Array.from(bar.querySelectorAll('.stepbtn')), i = all.indexOf(b) + (e.key === 'ArrowRight' ? 1 : -1);
      if (all[i]) { e.preventDefault(); all[i].focus(); }
    });
  });
}
function drawSummary() {
  const p = S.paths, cfg = S.settings || {}, st = id => (S.steps.find(x => x.id === id) || {});
  const item = (k, v) => `<span><b>${k}:</b> ${v ? esc(v) : '<span class="muted">not set</span>'}</span>`;
  document.getElementById('summary-strip').innerHTML =
    item('Runs', (S.steps.find(x => x.id === 'cabinet') || {}).where_chosen ? WHERE[S.where] : '') + item('10.8 tables', p.source_tables) + item('Install folder', p.vpx109_root) +
    item('Destination', p.dest_tables) + item('Popper', st('popper').state === 'done' ? st('popper').summary : 'not done yet') +
    item('Audit after migration', cfg.audit_after ? 'on' : 'off');
}
async function gotoStep(id) {
  CUR = id;
  api('/api/guide/current', {id}).catch(() => {});
  drawBar(); await drawPanel();
  window.scrollTo({top:0, behavior:'smooth'});
}
function drawTrio() {
  const s = curStep(); if (!s) return;
  const [lab, cls] = stateBadge(s.state);
  document.getElementById('phead').innerHTML = `<span class="num">${stepNo(s.id)}</span><h2>${esc(s.label)}</h2><span class="badge ${cls}">${lab}${s.manual ? ' (by you)' : ''}</span><span class="muted">${esc(s.summary)}</span>`;
  document.getElementById('trio').innerHTML = `
    <div class="blk"><h3>To do</h3><ul class="chk">${s.items.map(i => `<li class="${i.done ? 'on' : ''}"><span class="mk">${i.done ? '\u2713' : '\u25CB'}</span><span>${esc(i.text)}</span></li>`).join('')}</ul></div>
    <div class="blk"><h3>Information to gather</h3><ul>${s.gather.map(t => `<li>${esc(t)}</li>`).join('')}</ul></div>
    <div class="blk"><h3>Decisions</h3><ul>${s.decide.map(t => `<li>${esc(t)}</li>`).join('')}</ul></div>`;
}
async function drawPanel() {
  const s = curStep(), panel = document.getElementById('panel');
  clearInterval(frameTimer);
  const idx = S.steps.indexOf(s), last = idx === S.steps.length - 1;
  panel.innerHTML = `<div class="phead" id="phead"></div>
    ${s.cabinet_only ? `<div class="notice">${S.where === 'remote' ? 'The wizard is running remotely.' : 'The wizard is running on a backup copy.'} This step changes the cabinet itself, so it is switched off here. Do it on the cabinet (run the wizard there), or mark it done below if you did it another way.</div>` : ''}
    <div class="trio" id="trio"></div>
    <div class="body" id="body"></div>
    <div class="nav">
      <button id="nav-back" ${idx === 0 ? 'disabled' : ''}>Back</button>
      <button id="nav-recheck" title="Look at this step again">Re-check</button>
      <span class="spacer"></span>
      <label class="small"><input type="checkbox" id="man" ${s.manual ? 'checked' : ''}> I did this another way: mark it done</label>
      <input type="text" id="man-note" placeholder="Note (optional)" style="flex:0 1 220px;min-width:140px" ${s.manual ? '' : 'disabled'}>
      ${last ? '' : `<button id="nav-next" class="primary" ${s.state === 'done' ? '' : 'disabled'} title="${s.state === 'done' ? '' : 'Finish this step, or mark it done, to go on'}">Next</button>`}
    </div>`;
  drawTrio();
  const note = panel.querySelector('#man-note');
  note.value = s.manual ? s.summary.replace(/^Done \(by you\):?\s*/, '').replace(/\.$/, '') : '';
  panel.querySelector('#nav-back').addEventListener('click', () => gotoStep(S.steps[idx - 1].id));
  panel.querySelector('#nav-recheck').addEventListener('click', () => guard(render));
  const nx = panel.querySelector('#nav-next'); if (nx) nx.addEventListener('click', () => gotoStep(S.steps[idx + 1].id));
  const man = panel.querySelector('#man');
  man.addEventListener('change', () => guard(async () => { await api('/api/guide/manual-done', {id:s.id, value:man.checked, note:note.value}); await render(); }));
  note.addEventListener('blur', () => { if (man.checked) guard(async () => { await api('/api/guide/manual-done', {id:s.id, value:true, note:note.value}); await render(); }); });
  const bodyEl = panel.querySelector('#body');
  if (s.cabinet_only) {   // the server refuses these too; say why instead of failing after the click
    bodyEl.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (b && CABINET_WRITES.has(b.id)) { e.preventDefault(); e.stopPropagation(); banner('This changes the cabinet, so it only works when the wizard runs on the cabinet.', 'err'); }
    }, true);
  }
  await BODY[s.id](s, bodyEl);
}
async function render() {
  S = await api('/api/guide/state');
  PROBLEMS = S.problems;
  document.getElementById('statusfile').textContent = S.status_file;
  if (!CUR || !S.steps.some(s => s.id === CUR)) {
    CUR = S.steps.some(s => s.id === S.current) ? S.current : (S.steps.find(s => s.state !== 'done') || S.steps[0]).id;
  }
  drawBar(); drawSummary(); await drawPanel();
}
/* refresh the bar, summary and the To do list without redrawing the controls (used while a step is a frame) */
async function refreshQuietly() {
  try { S = await api('/api/guide/state'); } catch (e) { return; }
  drawBar(); drawSummary(); drawTrio();
}
function fitFrame(f) {
  const fit = () => { try { const d = f.contentDocument; const h = Math.max(d.body.scrollHeight, d.body.offsetHeight); if (h) f.style.height = Math.max(380, h + 24) + 'px'; } catch (e) {} };
  f.addEventListener('load', () => { fit(); try { new ResizeObserver(fit).observe(f.contentDocument.body); } catch (e) {} });
  clearInterval(frameTimer);
  frameTimer = setInterval(() => { fit(); refreshQuietly(); }, 3000);
}

/* ---------- step bodies ---------- */
const BODY = {};
BODY.before = async (s, el) => {
  el.innerHTML = `<p>Back up the whole cabinet first (the VPX 10.8 folder, PinUPSystem, DirectOutput and the new install folder). Hardlinks mean a backup tool may store linked files twice; that is fine.</p>
    <label><input type="checkbox" id="tick-backup" ${s.backup ? 'checked' : ''}> I have a full backup</label>
    <p class="muted small">Close VPX and Popper before installing. The wizard checks this itself.</p>`;
  el.querySelector('#tick-backup').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'backup', value:e.target.checked}); await render(); }));
};
BODY.cabinet = async (s, el) => {
  const cfg = S.settings || {}, w = s.where_chosen ? S.where : '';
  el.innerHTML = `<div class="decision"><h3>Where is the wizard running?</h3>
    <label><input type="radio" name="where" value="cabinet" ${w === 'cabinet' ? 'checked' : ''}> <strong>On the cabinet</strong> (normal; every step works)</label><br>
    <label><input type="radio" name="where" value="remote" ${w === 'remote' ? 'checked' : ''}> <strong>On this PC</strong>, with the cabinet on a mapped drive or share (scan, report and stage tables; the steps that change the cabinet are switched off)</label><br>
    <label><input type="radio" name="where" value="backup" ${w === 'backup' ? 'checked' : ''}> <strong>On a backup copy</strong> of the cabinet (same limits as remote)</label>
    ${w ? '' : '<div class="small warn">Choose one to finish this step. Until you do, the wizard assumes it runs on the cabinet.</div>'}
    <div id="remote-map" style="display:${w === 'remote' || w === 'backup' ? 'block' : 'none'}">
      <p class="small muted">Enter the drive in the <em>Scan root</em> field below (for example <code>Z:\\</code>). The two fields here tell the wizard how the cabinet names the same folders, so the Popper values it shows use the cabinet's own paths.</p>
      <div class="row"><span style="min-width:200px">Drive as seen from this PC</span><input type="text" id="rm-local" placeholder="Z:\\" value="${esc(cfg.remote_local || '')}"></div>
      <div class="row"><span style="min-width:200px">Same folder on the cabinet</span><input type="text" id="rm-cab" placeholder="C:\\" value="${esc(cfg.remote_cabinet || '')}"></div>
      <p class="small warn">Hardlinks do not work across a share: use Copy. Do not change Popper's database over the network while Popper runs.</p>
    </div></div>
    <div class="row"><label><input type="checkbox" id="cab-nopop" ${s.items[2] && s.items[2].done && !S.paths.source_popper_db ? 'checked' : ''}> I don't use PinUP Popper</label></div>
    <p class="muted small">Press <strong>Auto-Discover</strong> in the box below, check each folder, then continue to the next step.</p>
    <iframe class="legacy" id="legacy-frame" title="Cabinet folders" src="/legacy?embed=1&section=paths"></iframe>`;
  const setting = (key, value) => guard(async () => { await api('/api/guide/setting', {key, value}); await render(); });
  el.querySelectorAll('input[name=where]').forEach(r => r.addEventListener('change', () => setting('where', r.value)));
  el.querySelector('#cab-nopop').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_skip', value:e.target.checked}); await render(); }));
  for (const [id, key] of [['rm-local', 'remote_local'], ['rm-cab', 'remote_cabinet']]) {
    const inp = el.querySelector('#' + id);
    inp.addEventListener('change', () => guard(async () => { await api('/api/guide/setting', {key, value:inp.value}); }));
  }
  fitFrame(el.querySelector('#legacy-frame'));
};
const KIND_LABEL = {unified:'Unified', default:'Default'};
let LAYOUT = {vals:null, kind:'', timer:null};
BODY.layout = async (s, el) => {
  const det = await api('/api/guide/layout-detect', {});
  const chosen = S.layout && S.layout.kind ? S.layout : null;
  if (!LAYOUT.vals) {
    LAYOUT.vals = {unified:{root:det.unified.root, tables:det.unified.tables}, default:{root:det.default.root, tables:det.default.tables}};
    if (chosen) LAYOUT.vals[chosen.kind] = {root:chosen.root, tables:chosen.tables};
    LAYOUT.kind = (chosen && chosen.kind) || det.recommended;
  }
  const rec = k => k === det.recommended ? '<span class="rec">Suggested for you</span>' : '';
  el.innerHTML = `
    <div class="decision"><h3>What the wizard found on this PC</h3><ul style="margin:0;padding-left:18px">${det.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>
      <p class="small muted" style="margin:8px 0 0">${esc(det.why)}</p></div>
    <p><strong>Which folder structure do you want for VPX 10.9?</strong> Nothing is created or moved by this step, and your 10.8 files are never touched.</p>
    <div class="cards2">
      <label class="lcard" data-kind="default"><input type="radio" name="lk" value="default"> <h4 style="display:inline">Default${rec('default')}</h4>
        <div class="muted small">VPX's own layout, the one its authors recommend.</div>
        <ul><li>The program sits in a folder of its own (any folder you choose).</li>
          <li>Settings live in <code>%APPDATA%\\VPinballX\\10.9</code>, VPX's standard place.</li>
          <li>Tables live in a folder you choose.</li>
          <li>VPX starts with no extra options, so any tool can launch it.</li></ul></label>
      <label class="lcard" data-kind="unified"><input type="radio" name="lk" value="unified"> <h4 style="display:inline">Unified${rec('unified')}</h4>
        <div class="muted small">Everything under one top-level folder.</div>
        <ul><li>Program, <code>Settings\\10.9</code> and <code>Tables</code> all inside one folder.</li>
          <li>One folder to back up or copy to another PC.</li>
          <li>Started with <code>-PrefPath</code>: the wizard writes <code>VPinballX.cmd</code> and the Popper launch line for you.</li>
          <li>This is <em>not</em> the old "legacy" layout VPX discourages: every table still gets its own folder and settings stay per version.</li></ul></label>
    </div>
    <div class="decision" id="lay-fields"></div>
    <div id="lay-preview"></div>
    <div class="row"><button id="lay-use" class="primary" disabled>Use this layout</button><span id="lay-msg" class="muted small"></span></div>
    <p class="muted small">You can change the folders later. If VPX is already installed, a new choice does not move it: the next install goes to the new folders and you move or delete the old ones yourself.</p>`;
  const fields = el.querySelector('#lay-fields');
  const drawFields = () => {
    const v = LAYOUT.vals[LAYOUT.kind], sug = det[LAYOUT.kind];
    const chip = (k, val) => val && val !== v[k] ? `<button type="button" class="chip" data-fill="${k}" data-v="${esc(val)}">Use ${esc(val)}</button>` : '';
    fields.innerHTML = LAYOUT.kind === 'default' ? `
      <h3>Folders for the Default layout</h3>
      <div class="lrow"><span class="lab">Program folder</span><input type="text" id="lf-root" value="${esc(v.root)}"> ${chip('root', sug.root)}</div>
      <div class="lrow"><span class="lab">Tables folder</span><input type="text" id="lf-tables" value="${esc(v.tables)}"> ${chip('tables', sug.tables)}</div>
      <div class="small muted">Type any folder you like. A different drive is allowed: the table step then uses Copy instead of Hardlink.</div>` : `
      <h3>Folder for the Unified layout</h3>
      <div class="lrow"><span class="lab">Top-level folder</span><input type="text" id="lf-root" value="${esc(v.root)}"> ${chip('root', sug.root)}</div>
      <div class="small muted">Tables will be in <code>&lt;folder&gt;\\Tables</code> and settings in <code>&lt;folder&gt;\\Settings\\10.9</code>. Type any folder you like; a different drive from your 10.8 tables means Copy instead of Hardlink.</div>`;
    fields.querySelectorAll('input[type=text]').forEach(inp => inp.addEventListener('input', () => {
      v.root = fields.querySelector('#lf-root').value; if (LAYOUT.kind === 'default') v.tables = fields.querySelector('#lf-tables').value;
      schedule();
    }));
    fields.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => { v[c.dataset.fill] = c.dataset.v; drawFields(); preview(); }));
  };
  const paintKind = () => {
    el.querySelectorAll('.lcard').forEach(c => { c.classList.toggle('sel', c.dataset.kind === LAYOUT.kind); c.querySelector('input').checked = c.dataset.kind === LAYOUT.kind; });
  };
  const preview = async () => {
    const v = LAYOUT.vals[LAYOUT.kind];
    const r = await api('/api/guide/layout-check', {kind:LAYOUT.kind, root:v.root, tables:v.tables});
    const hl = r.hardlink === true ? '<span class="ok">Hardlinks are possible: the tables stay on the same drive as your 10.8 tables.</span>'
      : r.hardlink === false ? '<span class="warn">Different drive: the table step will use Copy.</span>' : '<span class="muted">Hardlinks: the wizard cannot tell for these folders.</span>';
    el.querySelector('#lay-preview').innerHTML = `<div class="decision"><h3>What this layout looks like</h3>
      <pre>${esc(r.tree.join('\n'))}</pre>
      ${r.launch ? `<div class="small">Popper / launch line: <code>${esc(r.launch)}</code></div>` : ''}
      <div class="small">Settings: <code>${esc(r.settings)}</code></div>
      <div class="small">${hl}${r.free_gb != null ? ` Free space there: ${r.free_gb} GB.` : ''}</div>
      ${r.errors.map(e => `<div class="err">${esc(e)}</div>`).join('')}${r.warnings.map(w => `<div class="warn">${esc(w)}</div>`).join('')}</div>`;
    el.querySelector('#lay-use').disabled = !r.ok;
    const cur = S.layout && S.layout.kind === LAYOUT.kind && S.layout.root === v.root.trim() && (LAYOUT.kind === 'unified' || S.layout.tables === v.tables.trim());
    el.querySelector('#lay-msg').textContent = cur ? 'This is your current layout.' : '';
  };
  const schedule = () => { clearTimeout(LAYOUT.timer); LAYOUT.timer = setTimeout(() => guard(preview), 350); };
  el.querySelectorAll('.lcard').forEach(c => c.addEventListener('click', e => { if (e.target.tagName === 'INPUT') return; LAYOUT.kind = c.dataset.kind; paintKind(); drawFields(); preview(); }));
  el.querySelectorAll('input[name=lk]').forEach(r => r.addEventListener('change', () => { LAYOUT.kind = r.value; paintKind(); drawFields(); preview(); }));
  el.querySelector('#lay-use').addEventListener('click', () => guard(async () => {
    const v = LAYOUT.vals[LAYOUT.kind];
    await api('/api/guide/layout-set', {kind:LAYOUT.kind, root:v.root, tables:v.tables});
    LAYOUT.vals = null;
    banner('Layout saved: ' + KIND_LABEL[LAYOUT.kind] + '. Nothing was created or moved.', 'ok');
    await render();
  }));
  paintKind(); drawFields(); await preview();
};

BODY.install = async (s, el) => {
  const lay = S.layout && S.layout.root ? S.layout : null;
  const root = lay ? lay.root : (S.paths.vpx109_root || '');
  const kind = lay ? lay.kind : (S.layout_kind || 'unified');
  el.innerHTML = `<div class="decision"><h3>Your layout</h3>
      ${root ? `<p style="margin:0"><strong>${KIND_LABEL[kind]}</strong>: program in <code>${esc(root)}</code>${kind === 'default' ? `, settings in <code>%APPDATA%\\VPinballX\\10.9</code>, tables in <code>${esc(S.paths.dest_tables)}</code>` : `, settings in <code>Settings\\10.9</code>, tables in <code>Tables</code>`}.</p>`
        : '<p class="warn" style="margin:0">Choose your layout first (step 3).</p>'}
      <div class="row"><button id="in-change">${root ? 'Change layout' : 'Choose layout'}</button></div></div>
    <h3>The VPX 10.9 release zip</h3>
    <p class="small muted">VPX 10.9 for Windows is a ZIP, not an installer (no EXE or MSI). The wizard unpacks it into your layout, keeps your settings and tables on updates, and puts the old program in <code>_previous</code>.
      Use the file named <code>VPinballX-10.9.…-windows-x64-Release.zip</code> (the BGFX 64-bit build). The "Legacy" zips are the old editor builds and are refused.</p>
    <div class="decision" id="rel-box"><span class="muted">Looking up the newest 10.9 release on GitHub...</span></div>
    <div class="row"><span style="min-width:120px">Release zip</span><input type="text" id="in-zip" placeholder="C:\\Users\\you\\Downloads\\VPinballX-10.9.0-...-windows-x64-Release.zip" value="${esc(S.zip_path || '')}"></div>
    <div class="row"><button id="in-preview" ${root ? '' : 'disabled'}>Preview</button>
      <label><input type="checkbox" id="in-confirm"> I reviewed the plan</label>
      <button id="in-go" class="primary" disabled>Install / update</button></div>
    <div id="in-plan"></div>`;
  el.querySelector('#in-change').addEventListener('click', () => gotoStep('layout'));
  const go = el.querySelector('#in-go'), conf = el.querySelector('#in-confirm');
  conf.addEventListener('change', () => go.disabled = !(conf.checked && installPlan && installPlan.ok));
  const payload = () => ({root, zip_path: el.querySelector('#in-zip').value.trim(), verify:true});
  el.querySelector('#in-preview').addEventListener('click', () => guard(async () => {
    installPlan = await api('/api/guide/install-plan', payload());
    renderInstallPlan(el.querySelector('#in-plan'));
    go.disabled = !(conf.checked && installPlan.ok);
  }));
  go.addEventListener('click', () => guard(async () => {
    await api('/api/guide/install-execute', Object.assign(payload(), {confirm:true}));
    watchJob(async () => { await render(); });
  }));
  if (installPlan) renderInstallPlan(el.querySelector('#in-plan'));
  api('/api/guide/release-info', {}).then(r => {
    const box = el.querySelector('#rel-box'); if (!box) return;
    if (r.error) { box.innerHTML = `<span class="warn">${esc(r.error)}</span> <a href="https://github.com/vpinball/vpinball/releases" target="_blank" rel="noopener">Open the releases page</a>`; return; }
    box.innerHTML = `<div>Newest on GitHub: <strong>${esc(r.name || r.tag)}</strong> ${r.prerelease ? '<span class="badge b-attention">pre-release (beta)</span>' : ''} <span class="muted">${esc(r.published)}</span></div>
      <div class="small">File: <code>${esc(r.asset)}</code> (${fmt(r.size)})${r.sha256 ? ` &middot; SHA-256 <code>${esc(r.sha256.slice(0, 16))}&hellip;</code>` : ''}</div>
      <div class="row"><button id="rel-dl" class="primary">Download it for me</button>
        <a href="${esc(r.page)}" target="_blank" rel="noopener">Open the release page</a>
        <span class="small muted">It goes to your Downloads folder and is checked against the checksum GitHub lists.</span></div>`;
    box.querySelector('#rel-dl').addEventListener('click', () => guard(async () => { await api('/api/guide/download', {}); watchJob(async () => { installPlan = null; await render(); }); }));
  }).catch(() => {});
};
let planFilter = 'all', planText = '';
function renderInstallPlan(el) {
  const pl = installPlan;
  const acts = ['all', ...Array.from(new Set(pl.rows.map(r => r.action)))];
  const rows = pl.rows.filter(r => (planFilter === 'all' || r.action === planFilter) && (!planText || (r.path + ' ' + r.note).toLowerCase().includes(planText)));
  el.innerHTML = `<div>${pl.version ? `Release <strong>${esc(pl.version)}</strong> (${pl.update ? 'update' : 'new install'}).` : ''}
      ${pl.sha256 ? `<div class="small muted">Zip SHA-256 <code>${esc(pl.sha256)}</code>: compare it with the one GitHub lists next to the download.</div>` : ''}</div>
    ${pl.checksum ? `<div class="small ${pl.checksum.status === 'match' ? 'ok' : pl.checksum.status === 'mismatch' ? 'err' : 'muted'}">Checksum: ${esc(pl.checksum.text)}</div>` : ''}
    ${pl.errors.map(e => `<div class="err">Error: ${esc(e)}</div>`).join('')}
    ${pl.warnings.map(w => `<div class="warn">Warning: ${esc(w)}</div>`).join('')}
    <div class="pills">${acts.map(a => `<button class="pill ${planFilter === a ? 'active' : ''}" data-a="${esc(a)}">${esc(a)}${a === 'all' ? ' (' + pl.rows.length + ')' : ' (' + pl.rows.filter(r => r.action === a).length + ')'}</button>`).join('')}
      <input type="text" id="plan-search" placeholder="Search" value="${esc(planText)}" style="flex:0 1 200px;min-width:120px"></div>
    <details ${pl.rows.length < 25 || planFilter !== 'all' ? 'open' : ''}><summary>${rows.length} plan row(s)</summary>
    <table><tbody>${rows.map(r => `<tr><td><span class="tag">${esc(r.action)}</span></td><td><code>${esc(r.path)}</code><div class="muted small">${esc(r.note)}</div></td></tr>`).join('')}</tbody></table></details>`;
  el.querySelectorAll('.pill').forEach(b => b.addEventListener('click', () => { planFilter = b.dataset.a; renderInstallPlan(el); }));
  const sb = el.querySelector('#plan-search');
  sb.addEventListener('input', () => { planText = sb.value.toLowerCase(); renderInstallPlan(el); const n = el.querySelector('#plan-search'); n.focus(); n.setSelectionRange(n.value.length, n.value.length); });
}

BODY.settings = async (s, el) => {
  el.innerHTML = `<p>${esc(s.summary)}</p>
    <div class="decision"><h3>First start of VPX 10.9</h3><p class="small" style="margin:0">The first time VPX 10.9 starts it shows its own setup wizard (display mode, which screen is which, cabinet size, table folders) and can import settings from an earlier install. Start it once from ${S.layout_kind === 'default' ? 'its exe or the Desktop shortcut' : '<code>VPinballX.cmd</code> or the Desktop shortcut'}, finish that setup (or dismiss it with "Don't ask again"), close VPX, then run the Health Check here.</p></div>
    <div class="row"><button id="st-check">Run the Health Check</button></div><div id="st-out"></div>`;
  el.querySelector('#st-check').addEventListener('click', () => guard(async () => {
    const res = await api('/api/check-vpx109-ini', {ini_path:'', paths:{vpx109_root:S.paths.vpx109_root, vpx109_pref_path:S.paths.vpx109_pref_path}});
    renderHealth(el.querySelector('#st-out'), res.vpx109_ini_check);
  }));
};
function renderHealth(el, chk) {
  if (!chk) { el.innerHTML = '<p class="muted">No result.</p>'; return; }
  const warns = (chk.warnings || []).map(w => `<div class="warn">Warning: ${esc(w)}</div>`).join('');
  if (!chk.exists) { el.innerHTML = `${warns}<p class="warn">No VPinballX.ini found at <code>${esc(chk.ini_path || chk.pref_ini || '')}</code>. Install VPX 10.9 (step 3) and start it once.</p>`; return; }
  const fixes = (chk.fixes || []).filter(f => f.needs_fix);
  el.innerHTML = `${warns}<p><code>${esc(chk.ini_path)}</code></p>
    ${chk.can_save_to_pref ? `<div class="row"><button id="st-save">Save this file as ${esc(chk.pref_ini)}</button></div>` : ''}
    ${fixes.length ? `<p>${fixes.length} recommended fix(es). A timestamped backup is made first.</p>
      <div class="pills">${fixes.map(f => `<label><input type="checkbox" class="fixchk" data-id="${esc(f.id)}" ${f.tier === 1 ? 'checked' : ''}> ${esc(f.title)}</label>`).join('')}</div>
      <button id="st-apply" class="primary">Apply selected fixes</button>` : '<p class="ok">Nothing to fix.</p>'}`;
  const apply = el.querySelector('#st-apply');
  if (apply) apply.addEventListener('click', () => guard(async () => {
    const ids = Array.from(el.querySelectorAll('.fixchk:checked')).map(c => c.dataset.id);
    const res = await api('/api/fix-vpx109-ini', {ini_path: chk.ini_path, fix_ids: ids});
    banner(res.message || 'Updated.', 'ok'); await render();
  }));
  const save = el.querySelector('#st-save');
  if (save) save.addEventListener('click', () => guard(async () => { const r = await api('/api/save-ini-to-pref', {paths:{vpx109_root:S.paths.vpx109_root, vpx109_pref_path:S.paths.vpx109_pref_path}}); banner('Saved ' + r.saved_to, 'ok'); await render(); }));
}

BODY.popper = async (s, el) => {
  el.innerHTML = `<p>${esc(s.summary)}</p>
    <label><input type="radio" name="pm" value="manual" checked> Manual: show me the values, I enter them in Popper's setup</label><br>
    <label><input type="radio" name="pm" value="auto"> Backup + auto-update: the wizard backs up <code>PUPDatabase.db</code> and adds / updates one emulator row</label>
    <div class="row"><button id="pp-show">Show</button></div><div id="pp-out"></div>
    <hr><div class="row"><label><input type="checkbox" id="pp-manual-done"> I added the emulator by hand</label>
    <label><input type="checkbox" id="pp-skip"> I don't use Popper</label></div>
    <div class="row"><button id="pp-hide">Hide the old 10.8 emulator in Popper</button>
      <span class="muted small">Only when you no longer launch 10.8 from Popper. Backs up the database first; sets the emulator to hidden, nothing is deleted.</span></div>
    <div class="row"><input type="text" id="pp-restore" placeholder="Backup file to restore (PUPDatabase.db.bak-...)"><button id="pp-restore-go">Restore Popper database</button></div>
    <div class="muted small">Restoring needs Popper closed; the file it replaces is kept.</div>`;
  const mode = () => el.querySelector('input[name=pm]:checked').value;
  el.querySelector('#pp-show').addEventListener('click', () => guard(async () => {
    const out = el.querySelector('#pp-out');
    if (mode() === 'manual') {
      const r = await api('/api/guide/popper-manual', {});
      out.innerHTML = '<p>In Popper: Setup &rarr; Emulators &rarr; add:</p><table><tbody>' + Object.entries(r.values).map(([k, v]) => `<tr><td>${esc(k)}</td><td><code>${esc(v)}</code></td></tr>`).join('') + '</tbody></table><p class="muted small">Then Games Manager &rarr; Scan for new games on the new emulator.</p>';
    } else {
      popperPlan = await api('/api/guide/popper-plan', {});
      out.innerHTML = `<pre>${esc(popperPlan.text)}</pre>` + (popperPlan.can_auto ? `<div class="row"><label><input type="checkbox" id="pp-confirm"> I reviewed the before/after</label><button id="pp-apply" class="primary" disabled>Back up and write</button></div>` : '<p class="warn">Not automatic here; use the manual values.</p>');
      const c = out.querySelector('#pp-confirm'), a = out.querySelector('#pp-apply');
      if (c) { c.addEventListener('change', () => a.disabled = !c.checked);
        a.addEventListener('click', () => guard(async () => { const r = await api('/api/guide/popper-apply', {confirm:true, digest:popperPlan.digest}); banner(r.message, 'ok'); await render(); })); }
    }
  }));
  el.querySelector('#pp-manual-done').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_manual', value:e.target.checked}); await render(); }));
  el.querySelector('#pp-skip').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_skip', value:e.target.checked}); await render(); }));
  el.querySelector('#pp-hide').addEventListener('click', () => guard(async () => {
    if (!confirm('Hide the 10.8 Visual Pinball emulator in Popper? Popper must be closed. A backup is made first.')) return;
    const r = await api('/api/guide/popper-hide-old', {confirm:true}); banner('Hidden: ' + r.hidden.join(', ') + '. Backup: ' + r.backup, 'ok');
  }));
  el.querySelector('#pp-restore-go').addEventListener('click', () => guard(async () => {
    const f = el.querySelector('#pp-restore').value.trim();
    if (!f || !confirm('Put this backup back as PUPDatabase.db?')) return;
    const r = await api('/api/guide/popper-restore', {file:f}); banner('Restored. The file it replaced is kept as ' + r.kept, 'ok'); await render();
  }));
};

BODY.migrate = async (s, el) => {
  const remote = S.where !== 'cabinet';
  el.innerHTML = `<p class="muted small">Scan, choose the tables, then migrate. Tables go to <code>${esc(S.paths.dest_tables || '(set the destination below)')}</code>.
    Hardlink caution: a linked file is one file while 10.8 and 10.9 both exist. Do not edit a linked file in place with another tool (backglass editor, PuP-pack editor, a text editor on a .vbs); replace it instead.</p>
    ${(s.notes || []).map(n => `<div class="notice">${esc(n)}</div>`).join('')}
    ${remote ? '<div class="notice">Remote or backup run: use <strong>Copy</strong>, and a destination folder on this PC. Then copy the finished <code>Tables</code> folder onto the cabinet and do the install, settings and Popper steps there. Hardlinks need one local NTFS drive.</div>' : ''}
    <iframe class="legacy" id="legacy-frame" title="Scan and migrate" src="/legacy?embed=1&section=migrate"></iframe>`;
  fitFrame(el.querySelector('#legacy-frame'));
};

/* ---------- table checklist ---------- */
BODY.test = async (s, el) => {
  const res = await api('/api/guide/tables');
  TABLES = res.tables;
  el.innerHTML = `<p>${esc(s.summary)}</p><p class="muted small"><strong>Audit</strong> runs VPX 10.9's own static check (<code>-Audit</code>) on each table without playing it, so scripts, sounds and settings problems show up before you sit at the cabinet. It cannot see ROM, backglass, PuP, DOF or display problems: those still need a real play. Close VPX and Popper first. Try one table with its <em>Audit</em> button before you run <em>Audit all tables</em>; an audit that does not finish is ended after two minutes and shown as Timed out.</p><label class="small"><input type="checkbox" id="aud-after" ${(S.settings || {}).audit_after ? 'checked' : ''}> Audit new tables automatically after a migration (needs VPX 10.9 installed and VPX / Popper closed)</label><div id="tbl-ctl"></div><div id="tbl"></div>`;
  el.querySelector('#aud-after').addEventListener('change', e => guard(async () => { await api('/api/guide/setting', {key:'audit_after', value:e.target.checked}); }));
  drawChecklist(el);
};
function auditText(a) {
  if (!a) return 'Not audited';
  if (a.status === 'timeout') return 'Timed out';
  if (a.status === 'failed') return 'Failed';
  if (!a.errors && !a.warnings) return 'Clean';
  return `${a.errors} error${a.errors === 1 ? '' : 's'} \u00b7 ${a.warnings} warning${a.warnings === 1 ? '' : 's'}`;
}
function auditKey(a) { return !a ? 'notaudited' : a.status === 'timeout' ? 'timeout' : a.status === 'failed' ? 'failed' : (a.errors ? 'auderr' : (a.warnings ? 'audwarn' : 'clean')); }
function matches(r) {
  if (filter.result !== 'all') {
    const f = filter.result;
    if (f === 'untested' && r.result) return false;
    if (f === 'playednm' && !(r.played && !r.result)) return false;
    if (f === 'pass' && r.result !== 'pass') return false;
    if (f === 'fail' && r.result !== 'fail') return false;
    if (f === 'notes' && !r.note) return false;
    if (f === 'differs' && !r.differs.length) return false;
    if (['auderr','audwarn','clean','notaudited','timeout'].includes(f) && auditKey(r.audit) !== f) return false;
  }
  if (filter.problem && !r.problems.includes(filter.problem)) return false;
  if (filter.text && !(r.stem + ' ' + r.note).toLowerCase().includes(filter.text)) return false;
  return true;
}
function drawChecklist(root) {
  const count = fn => TABLES.filter(fn).length;
  const F = [['all','All',TABLES.length], ['untested','Not tested',count(r => !r.result)], ['playednm','Played, not marked',count(r => r.played && !r.result)],
    ['pass','Pass',count(r => r.result === 'pass')], ['fail','Fail',count(r => r.result === 'fail')], ['notes','Has notes',count(r => r.note)], ['differs','Differs from 10.8',count(r => r.differs.length)],
    ['auderr','Audit errors',count(r => auditKey(r.audit) === 'auderr')], ['audwarn','Audit warnings',count(r => auditKey(r.audit) === 'audwarn')],
    ['clean','Clean',count(r => auditKey(r.audit) === 'clean')], ['notaudited','Not audited',count(r => auditKey(r.audit) === 'notaudited')], ['timeout','Timed out',count(r => auditKey(r.audit) === 'timeout')]];
  const probCounts = PROBLEMS.map(p => [p, TABLES.filter(r => r.problems.includes(p.id)).length]).filter(x => x[1] > 0);
  const failSummary = probCounts.length ? `Fail: ${count(r => r.result === 'fail')} \u00b7 ` + probCounts.map(([p, n]) => `<a href="#" class="pf" data-p="${p.id}">${esc(p.label)} ${n}</a>`).join(' \u00b7 ') : '';
  root.querySelector('#tbl-ctl').innerHTML = `
    <div class="row"><input type="text" id="tbl-search" placeholder="Search table name or note" value="${esc(filter.text)}" style="flex:0 1 280px">
      <select id="tbl-sort"><option value="name">Sort by name</option><option value="played">Sort by last played</option><option value="result">Sort by result</option></select>
      <button id="aud-all">Audit all tables</button><button id="aud-cancel" style="display:none">Cancel</button><a href="/api/guide/export.csv" download="table-checklist.csv"><button type="button">Export CSV</button></a></div>
    <div class="pills">${F.map(([k, l, n]) => `<button class="pill ${filter.result === k ? 'active' : ''}" data-f="${k}">${l} (${n})</button>`).join('')}</div>
    <div class="pills">${PROBLEMS.map(p => `<button class="pill ${filter.problem === p.id ? 'active' : ''}" data-p="${p.id}">${esc(p.label)} (${TABLES.filter(r => r.problems.includes(p.id)).length})</button>`).join('')}</div>
    <div class="small muted">${failSummary}</div>`;
  const sel = root.querySelector('#tbl-sort'); sel.value = filter.sort;
  sel.addEventListener('change', () => { filter.sort = sel.value; drawChecklist(root); });
  const search = root.querySelector('#tbl-search');
  search.addEventListener('input', () => { filter.text = search.value.toLowerCase(); drawRows(root); });
  root.querySelectorAll('.pill[data-f]').forEach(b => b.addEventListener('click', () => { filter.result = b.dataset.f; drawChecklist(root); }));
  root.querySelectorAll('.pill[data-p]').forEach(b => b.addEventListener('click', () => { filter.problem = filter.problem === b.dataset.p ? '' : b.dataset.p; drawChecklist(root); }));
  root.querySelectorAll('a.pf').forEach(a => a.addEventListener('click', e => { e.preventDefault(); filter.problem = a.dataset.p; drawChecklist(root); }));
  root.querySelector('#aud-all').addEventListener('click', () => guard(async () => { await api('/api/guide/audit-run', {stems:null}); watchJob(async () => { await render(); }); }));
  root.querySelector('#aud-cancel').addEventListener('click', () => api('/api/guide/job-cancel', {}));
  drawRows(root);
}
function drawRows(root) {
  let rows = TABLES.filter(matches);
  const key = filter.sort;
  rows.sort((a, b) => key === 'played' ? String(b.last_run).localeCompare(String(a.last_run)) : key === 'result' ? String(a.result).localeCompare(String(b.result)) : a.stem.localeCompare(b.stem, undefined, {sensitivity:'base'}));
  root.querySelector('#tbl').innerHTML = `<table><thead><tr><th>Table</th><th>Played in 10.9</th><th>Result</th><th>Audit</th><th>Notes</th></tr></thead><tbody>${rows.map(r => `
    <tr data-stem="${esc(r.stem)}"><td class="nm"><strong>${esc(r.stem)}</strong>${r.differs.length ? `<div class="small warn" title="${esc(r.differs.join(', '))}">10.8 and 10.9 differ</div>` : ''}${r.problems.map(pid => `<span class="tag">${esc((PROBLEMS.find(p => p.id === pid) || {label:pid}).label)}</span>`).join('')}</td>
      <td>${r.played ? `<span class="ok">Played</span><div class="small muted">${esc(r.last_run)}${r.run_count ? ' \u00b7 ' + r.run_count + '\u00d7' : ''}</div>` : (r.result ? '' : '<span class="muted">Not played</span>')}${r.played && !r.result ? '<div class="small warn">not marked</div>' : ''}</td>
      <td><button class="pf-btn ${r.result === 'pass' ? 'primary' : ''}" data-r="pass">Pass</button> <button class="pf-btn ${r.result === 'fail' ? 'primary' : ''}" data-r="fail">Fail</button> ${r.result ? '<button class="pf-btn" data-r="">Clear</button>' : '<span class="muted small">Not tested</span>'}</td>
      <td>${r.audit && r.audit.log ? `<details><summary>${esc(auditText(r.audit))}</summary><pre>${esc((r.audit.findings || []).join('\n') || 'No findings.')}</pre><div class="small muted">Full log: <code>${esc(r.audit.log)}</code></div></details>` : esc(auditText(r.audit))}
        <button class="aud-one small" data-s="${esc(r.stem)}">Audit</button></td>
      <td><details ${r.result === 'fail' || r.problems.length ? 'open' : ''}><summary class="small">${r.note ? esc(r.note.slice(0, 40)) : 'Problems and note'}</summary>
        <div class="probs">${PROBLEMS.map(p => `<label title="${esc(p.hint)}"><input type="checkbox" class="pchk" data-id="${p.id}" ${r.problems.includes(p.id) ? 'checked' : ''}> ${esc(p.label)}</label>`).join('')}</div>
        <textarea class="note" placeholder="Note">${esc(r.note)}</textarea></details></td></tr>`).join('') || '<tr><td colspan="5" class="muted">Nothing matches.</td></tr>'}</tbody></table>`;
  root.querySelectorAll('#tbl tr[data-stem]').forEach(tr => {
    const stem = tr.dataset.stem;
    const row = () => TABLES.find(r => r.stem === stem);
    const save = async body => { const res = await api('/api/guide/table-result', Object.assign({stem}, body)); Object.assign(row(), res.row, {problems: res.row.problems || []}); };
    tr.querySelectorAll('.pf-btn').forEach(b => b.addEventListener('click', () => guard(async () => { await save({result:b.dataset.r}); drawChecklist(root.closest('.body') || document); })));
    tr.querySelectorAll('.pchk').forEach(c => c.addEventListener('change', () => guard(async () => {
      const ids = Array.from(tr.querySelectorAll('.pchk:checked')).map(x => x.dataset.id);
      const keep = (row().problems || []).filter(p => !PROBLEMS.some(q => q.id === p)); // unknown ids stay
      await save({problems: ids.concat(keep)}); drawChecklist(root.closest('.body') || document);
    })));
    const note = tr.querySelector('.note');
    note.addEventListener('blur', () => { if (note.value !== row().note) guard(async () => { await save({note: note.value}); }); });
    tr.querySelector('.aud-one').addEventListener('click', () => guard(async () => { await api('/api/guide/audit-run', {stems:[stem]}); watchJob(async () => { await render(); }); }));
  });
}

/* ---------- remove check ---------- */
BODY.remove = async (s, el) => {
  el.innerHTML = `<p>Read-only: nothing is moved or deleted. It tells you whether deleting the 10.8 folder would lose or break anything. You delete the folder yourself.</p>
    <div class="row"><button id="rm-run" class="primary">Run the check</button></div><div id="rm-out"></div>
    <p class="muted small">Tip: rename the folder first (for example <em>Visual Pinball (old)</em>), play for a while, then delete it. Renaming back undoes it.</p>`;
  el.querySelector('#rm-run').addEventListener('click', () => guard(async () => { await api('/api/guide/removal-check', {}); watchJob(async () => { removalResult = await api('/api/guide/removal-result'); await render(); }); }));
  if (!removalResult) removalResult = await api('/api/guide/removal-result').catch(() => null);
  if (removalResult && removalResult.verdict) drawRemoval(el.querySelector('#rm-out'), removalResult);
};
function drawRemoval(el, r) {
  const sec = (title, n, inner, open) => `<details ${open ? 'open' : ''}><summary><strong>${esc(title)}</strong> <span class="muted">(${n})</span></summary>${inner}</details>`;
  const finds = list => list.map(f => `<div class="small"><code>${esc(f.where)}</code>: ${esc(f.detail)}${f.fix ? `<div class="muted">${esc(f.fix)}</div>` : ''}</div>`).join('');
  el.innerHTML = `<h3 class="${r.safe ? 'ok' : 'warn'}">Safe to delete 10.8? ${esc(r.verdict)}</h3>
    <div class="small">Checked: ${r.scope.map(x => `<code>${esc(x)}</code>`).join(' ')}</div>
    <ul><li>Linked (deleting loses nothing): ${r.linked.files} files, ${fmt(r.linked.bytes)}</li><li>Copied: ${r.copied.files} files, ${fmt(r.copied.bytes)}</li><li>Only in 10.8: ${r.only.files} files, ${fmt(r.only.bytes)}</li><li>Space freed: about ${fmt(r.freed_bytes)}</li></ul>
    ${r.safe_to_delete.length ? `<p>Safe to delete (only these): ${r.safe_to_delete.map(x => `<code>${esc(x)}</code>`).join(' ')}</p>` : ''}
    ${sec('Fix before deleting', r.pointers.length, finds(r.pointers) || '<p class="muted">Nothing points into 10.8.</p>', r.pointers.length > 0)}
    ${sec('Do not delete with 10.8', r.must_keep.length, finds(r.must_keep) || '<p class="muted">None.</p>', r.must_keep.length > 0)}
    ${sec('Tables not migrated', r.unmigrated_tables.length, '<div class="small">' + r.unmigrated_tables.map(esc).join('<br>') + '</div>', r.unmigrated_tables.length > 0)}
    ${sec('Only in 10.8 (deleted with the folder)', r.only_groups.length, `<input type="text" id="rm-filter" placeholder="Filter by folder" style="max-width:300px"><div id="rm-groups">${groupsHtml(r.only_groups, '')}</div>`, r.verdict === 'not yet' ? false : true)}`;
  const f = el.querySelector('#rm-filter');
  if (f) f.addEventListener('input', () => el.querySelector('#rm-groups').innerHTML = groupsHtml(r.only_groups, f.value.toLowerCase()));
}
function groupsHtml(groups, q) {
  return groups.filter(g => !q || g.folder.toLowerCase().includes(q)).map(g => `<div class="small"><code>${esc(g.folder)}</code>: ${g.files} files, ${fmt(g.bytes)} <span class="muted">e.g. ${esc(g.examples.slice(0, 3).join(', '))}</span></div>`).join('') || '<div class="muted small">Nothing matches.</div>';
}

/* ---------- jobs ---------- */
function watchJob(done) {
  const bar = document.getElementById('jobbar'), msg = document.getElementById('jobmsg'), prog = document.getElementById('jobprog');
  bar.style.display = 'block';
  clearInterval(jobTimer);
  const tick = async () => {
    let j; try { j = await api('/api/guide/job'); } catch (e) { return; }
    msg.textContent = (j.name ? j.name + ': ' : '') + j.message;
    prog.value = j.total ? Math.round(100 * j.current / j.total) : 0;
    prog.style.display = j.total ? 'inline-block' : 'none';
    if (j.status !== 'running') {
      clearInterval(jobTimer); bar.style.display = 'none';
      if (j.status === 'error') banner(j.error || 'The job failed.', 'err');
      else if (j.status === 'cancelled') banner('Cancelled.', 'err');
      else if (done) await done(j);
    }
  };
  jobTimer = setInterval(tick, 700); tick();
}
document.getElementById('jobcancel').addEventListener('click', () => api('/api/guide/job-cancel', {}));
document.getElementById('btn-recheck-all').addEventListener('click', () => guard(render));
document.getElementById('btn-quit').addEventListener('click', async () => {
  if (!confirm("Stop the wizard web server? Your progress is saved.")) return;
  try { await api('/api/shutdown', {}); document.body.innerHTML = '<p style="padding:24px">The wizard has stopped. You can close this tab.</p>'; } catch (e) { banner(e.message, 'err'); }
});
guard(render);
</script>
</body>
</html>
"""


EMBED_CSS = r"""<style id="wizard-embed">
  :root { --bg:#0f131a; --card:#171d27; --card2:#121720; --border:#3d4b66; --text:#f4f7fb; --muted:#bdc9da;
          --accent:#79b8ff; --warn:#f0c14b; --err:#ff7b72; --ok:#56d364; }
  html { font-size:16px; }
  body { font-size:16px !important; line-height:1.5; padding:12px 14px 40px !important; color:var(--text) !important; background:var(--bg) !important; }
  .topbar, .subtitle { display:none !important; }
  button, input, select, textarea { font-size:15px !important; min-height:34px; }
  label, td, th, li, p, summary { font-size:15px; }
  .badge, .tag, .small, .hint, .help, small { font-size:13.5px !important; }
  .muted, .subtitle, .hint, .help, small { color:var(--muted) !important; }
  th { color:var(--text) !important; }
  .panel { border-color:var(--border) !important; }
  a { color:var(--accent); }
  :focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
</style>"""
EMBED_SECTIONS = {
    "paths": "#scan-panel, #migration-opts-panel, #summary-cards { display:none !important; }",
    "migrate": "#paths-panel { display:none !important; }",
}


def embed_page(page: str, section: str = "") -> str:
    """The original page, restyled to sit inside a wizard step (bigger, higher contrast, one section)."""

    extra = EMBED_SECTIONS.get(section, "")
    css = EMBED_CSS + (f"<style id=\"wizard-embed-section\">{extra}</style>" if extra else "")
    return page.replace("</head>", css + "</head>", 1) if "</head>" in page else css + page


def render_guide_html(csrf_token: str) -> str:
    return PAGE.replace("__CSRF__", json.dumps(csrf_token)[1:-1])
