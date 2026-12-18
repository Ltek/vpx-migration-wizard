#!/usr/bin/env python3
"""VPX Migration Wizard: the HTML for the Migration guide page (``/guide``)."""

from __future__ import annotations

import json

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VPX Migration Wizard - Migration guide</title>
<style>
  :root { --bg:#0f131a; --card:#171d27; --card2:#121720; --border:#283244; --text:#e6edf3; --muted:#8b97a8;
          --accent:#58a6ff; --warn:#e3b341; --err:#f85149; --ok:#3fb950; }
  * { box-sizing:border-box; }
  body { margin:0; padding:20px 20px 80px; background:var(--bg); color:var(--text);
         font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
  a { color:var(--accent); }
  h1 { margin:0 0 4px; font-size:21px; }
  .muted { color:var(--muted); }
  .small { font-size:12px; }
  code { background:#0b0f15; padding:1px 5px; border-radius:4px; font-size:12px; word-break:break-all; }
  .topbar { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:14px; align-items:flex-start; }
  details.step { background:var(--card); border:1px solid var(--border); border-radius:10px; margin-bottom:10px; }
  details.step > summary { cursor:pointer; padding:11px 14px; display:flex; gap:10px; align-items:center; flex-wrap:wrap; list-style:none; }
  details.step > summary::-webkit-details-marker { display:none; }
  details.step > summary::before { content:"\25B8"; color:var(--muted); }
  details.step[open] > summary::before { content:"\25BE"; }
  .num { color:var(--muted); min-width:18px; }
  .title { font-weight:600; }
  .sum { color:var(--muted); flex:1; min-width:200px; }
  .badge { font-size:11px; padding:2px 8px; border-radius:20px; border:1px solid var(--border); white-space:nowrap; }
  .b-done { color:var(--ok); border-color:var(--ok); }
  .b-todo { color:var(--muted); }
  .b-attention { color:var(--warn); border-color:var(--warn); }
  .body { padding:4px 14px 14px; border-top:1px solid var(--border); }
  .row { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin:8px 0; }
  input[type=text], select, textarea { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:6px; padding:6px 8px; font:inherit; }
  input[type=text] { flex:1; min-width:220px; }
  textarea { width:100%; min-height:44px; }
  button { background:#232c3b; color:var(--text); border:1px solid var(--border); border-radius:6px; padding:6px 12px; cursor:pointer; font:inherit; }
  button:hover { border-color:var(--accent); }
  button.primary { background:#1f6feb; border-color:#1f6feb; }
  button:disabled { opacity:.45; cursor:default; }
  .pill { border-radius:20px; padding:3px 10px; font-size:12px; }
  .pill.active { background:#1f6feb; border-color:#1f6feb; }
  .pills { display:flex; gap:6px; flex-wrap:wrap; margin:6px 0; }
  pre { background:#0b0f15; border:1px solid var(--border); border-radius:6px; padding:10px; overflow:auto; max-height:360px; white-space:pre-wrap; }
  table { border-collapse:collapse; width:100%; }
  th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--border); vertical-align:top; }
  th { color:var(--muted); font-weight:600; cursor:pointer; white-space:nowrap; }
  .ok { color:var(--ok); } .err { color:var(--err); } .warn { color:var(--warn); }
  .probs { display:flex; flex-wrap:wrap; gap:4px 12px; margin:6px 0; }
  .probs label { font-size:12px; white-space:nowrap; }
  .tag { font-size:11px; padding:1px 7px; border-radius:20px; background:#0b0f15; border:1px solid var(--border); margin-right:4px; display:inline-block; }
  #banner { display:none; padding:10px 14px; border-radius:8px; margin-bottom:12px; }
  #banner.err { display:block; background:#3b1519; border:1px solid var(--err); }
  #banner.ok { display:block; background:#12301b; border:1px solid var(--ok); }
  #jobbar { display:none; position:fixed; left:0; right:0; bottom:0; background:var(--card); border-top:1px solid var(--border); padding:10px 20px; z-index:5; }
  progress { width:240px; }
  .nm { max-width:340px; }
</style>
</head>
<body>
<div class="topbar">
  <div>
    <h1>VPX Migration Wizard <span class="muted">/ Migration guide</span></h1>
    <div class="muted small">Every step, where you are, and what is left. Progress is saved in <code id="statusfile"></code>.</div>
  </div>
  <div class="row"><a href="/">Scan &amp; migrate (original stages)</a><button id="btn-recheck-all">Re-check everything</button></div>
</div>
<div id="banner"></div>
<div id="steps"></div>
<div id="jobbar"><span id="jobmsg"></span> <progress id="jobprog" max="100" value="0"></progress> <button id="jobcancel">Cancel</button></div>
<script>
const CSRF = "__CSRF__";
const STEP_NUMBERS = {before:1, cabinet:2, install:3, settings:4, popper:5, migrate:6, test:7, remove:8};
let S = null;            // /api/guide/state
let TABLES = [];         // checklist rows
let PROBLEMS = [];
let filter = {result:'all', problem:'', text:'', sort:'name'};
let jobTimer = null;
let removalResult = null;
let installPlan = null;
let popperPlan = null;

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

/* ---------- steps frame ---------- */
function stateBadge(st) { return {done:['Done','b-done'], todo:['To do','b-todo'], attention:['Needs attention','b-attention']}[st] || [st,'']; }
function isOpen(step, firstTodoId) {
  if (S.ui && Object.prototype.hasOwnProperty.call(S.ui, step.id)) return !!S.ui[step.id];
  return step.state === 'attention' || step.id === firstTodoId;
}
async function render() {
  S = await api('/api/guide/state');
  PROBLEMS = S.problems;
  document.getElementById('statusfile').textContent = S.status_file;
  const firstTodo = (S.steps.find(s => s.state === 'todo') || {}).id;
  const host = document.getElementById('steps');
  const openNow = {};
  host.querySelectorAll('details.step').forEach(d => openNow[d.dataset.id] = d.open);
  host.innerHTML = S.steps.map(s => {
    const [lab, cls] = stateBadge(s.state);
    const open = Object.prototype.hasOwnProperty.call(openNow, s.id) ? openNow[s.id] : isOpen(s, firstTodo);
    return `<details class="step" data-id="${s.id}" ${open ? 'open' : ''}>
      <summary><span class="num">${STEP_NUMBERS[s.id]}</span><span class="title">${esc(s.label)}</span>
      <span class="sum">${esc(s.summary)}</span><span class="badge ${cls}">${lab}</span>
      <button class="recheck" data-id="${s.id}" title="Look again at this step">Re-check</button></summary>
      <div class="body" id="body-${s.id}"></div></details>`;
  }).join('');
  host.querySelectorAll('details.step').forEach(d => {
    d.addEventListener('toggle', () => api('/api/guide/open', {id:d.dataset.id, open:d.open}).catch(() => {}));
  });
  host.querySelectorAll('button.recheck').forEach(b => b.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); guard(render); }));
  for (const s of S.steps) await BODY[s.id](s, document.getElementById('body-' + s.id));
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
  el.innerHTML = `<p>${esc(s.summary)}</p><p><a href="/">Open the original page</a> and click <strong>Auto-Discover</strong>. The same page scans and migrates your tables (step 6).</p>`;
};
BODY.install = async (s, el) => {
  const p = S.paths;
  el.innerHTML = `<p>Download <code>VPinballX-10.9.*-windows-x64-Release.zip</code> (BGFX x64) from the VPX 10.9 release page, then point the wizard at it.</p>
    <div class="row"><span style="min-width:120px">Install folder</span><input type="text" id="in-root" placeholder="C:\\vPinball" value="${esc(p.vpx109_root || '')}"></div>
    <div class="row"><span style="min-width:120px">Release zip</span><input type="text" id="in-zip" placeholder="C:\\Users\\you\\Downloads\\VPinballX-10.9.0-...-windows-x64-Release.zip" value="${esc(S.zip_path || '')}"></div>
    <div class="row"><button id="in-preview">Preview</button>
      <label><input type="checkbox" id="in-confirm"> I reviewed the plan</label>
      <button id="in-go" class="primary" disabled>Install / update</button></div>
    <div id="in-plan"></div>`;
  const go = el.querySelector('#in-go'), conf = el.querySelector('#in-confirm');
  conf.addEventListener('change', () => go.disabled = !(conf.checked && installPlan && installPlan.ok));
  const payload = () => ({root: el.querySelector('#in-root').value.trim(), zip_path: el.querySelector('#in-zip').value.trim()});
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
};
let planFilter = 'all', planText = '';
function renderInstallPlan(el) {
  const pl = installPlan;
  const acts = ['all', ...Array.from(new Set(pl.rows.map(r => r.action)))];
  const rows = pl.rows.filter(r => (planFilter === 'all' || r.action === planFilter) && (!planText || (r.path + ' ' + r.note).toLowerCase().includes(planText)));
  el.innerHTML = `<div>${pl.version ? `Release <strong>${esc(pl.version)}</strong> (${pl.update ? 'update' : 'new install'}).` : ''}
      ${pl.sha256 ? `<div class="small muted">Zip SHA-256 <code>${esc(pl.sha256)}</code>: compare it with the one GitHub lists next to the download.</div>` : ''}</div>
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
  el.innerHTML = `<p>${esc(s.summary)}</p><div class="row"><button id="st-check">Run the Health Check</button></div><div id="st-out"></div>`;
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
  el.innerHTML = `<p>${esc(s.summary)}</p>
    <p>Scanning and migrating is done on the original page: <a href="/">open it</a>. Tables go to <code>${esc(S.paths.dest_tables || '(set the destination there)')}</code>${S.paths.vpx109_root ? ' using hardlinks when both folders are on one NTFS drive' : ''}.
    Come back and click <strong>Re-check</strong> afterwards.</p>
    <p class="muted small">Hardlink caution: a linked file is one file while 10.8 and 10.9 both exist. Do not edit a linked file in place with another tool (backglass editor, PuP-pack editor, a text editor on a .vbs); replace it instead.</p>`;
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
guard(render);
</script>
</body>
</html>
"""


def render_guide_html(csrf_token: str) -> str:
    return PAGE.replace("__CSRF__", json.dumps(csrf_token)[1:-1])
