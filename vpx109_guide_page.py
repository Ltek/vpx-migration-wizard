#!/usr/bin/env python3
"""VPX Migration Wizard: the HTML for the Migration guide page (``/guide``)."""

from __future__ import annotations

import json

LOGO_PNG_B64 = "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"  # docs/ltek-logo.png, 80 px (LTek)

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VPX Migration Wizard</title>
<style>
  :root { --bg:#0f131a; --card:#171d27; --card2:#121720; --border:#344158; --text:#f0f4f8; --muted:#aab7c9;
          --accent:#6cb6ff; --warn:#f0c14b; --err:#ff7b72; --ok:#56d364; --code:#0b0f15; --btn:#252f40;
          /* Ltek design guide roles (CARD_DESIGN_SYSTEM.md): sizes by role, accent headings */
          --fs-page:22px; --fs-step:21px; --fs-section:14px; --fs-group:15px; --fs-body:15px; --fs-hint:13px; }
  * { box-sizing:border-box; }
  body { margin:0; padding:20px 20px 80px; background:var(--bg); color:var(--text);
         font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
  a { color:var(--accent); }
  h1 { margin:0 0 4px; font-size:22px; }
  h2 { margin:0; font-size:var(--fs-step); font-weight:700; color:var(--text); }
  /* section heading: accent, UPPERCASE, letter-spaced, bold */
  h3 { margin:0 0 8px; font-size:var(--fs-section); font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--accent); }
  /* group subtitle: accent, mixed case, semibold, thin divider above (none when first) */
  h4.sub { margin:12px 0 6px; padding-top:8px; border-top:1px solid var(--border); font-size:var(--fs-group); font-weight:600; color:var(--accent); }
  h4.sub:first-child { margin-top:0; padding-top:0; border-top:0; }
  .muted { color:var(--muted); }
  .small { font-size:13px; }
  code { background:var(--code); padding:1px 5px; border-radius:4px; font-size:13px; word-break:break-all; }
  .topbar { display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:14px; align-items:flex-start; }
  /* sticky wizard header and step bar */
  #wiz-top { position:sticky; top:0; z-index:6; background:var(--bg); margin:-20px -20px 12px; padding:10px 20px 6px; border-bottom:1px solid var(--border); }
  .toprow { display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:8px; }
  .toprow h1 { font-size:var(--fs-page); font-weight:700; margin:0; }
  .toprow h1 .ver { font-size:13px; font-weight:400; color:var(--muted); margin-left:6px; }
  .row.tight { margin:0; }
  .small-btn { padding:4px 10px; font-size:13px; }
  #bar { display:flex; gap:6px; overflow-x:auto; padding:2px 2px 6px; }
  .stepbtn { flex:1 0 118px; min-width:118px; text-align:left; padding:7px 9px; border-radius:10px; background:var(--card);
             border:2px solid var(--border); color:var(--text); cursor:pointer; font:inherit; display:flex; flex-direction:column; justify-content:flex-start; gap:4px; }
  .stepbtn:hover { border-color:var(--accent); }
  .stepbtn.isdone { border-color:var(--ok); }
  .stepbtn.ischanged { border-color:var(--warn); }
  .stepbtn:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .stepbtn[aria-current=step] { background:#1d2a3f; box-shadow:0 0 0 2px var(--accent); }
  .stepbtn .r1 { display:flex; justify-content:space-between; align-items:center; gap:6px; }
  .stepbtn .t { font-weight:600; font-size:14px; line-height:1.25; }
  .brand { display:flex; align-items:center; gap:10px; } .brand .logo { display:block; width:40px; height:40px; }
  .brand a:focus-visible { outline:2px solid var(--accent); outline-offset:2px; border-radius:10px; }
  .stepbtn { display:flex; flex-direction:column; }
  .stepbtn .r3 { display:flex; align-self:stretch; width:100%; justify-content:center; align-items:center; min-height:20px; margin-top:auto; padding-top:4px; }
  .stchip.st-next { color:#fff; background:#1f6feb; border-color:#1f6feb; cursor:pointer; letter-spacing:.04em; }
  .rechk { color:var(--warn); font-weight:600; }
  .legend-line { margin:2px 0 6px; }
  .stepbtn .n { color:var(--muted); font-size:12px; }
  .stchip { font-size:11px; font-weight:700; padding:1px 8px; border-radius:20px; white-space:nowrap; border:1px solid; }
  .stchip.st-done { color:#0d1117; background:var(--ok); border-color:var(--ok); }
  .stchip.st-changed { color:#fff; background:#c93c37; border-color:var(--err); }
  .stchip.st-review { color:#0d1117; background:var(--warn); border-color:var(--warn); }
  .stchip.st-todo { color:#0d1117; background:var(--warn); border-color:var(--warn); }
  .stchip.st-idle { color:var(--muted, #8b949e); background:transparent; border-color:var(--border); }
  #summary-strip { font-size:12.5px !important; padding:5px 10px !important; margin-bottom:0 !important; }
  #banner { margin:6px 0 2px; }
  #summary-strip { margin-top:4px; display:flex; flex-wrap:wrap; gap:4px 18px; font-size:13px; padding:8px 12px; background:var(--card2); border:1px solid var(--border); border-radius:8px; margin-bottom:12px; }
  #summary-strip b { color:var(--muted); font-weight:600; }
  #panel { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px 16px 16px; }
  .phead { display:flex; align-items:flex-start; justify-content:space-between; gap:12px 24px; flex-wrap:wrap; padding-bottom:10px; border-bottom:1px solid var(--border); }
  .ptitle { display:flex; align-items:center; gap:10px; flex-wrap:wrap; flex:0 1 300px; min-width:220px; }
  .phead .todo { flex:1 1 380px; margin:0; min-width:280px; }
  .phead .todo h3 { margin-top:2px; }
  .pact { display:flex; flex-direction:column; align-items:flex-end; gap:6px; }
  .pact .r { display:flex; align-items:center; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
  .pact input[type=text] { flex:0 1 190px; min-width:120px; padding:4px 8px; }
  .phead .num { color:var(--accent); font-size:var(--fs-step); font-weight:700; }
  .ptitle .muted { font-size:14px; flex-basis:100%; color:var(--muted); }
  .todo { margin:10px 0 12px; }
  .todo ul.chk { list-style:none; margin:0; padding:0; }
  .todo ul.chk li { display:flex; gap:10px; padding:5px 0; border-bottom:1px solid var(--border); }
  .todo ul.chk li:last-child { border-bottom:none; }
  .todo .mk { width:18px; color:var(--warn); font-weight:700; }
  .todo li.on .mk { color:var(--ok); }
  .todo .it { font-weight:600; } .todo li.on .it { font-weight:400; color:var(--muted); }
  .todo .hint { display:block; font-size:13px; color:var(--muted); }
  .main { margin:4px 0; }
  .below { margin-top:14px; }
  .below:empty { display:none; }
  details.adv, div.advbox { margin-top:16px; border:1px solid var(--border); border-radius:8px; background:var(--card2); }
  div.advbox > .advhead { padding:9px 12px; font-weight:700; font-size:var(--fs-section); letter-spacing:.06em; text-transform:uppercase; color:var(--accent); border-bottom:1px solid var(--border); }
  div.advbox > div:last-child { padding:4px 12px 10px; }
  #post-chk + .adv { margin-top:4px; }
  details.adv > summary { cursor:pointer; padding:9px 12px; font-weight:700; font-size:var(--fs-section); letter-spacing:.06em; text-transform:uppercase; color:var(--accent); }
  details.adv[open] > summary { border-bottom:1px solid var(--border); }
  details.adv > div { padding:4px 12px 10px; }
  details.adv .about ul { margin:0; padding-left:18px; } details.adv .about li { margin:3px 0; font-size:13px; color:var(--muted); }
  .opts { display:flex; flex-direction:column; gap:6px; }
  .opt { display:block; padding:7px 10px; border:1px solid var(--border); border-radius:8px; cursor:pointer; }
  .opt:hover { border-color:var(--accent); }
  .opt.sel, .opt:has(input:checked) { border-color:var(--accent); background:#162033; }
  label.big { font-size:16px; }
  button.next-ok { background:#1a7f37; border-color:var(--ok); color:#fff; font-weight:600; padding:7px 20px; }
  button.next-no { background:transparent; border-color:var(--err); color:var(--err); font-weight:600; padding:7px 20px; }
  table.issues td, table.issues th { padding:8px 10px; }
  table.issues th { cursor:default; }
  table.issues td:first-child { width:32%; } table.issues td { font-size:14px; }
  ul.files { margin:4px 0 0; padding-left:18px; max-height:220px; overflow:auto; } ul.files li { margin:2px 0; }
  button.btn-pending { background:var(--warn); border-color:var(--warn); color:#0d1117; font-weight:600; }
  button.btn-done { background:#1a7f37; border-color:var(--ok); color:#fff; font-weight:600; }
  table.fixes td, table.fixes th { padding:8px 10px; font-size:14px; }
  table.fixes th { cursor:default; }
  table.fixes tr.dim td { opacity:.6; }
  table.fixes td.ck { width:36px; text-align:center; }
  table.fixes .kv { font-family:ui-monospace,Consolas,monospace; font-size:12.5px; white-space:nowrap; }
  .infoline { margin-top:10px; line-height:1.5; }
  .cols2 { display:grid; grid-template-columns:1fr 1fr; gap:16px; } @media (max-width:900px) { .cols2 { grid-template-columns:1fr; } }
  .cols2 h4.sub { margin-top:0; padding-top:0; border-top:0; }
  details.advopts > summary { cursor:pointer; list-style:revert; }
  a.btnlink { text-decoration:none; }
  .fgrid { display:grid; grid-template-columns:repeat(auto-fit,minmax(380px,1fr)); gap:10px; margin-top:10px; }
  .fcard { border:1px solid var(--border); border-radius:8px; padding:9px 11px; background:var(--card); }
  .fhead { display:flex; justify-content:space-between; gap:8px; margin-bottom:6px; font-size:14px; }
  .frow { display:flex; gap:6px; } .frow input { flex:1; min-width:0; }
  details.fmore > summary { cursor:pointer; color:var(--accent); margin-top:10px; font-size:14px; }
  .opts .opt .hint, .mode .hint { display:block; font-size:13px; color:var(--muted); font-weight:400; margin-top:2px; }
  .opt.dim { opacity:.55; }
  .modes { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:10px; }
  .mode { text-align:left; padding:10px 12px; border:2px solid var(--border); border-radius:10px; background:var(--card); color:var(--text); cursor:pointer; font:inherit; }
  .mode.sel { border-color:var(--accent); background:#162033; }
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; margin-bottom:10px; }
  .card { border:1px solid var(--border); border-radius:8px; padding:8px 10px; background:var(--card); }
  .card .num { font-size:20px; font-weight:700; } .card .lbl { font-size:12.5px; color:var(--muted); }
  .card.card-attn { border-color:var(--warn); background:rgba(240,193,75,.10); } .card.card-attn .num, .card.card-attn .lbl { color:var(--warn); }
  .card.card-info { border-color:var(--accent); background:transparent; } .card.card-info .num, .card.card-info .lbl { color:var(--accent); }
  details.sect > summary { cursor:pointer; list-style:revert; } details.sect > summary h3 { margin:0; display:inline; } details.sect[open] > summary { margin-bottom:8px; }
  details.sect > summary .stat { font-size:13px; color:var(--muted); margin-left:8px; font-weight:400; }
  details.advplain { margin:2px 0 10px 24px; border:0; background:none; padding:0; } details.advplain > summary { cursor:pointer; font-weight:600; color:var(--accent); }
  .cats { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:8px; margin:8px 0; }
  .cat { text-align:left; border:1px solid var(--border); border-radius:8px; padding:8px 10px; background:var(--card); cursor:pointer; color:var(--text); }
  .cat .num { font-size:22px; font-weight:700; display:block; } .cat .lbl { font-size:13.5px; font-weight:600; display:block; } .cat .sub { font-size:12px; color:var(--muted); display:block; font-weight:400; }
  .cat.c-attn { border-color:var(--warn); background:rgba(240,193,75,.10); } .cat.c-err { border-color:var(--err); background:rgba(255,123,114,.10); } .cat.c-ok { border-color:var(--ok); }
  .cat.on { outline:2px solid var(--accent); }
  .scanbar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:0 0 6px; }
  .migbar { position:sticky; bottom:0; z-index:2; background:var(--card); border-top:1px solid var(--border); padding:8px 6px; margin-top:6px; display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
  .tscroll { max-height:70vh; overflow:auto; border:1px solid var(--border); border-radius:8px; }
  table.results th { position:sticky; top:0; background:var(--card); z-index:1; cursor:default; }
  table.results td { font-size:13.5px; }
  table.results tr.dim td { opacity:.6; }
  td.nowrap { white-space:nowrap; } code.nw { word-break:keep-all; white-space:nowrap; }
  .note { font-size:13px; padding:4px 7px; border-radius:5px; margin-bottom:4px; border:1px solid var(--border); white-space:normal; overflow-wrap:anywhere; }
  .note .ntag { font-size:10px; font-weight:700; letter-spacing:.04em; padding:1px 5px; border-radius:3px; margin-right:6px; }
  .n-user { border-color:rgba(248,81,73,.45); background:rgba(248,81,73,.10); } .n-user .ntag { background:rgba(248,81,73,.3); color:#ffa198; }
  .n-fixed { border-color:rgba(63,185,80,.40); background:rgba(63,185,80,.10); } .n-fixed .ntag { background:rgba(63,185,80,.28); color:#7ee787; }
  .n-info .ntag { background:rgba(88,166,255,.22); color:#8cc4ff; }
  .n-miss { border-color:rgba(255,155,113,.35); background:rgba(255,155,113,.08); color:#ffb190; }
  dialog.fsdlg { background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:10px; width:min(640px,92vw); }
  dialog.fsdlg::backdrop { background:rgba(0,0,0,.55); }
  .fslist { max-height:50vh; overflow:auto; border:1px solid var(--border); border-radius:6px; margin:8px 0; }
  .fsitem { padding:5px 9px; cursor:pointer; font-size:14px; } .fsitem:hover { background:#1d2a3f; }
  .notice.changed { border-color:var(--warn) !important; background:#2d2610 !important; }
  .notice { padding:10px 12px; border-radius:8px; border:1px solid var(--warn); background:#2d2610; margin:10px 0; }
  .nav { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-top:12px; padding:10px 0; border-top:1px solid var(--border); border-bottom:1px solid var(--border); }
  .nav .spacer { flex:1; }
  .decision { border:1px solid var(--border); border-left:3px solid var(--accent); border-radius:8px; padding:12px 14px; margin:10px 0 14px; background:var(--card2); }
  details.folded > summary { cursor:pointer; color:var(--muted); margin:6px 0 2px; }
  .cards2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:12px; margin:8px 0 12px; }
  .lcard { display:flex; flex-direction:column; gap:6px; text-align:left; font:inherit; color:var(--text); border:2px solid var(--border); border-radius:10px; padding:12px 14px; background:var(--card2); cursor:pointer; }
  .lcard .lh { display:flex; align-items:center; gap:8px; }
  .lcard .radio { width:16px; height:16px; border-radius:50%; border:2px solid var(--muted); flex:none; }
  .lcard.sel .radio { border-color:var(--accent); background:radial-gradient(var(--accent) 45%, transparent 50%); }
  .lcard:hover { border-color:var(--accent); }
  .lcard.sel { border-color:var(--accent); box-shadow:0 0 0 1px var(--accent) inset; background:#162033; }
  .lcard h4 { margin:0; font-size:17px; }
  .lcard ul { margin:6px 0 0; padding-left:18px; } .lcard li { margin:3px 0; }
  .rec { font-size:11px; padding:1px 8px; border-radius:20px; border:1px solid var(--ok); color:var(--ok); margin-left:6px; vertical-align:middle; }
  .lrow { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin:8px 0; }
  .lrow > span.lab { min-width:150px; }
  .chip { font-size:13px; padding:2px 9px; border-radius:20px; background:var(--btn); border:1px solid var(--border); cursor:pointer; color:var(--text); }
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
  button.run-needed { background:var(--warn); border-color:var(--warn); color:#0d1117; font-weight:700; animation:runglow 2s ease-in-out infinite; }
  button.run-needed:hover:not(:disabled) { filter:brightness(1.08); }
  button.run-needed:disabled { animation:none; }
  @keyframes runglow { 0%, 100% { box-shadow:0 0 0 0 rgba(240,193,75,0); } 50% { box-shadow:0 0 10px 3px rgba(240,193,75,.55); } }
  @media (prefers-reduced-motion: reduce) { button.run-needed { animation:none; } }
  button.run-optional { background:transparent; border-color:var(--ok); color:var(--ok); }
  button.run-optional:hover:not(:disabled) { background:rgba(86,211,100,.12); }
  button.dl-new, button.btn-green { background:transparent; border-color:var(--ok); color:var(--ok); font-weight:600; }
  button.btn-green:hover { background:#1a7f37; color:#fff; }
  button.btn-outline { background:transparent; border-color:var(--accent); color:var(--accent); }
  button.btn-outline:hover { background:#1f3a5f; }
  button.dl-same { background:transparent; color:var(--muted, #8b949e); border-color:var(--border); }
  .tini { margin-top:10px; padding-top:8px; border-top:1px solid var(--border); }
  .tini:first-of-type { border-top:0; padding-top:0; }
  .relgrid { display:grid; grid-template-columns:max-content 1fr; gap:10px 20px; align-items:baseline; font-size:16px; }
  .relgrid .k { color:var(--muted, #8b949e); font-size:14px; }
  .relgrid .v { font-weight:600; }
  .relgrid .sub { font-weight:400; font-size:13px; color:var(--muted, #8b949e); margin-left:8px; }
  .relstat { display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin-top:14px; padding-top:12px; border-top:1px solid var(--border); }
  .relstat .st { font-size:17px; font-weight:700; }
  .relstat .st.new { color:var(--warn); } .relstat .st.none { color:var(--ok); }
  button.dl-go { background:var(--ok); border-color:var(--ok); color:#0d1117; font-weight:700; font-size:15px; padding:8px 18px; }
  button.dl-idle { background:#30363d; border-color:#30363d; color:#8b949e; font-size:15px; padding:8px 18px; }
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
  #nextup .nu { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin:6px 0; padding:8px 12px; border:1px solid var(--accent); border-left-width:4px; border-radius:8px; background:var(--card2); }
  #nextup .nu .lab { font-size:12px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--accent); }
  #nextup .nu .what { font-size:15px; font-weight:600; }
  #nextup .nu .legend { margin-left:auto; font-size:12px; color:var(--muted, #8b949e); }
  #nextup .nu .hint { flex-basis:100%; font-size:13px; color:var(--muted, #8b949e); margin-top:-4px; }
  #nextup .nu.alldone { border-color:var(--ok); } #nextup .nu.alldone .lab { color:var(--ok); }
  ul.chk li.go { cursor:pointer; } ul.chk li.go:hover .it { text-decoration:underline; }
  .flash { outline:3px solid var(--warn); outline-offset:3px; transition:outline-color 1.2s; }
  button.next-go { background:var(--ok); border-color:var(--ok); color:#0d1117; font-weight:700; }
  #migwarn .notice, #popwarn .notice { margin:6px 0; cursor:pointer; }
  #vpxupd .notice { margin:6px 0; }
  [hidden] { display:none !important; }
  .finding { margin:8px 0; }
  details.pathbox > summary { cursor:pointer; list-style:revert; } details.pathbox[open] > summary { margin-bottom:6px; }
  .skipped { opacity:.4; pointer-events:none; user-select:none; }
  .ptitle .hskip { flex-basis:100%; font-size:14px; margin-top:2px; cursor:pointer; }
  .opt.pm-box { cursor:default; } .opt.pm-box > label { cursor:pointer; display:block; }
  .opt.pm-box:not(.sel):has(input:checked) { border-color:var(--border); background:transparent; }
  .pm-body { margin-top:8px; } .pm-body .row { margin:4px 0; } .finding .row.tight { margin:6px 0 0; }
  .audrep h2 { font-size:1.3em; margin:4px 0 8px; } .audrep h3 { font-size:1.1em; margin:16px 0 6px; } .audrep h4 { margin:12px 0 4px; }
  .audrep ul { margin:4px 0; padding-left:20px; } .audrep li { margin:2px 0; }
  #banner { display:none; padding:10px 14px; border-radius:8px; margin-bottom:12px; }
  #banner.err { display:block; background:#3b1519; border:1px solid var(--err); }
  #banner.warn { display:block; background:#2d2610; border:1px solid var(--warn); }
  #banner.ok { display:block; background:#12301b; border:1px solid var(--ok); }
  .stchip.st-opt { color:#0d1117; background:var(--accent); border-color:var(--accent); }
  #scanline .notice { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  h3 .scan-do { color:var(--warn); text-transform:none; letter-spacing:0; font-size:15px; margin-left:6px; vertical-align:middle; }
  .spin { width:14px; height:14px; border:2px solid var(--border); border-top-color:var(--accent, #4aa3ff); border-radius:50%; animation:spin .8s linear infinite; }
  @keyframes spin { to { transform:rotate(360deg); } }
  #jobbar { display:none; align-items:center; gap:10px; flex-wrap:wrap; margin:6px 0 2px; padding:8px 12px; background:var(--card); border:2px solid var(--warn); border-radius:8px; animation:jobpulse 2s ease-in-out infinite; }
  @keyframes jobpulse { 0%, 100% { border-color:rgba(240,193,75,.35); box-shadow:0 0 0 0 rgba(240,193,75,0); } 50% { border-color:var(--warn); box-shadow:0 0 10px 2px rgba(240,193,75,.45); } }
  @media (prefers-reduced-motion: reduce) { #jobbar { animation:none; } }
  #jobbar #jobmsg { flex:1 1 300px; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  progress { width:240px; }
  .nm { max-width:340px; }
  @media (max-width:640px) { body { padding:12px 10px 80px; } #wiz-top { margin:-12px -10px 10px; padding:8px 10px 4px; } .stepbtn { flex-basis:104px; min-width:104px; } #panel { padding:10px; } }
</style>
</head>
<body>
<header id="wiz-top">
  <div class="toprow">
    <div class="brand"><a href="https://github.com/Ltek" target="_blank" rel="noopener" title="LTek on GitHub"><img class="logo" alt="LTek" width="40" height="40" src="data:image/png;base64,__LOGO__"></a>
    <h1>VPX Migration Wizard <span class="ver">__VERSION__</span></h1></div>
    <div class="row tight"><button id="btn-self-update" class="small-btn" title="Compare this wizard with the newest one on GitHub">Check for wizard update</button><button id="btn-recheck-all" class="small-btn">Re-check everything</button><button id="btn-quit" class="small-btn" title="Stop the wizard's web server">Stop server</button></div>
  </div>
  <nav id="bar" aria-label="Wizard steps"></nav>
  <div id="nextup"></div>
  <div id="summary-strip"></div>
  <div id="vpxupd"></div><div id="migwarn"></div><div id="popwarn"></div>
  <div id="scanline"></div>
  <div id="jobbar" role="status" aria-live="polite"><span class="spin" aria-hidden="true"></span><span id="jobmsg"></span> <progress id="jobprog" max="100" value="0"></progress> <button id="jobcancel" class="small-btn">Cancel</button></div>
  <div id="banner"></div>
</header>
<section id="panel" aria-live="polite"></section>
<details id="histbox" class="adv" style="margin-top:10px"><summary>History of this step's checks</summary><div id="histbody" class="small muted">Loading\u2026</div></details>
<div class="muted small" style="margin-top:8px">Progress is saved in <span id="statusfile"></span>.</div>
<script>
const CSRF = "__CSRF__";
let S = null;            // /api/guide/state
let CUR = '';            // the step shown in the panel
let TABLES = [];         // checklist rows
let PROBLEMS = [];
let filter = {result:'all', problem:'', text:'', sort:'name'};
let jobTimer = null;
let removalResult = null;
let installPlan = null;
let popperPlan = null;
const CABINET_WRITES = new Set(['rel-dlin', 'vpxupd-go', 'ml-go', 'ml-undo', 'ml-global', 'ml-install', 'pd-go', 'pd-undo', 'pd-global', 'pd-reset', 'ml-reset', 'pd-restore', 'ml-restore', 'ba-go', 'ba-undo', 'in-copy', 'br-clear', 'tini-fix', 'st-fix-folders', 'nix-fix', 'pc-fix', 'pl-go', 'mv-apply', 'pp-back-all', 'clean-go', 'in-go','st-apply','st-save','pp-apply','pp-hide','pp-restore-go','aud-all']);
const WHERE = {cabinet:'On the vPin', remote:'On a remote PC (mapped drive)', backup:'Backup copy'};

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

/* ---------- wizard frame: step bar, panel, summary strip ---------- */
const STATE_LABEL = {done:'Done', todo:'To do', attention:'Check', changed:'Needs review'};
// Status after a run: yellow when something on the page needs attention, green when nothing does.  A part needs
// attention when it has a yellow border or a To do / Needs a table scan / Check chip.
function attentionCount(root) {
  return [...(root || document.getElementById('panel')).querySelectorAll('.decision')].filter(d =>
    /var\(--warn\)/.test(d.getAttribute('style') || '') || d.querySelector(':scope > h3 .stchip.st-todo')).length;
}
function statusBanner(head, n, what, yellowTail, greenTail, extra) {
  const b = document.getElementById('banner');
  const tail = extra ? ' ' + esc(extra) : '';
  if (n) { b.className = 'warn'; b.innerHTML = `<strong>${esc(head)}: ${n} ${esc(what)}${n === 1 ? ' needs' : ' need'} attention.</strong> ${esc(yellowTail || 'Marked yellow below.')}${tail}`; }
  else { b.className = 'ok'; b.innerHTML = `<strong>${esc(head)}: nothing needs attention.</strong>${greenTail ? ' ' + esc(greenTail) : ''}${tail}`; }
  window.scrollTo({top: 0, behavior: 'smooth'});
}
// the chip of a part that needs this session's table scan, and what to do, in bold beside it
const SCAN_CHIP = '<span class="stchip st-idle" style="vertical-align:middle" title="Shown after this session\'s table scan (status bar at the top)">Not checked yet</span>';
const OPT_CHIP = '<span class="stchip st-opt" style="vertical-align:middle" title="Nothing required: only a choice">Optional</span>';
const stepNo = id => S.steps.findIndex(x => x.id === id) + 1;
const curStep = () => S.steps.find(x => x.id === CUR);
const chipHtml = s => s.state === 'done' && s.more ? `<span class="stchip st-todo" title="Done, and ${s.more} more table(s) can still be moved">MORE</span>` : `<span class="stchip ${s.state === 'done' ? 'st-done' : s.state === 'changed' ? 'st-review' : 'st-todo'}" title="${esc(s.state === 'done' ? (s.manual ? 'Done (marked by hand)' : 'Done') : s.state === 'changed' ? 'Was done, but something changed since' : s.state === 'attention' ? 'Needs attention' : 'To do')}">${STATE_LABEL[s.state] || s.state}</span>`;

// This session's findings per step (set after a step's page is drawn): a step saved as Done shows Check when a part
// on its page needs attention, "optional left" when only optional parts are open, "re-checking" while a scan runs
const ATTN = {}, OPTL = {};
const scanSteps = ['migrate', 'settings'];
const attnSteps = ['settings'];  // step 5's open tables show as MORE on a Done step instead
function barChip(s) {
  if (s.state === 'done' && ATTN[s.id]) return `<span class="stchip st-todo" title="${ATTN[s.id]} part(s) on this step need attention">Check</span>`;
  return chipHtml(s);
}
function barNote(s) {
  const n = nextUp();
  if (n && n.step.id === s.id) {
    const what = n.item ? n.item.text : n.step.summary;
    return `<span class="stchip st-next" data-next="${s.id}" title="${esc(what + (n.item && n.item.hint ? ': ' + n.item.hint : ''))}">NEXT UP</span>`;
  }
  if (JOB_RUNNING && JOB_KIND === 'scan' && scanSteps.includes(s.id)) return '<span class="small rechk">re-checking\u2026</span>';
  if (s.state === 'done' && !ATTN[s.id] && OPTL[s.id]) return '<span class="small muted">optional left</span>';
  return '';
}
function drawBar() {
  const bar = document.getElementById('bar');
  bar.innerHTML = S.steps.map((s, i) => `<button type="button" class="stepbtn ${s.state === 'done' && !ATTN[s.id] ? 'isdone' : s.state === 'changed' || ATTN[s.id] ? 'ischanged' : ''}" data-id="${s.id}" ${s.id === CUR ? 'aria-current="step"' : ''} title="${esc(s.summary)}">
      <span class="r1"><span class="n">Step ${i + 1}</span>${barChip(s)}</span><span class="t">${esc(s.label)}</span><span class="r3">${barNote(s)}</span></button>`).join('');
  bar.querySelectorAll('[data-next]').forEach(c => c.addEventListener('click', e => {  // NEXT UP: open the step at its next item
    e.stopPropagation(); const n = nextUp(); if (n) guard(() => goItem(n.step.id, Math.max(0, n.idx)));
  }));
  bar.querySelectorAll('.stepbtn').forEach(b => {
    b.addEventListener('click', () => gotoStep(b.dataset.id));
    b.addEventListener('keydown', e => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const all = Array.from(bar.querySelectorAll('.stepbtn')), i = all.indexOf(b) + (e.key === 'ArrowRight' ? 1 : -1);
      if (all[i]) { e.preventDefault(); all[i].focus(); }
    });
  });
  const cur = bar.querySelector('.stepbtn[aria-current=step]');
  if (cur && cur.scrollIntoView) cur.scrollIntoView({block:'nearest', inline:'nearest'});
}
function drawMigWarn() {
  const m = S.steps.find(x => x.id === 'migrate') || {}, rem = m.remaining || [], box = document.getElementById('migwarn');
  if (!box) return;
  if (!rem.length || !m.migrated) { box.innerHTML = ''; return; }
  const names = rem.slice(0, 3).map(r => r.stem).join(', ') + (rem.length > 3 ? ` and ${rem.length - 3} more` : '');
  box.innerHTML = `<div class="notice" title="Open step 5"><strong>${m.migrated} of ${m.total} tables migrated. ${rem.length} not migrated yet:</strong> ${esc(names)}. <span class="muted">Step 5 lists why; migrate or leave out each one.</span></div>`;
  box.firstChild.addEventListener('click', () => gotoStep('migrate'));
}
function drawPopWarn() {
  const p = S.steps.find(x => x.id === 'popper') || {}, st = p.stale || [], box = document.getElementById('popwarn');
  if (!box) return;
  if (!st.length) { box.innerHTML = ''; return; }
  box.innerHTML = `<div class="notice" title="Open the PinUP Popper step"><strong>The 10.9 emulator in Popper has ${st.length} path${st.length === 1 ? '' : 's'} to fix:</strong> ${esc(st.slice(0, 3).join('; '))}${st.length > 3 ? ` and ${st.length - 3} more` : ''}. <span class="muted">The PinUP Popper step lists them and fixes the ones the wizard wrote.</span></div>`;
  box.firstChild.addEventListener('click', () => gotoStep('popper'));
}
function drawSummary() {
  const p = S.paths, cfg = S.settings || {}, st = id => (S.steps.find(x => x.id === id) || {});
  const item = (k, v) => `<span><b>${k}:</b> ${v ? esc(v) : '<span class="muted">not set</span>'}</span>`;
  const lay = S.layout && S.layout.kind ? (S.layout.kind === 'unified' ? 'Unified' : 'Default') : (S.paths.vpx109_root ? (S.layout_kind === 'default' ? 'Default' : 'Unified') : '');
  drawMigWarn();
  drawPopWarn();
  const c = S.counts || {};
  const frac = (n, of, what) => `<span class="${of && n < of ? 'warn' : of ? 'ok' : 'muted'}">${n || 0} of ${of || 0}</span>${what ? ` <span class="muted">${what}</span>` : ''}`;
  const u = UPDATES || {}, v = u.vpx || {}, ml = u.medialoop || {};
  const vpxBit = !v.installed_build && !v.installed ? '<span class="muted">not installed</span>'
    : v.newer === true ? `<span class="warn">build ${esc(v.installed_build || v.installed)}: build ${esc(v.release_build)} is out</span> <button type="button" id="sb-vpx" class="small-btn run-needed">Update VPX</button>`
    : `<span class="ok">build ${esc(v.installed_build || v.installed)}</span>${v.error ? ' <span class="muted">(could not check GitHub)</span>' : ''}`;
  const vpxIn = !!(v.installed_build || v.installed);
  const mlBit = !UPDATES ? '<span class="muted">checking\u2026</span>'
    : !vpxIn && !ml.installed ? '<span class="muted">not installed (installed with VPX 10.9)</span>'
    : ml.waiting ? `<span class="warn" title="${esc(ml.waiting)}">${ml.installed ? esc(ml.version) + ': ' : ''}${esc(ml.newest)} waits: close ${esc((ml.waiting.match(/close (.*) and it/) || [, 'VPX'])[1])}</span>`
    : ml.mismatch ? `<span class="err" title="plugin.cfg says ${esc(ml.cfg_version)}, the DLL VPX loads is ${esc(ml.version)}">DLL is ${esc(ml.version)}, not ${esc(ml.cfg_version)}</span> <button type="button" id="sb-ml" class="small-btn run-needed">Reinstall MediaLoop</button>`
    : ml.newer ? `<span class="warn">${ml.installed ? esc(ml.version) + ': ' + esc(ml.newest) + ' is out' : 'not installed'}</span> <button type="button" id="sb-ml" class="small-btn run-needed">${ml.installed ? 'Update' : 'Install'} MediaLoop</button>`
    : ml.installed ? `<span class="ok">${esc(ml.version)}</span>` : `<span class="muted">not installed${ml.error ? ' (could not check GitHub)' : ''}</span>`;
  document.getElementById('summary-strip').innerHTML = '<span class="muted"><b>Current status</b></span>' +
    `<span><b>10.9:</b> ${lay ? esc(lay) : '<span class="muted">layout not set</span>'}${p.vpx109_root ? ' <code class="nw">' + esc(p.vpx109_root) + '</code>' : ''}${p.dest_tables ? ' &middot; tables <code class="nw">' + esc(p.dest_tables) + '</code>' : ''}</span>` +
    `<span><b>Migrated:</b> ${frac(c.migrated, c.total)}</span>` +
    `<span><b>Audited:</b> ${frac(c.audited, c.in109)}</span>` +
    `<span><b>VPX:</b> ${vpxBit}</span>` +
    `<span><b>MediaLoop:</b> ${mlBit}</span>` +
    ((S.paths_check && (S.paths_check.warn + S.paths_check.bad) > 0) ? `<span><b>Paths:</b> <span class="${S.paths_check.bad ? 'err' : 'warn'}" title="${esc((S.paths_check.titles || []).join('\n'))}">${S.paths_check.warn + S.paths_check.bad} to look at</span> <button type="button" id="sb-paths" class="small-btn">Show</button></span>` : '');
  const bp = document.getElementById('sb-paths'); if (bp) bp.addEventListener('click', () => guard(async () => { RECHECK.open = true; RECHECK.items = null; await gotoStep('layout'); }));
  const bv = document.getElementById('sb-vpx'); if (bv) bv.addEventListener('click', () => downloadAndInstall(v));
  const bm = document.getElementById('sb-ml'); if (bm) bm.addEventListener('click', () => guard(async () => {
    if (!confirm(`${ml.installed ? 'Update' : 'Install'} MediaLoop ${ml.newest} in VPX's plugins folder? Close VPX first.`)) return;
    const res = await api('/api/guide/medialoop-install', {}); banner(res.message || 'MediaLoop installed.', 'ok');
    await refreshUpdates(true); MEDIALOOP_ONLINE = null; await render();
  }));
}
/* ---------- what to do next ---------- */
// where each To do item is on its step's page (by item order); the first selector found wins
const ANCHORS = {
  cabinet: ['#main .decision', '#folders', '#folders'],
  layout: ['.cards2', '#lay-fields, #lay-status'],
  before: ['#main', '#tick-backup, #main'],
  install: ['#main', '#in-zip', '#in-preview', '#rel-box'],
  settings: ['#st-first, #st-run', '#st-folders', '#st-input, #st-run', '#st-clean, #st-run', '#st-screens', '#st-health, #st-run'],
  popper: ['#main', '#pp-keys', '#pp-check, #pp-opts', '#pp-move'],
  migrate: ['#main', '#main', '#mig-scan', '#below'],
  test: ['#main', '#below'],
  remove: ['#rm-run', '#below'],
};
const stepDone = s => s.state === 'done';
function nextUp() {  // the first step not done, and its first item not done
  const s = S.steps.find(x => !stepDone(x));
  if (!s) return null;
  const i = (s.items || []).findIndex(it => !it.done);
  return {step: s, idx: i, item: i >= 0 ? s.items[i] : null};
}
async function goItem(sid, idx) {
  if (CUR !== sid) await gotoStep(sid);
  const sels = (ANCHORS[sid] || [])[idx] || '#main';
  const el = sels.split(',').map(x => document.querySelector(x.trim())).find(Boolean);
  if (!el) return;
  const top = document.getElementById('wiz-top');
  window.scrollTo({top: el.getBoundingClientRect().top + window.scrollY - (top ? top.offsetHeight : 0) - 12, behavior: 'smooth'});
  el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1600);
}
function drawNextUp() {  // the legend under the step boxes (the next step has a NEXT UP chip on its box)
  const box = document.getElementById('nextup'); if (!box) return;
  const n = nextUp();
  box.innerHTML = `<div class="legend-line small muted">${n ? '' : '<strong class="ok">All steps done: the vPin runs on VPX 10.9.</strong> '}A step's border turns <span class="ok">green</span> when it is done. <span class="stchip st-review">Needs review</span> means it was done, but something changed since.</div>`;
}
async function gotoStep(id) {
  const leaving = CUR && CUR !== id && LOCK_ON_LEAVE[CUR] ? LOCK_ON_LEAVE[CUR](curStep() || {}) : [];
  for (const [sec, done] of leaving) if (done && !isLocked(sec)) await saveLock(sec, true).catch(() => {});
  CUR = id;
  api('/api/guide/current', {id}).catch(() => {});
  drawBar(); drawNextUp(); await drawPanel();
  window.scrollTo({top:0, behavior:'smooth'});
}
function drawHead() {
  const s = curStep(); if (!s) return;
  document.getElementById('ptitle').innerHTML = `<span class="num">${stepNo(s.id)}</span><h2>${esc(s.label)}</h2>${chipHtml(s)}<span class="muted">${esc(s.summary)}</span>`
    + (s.id === 'popper' ? `<label class="hskip"><input type="checkbox" id="pp-skip" ${s.skip ? 'checked' : ''}> I don't use Popper</label>` : '');
  const skipBox = document.getElementById('pp-skip');
  if (skipBox) skipBox.addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_skip', value:e.target.checked}); await render(); }));
  document.getElementById('todo').innerHTML = `<h3>To do</h3><ul class="chk">${s.items.map((i, n) => `<li class="${i.done ? 'on' : 'go'}" data-n="${n}" ${i.done ? '' : 'title="Show me where"'}><span class="mk">${i.done ? '\u2713' : '\u25CB'}</span><span><span class="it">${esc(i.text)}</span>${i.hint && !i.done ? `<span class="hint">${esc(i.hint)}</span>` : ''}</span></li>`).join('')}</ul>`;
  document.querySelectorAll('#todo li.go').forEach(li => li.addEventListener('click', () => guard(() => goItem(s.id, Number(li.dataset.n)))));
}
async function drawPanel() {
  const s = curStep(), panel = document.getElementById('panel');
  const idx = S.steps.indexOf(s), last = idx === S.steps.length - 1;
  const advOpen = !!(S.ui || {})['adv:' + s.id];
  panel.innerHTML = `<div class="phead"><div class="ptitle" id="ptitle"></div>
      <div class="todo" id="todo"></div>
      <div class="pact">
        <div class="r"><label class="small"><input type="checkbox" id="man" ${s.manual ? 'checked' : ''}> I did this another way: mark it done</label>
          <input type="text" id="man-note" placeholder="Note (optional)" ${s.manual ? '' : 'disabled'}></div>
      </div></div>
    ${s.state === 'changed' ? `<div class="notice changed"><strong>Needs review:</strong> this step was done, but a file has changed since${(s.changed_items || []).length ? ' and these items are open again' : ''}.
      ${(s.changed_items || []).length ? `<ul style="margin:4px 0 0;padding-left:18px">${s.changed_items.map(i => `<li><strong>${esc(i.text)}</strong>${i.hint ? ` <span class="small">${esc(i.hint)}</span>` : ''}</li>`).join('')}</ul>` : `<div style="margin-top:4px">Now: ${esc(s.summary)}</div>`}
      <div class="row tight" style="margin-top:6px"><button type="button" id="chg-again" class="btn-outline">Check again</button><span class="small muted">After fixing the items above, this reads the files and Popper's database again.</span></div></div>` : ''}
    ${s.cabinet_only ? `<div class="notice">${S.where === 'remote' ? 'The wizard is running on a remote PC.' : 'The wizard is running on a backup copy.'} This step changes the vPin itself, so it is switched off here. Do it on the vPin (run the wizard there), or mark it done below if it was done another way.</div>` : ''}
    <details class="adv" id="adv" ${advOpen ? 'open' : ''}><summary>Details</summary><div id="adv-body"></div></details>
    <div class="main" id="main"></div>
    <div class="below" id="below"></div>`;
  drawHead();
  const note = panel.querySelector('#man-note');
  note.value = s.manual ? s.summary.replace(/^Done \(by (?:you|hand)\):?\s*/, '').replace(/\.$/, '') : '';
  const again = panel.querySelector('#chg-again');
  if (again) again.addEventListener('click', () => guard(async () => { await render(); const n = attentionCount(); statusBanner('Re-checked', n, n === 1 ? 'section' : 'sections'); }));
  const man = panel.querySelector('#man');
  man.addEventListener('change', () => guard(async () => { await api('/api/guide/manual-done', {id:s.id, value:man.checked, note:note.value}); await render(); }));
  note.addEventListener('blur', () => { if (man.checked) guard(async () => { await api('/api/guide/manual-done', {id:s.id, value:true, note:note.value}); await render(); }); });
  panel.querySelector('#adv').addEventListener('toggle', e => api('/api/guide/open', {id:'adv:' + s.id, open:e.target.open}).then(() => { S.ui = S.ui || {}; S.ui['adv:' + s.id] = e.target.open; }).catch(() => {}));
  const parts = {main: panel.querySelector('#main'), below: panel.querySelector('#below'), adv: panel.querySelector('#adv-body')};
  if (s.cabinet_only) {   // the server refuses these too; say why instead of failing after the click
    panel.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (b && CABINET_WRITES.has(b.id)) { e.preventDefault(); e.stopPropagation(); banner('This changes the vPin, so it only works when the wizard runs on the vPin.', 'err'); }
    }, true);
  }
  await BODY[s.id](s, parts.main, parts);
  // the Details section: under the header unless the step puts it after one of its own parts
  // (parts.advAfter); parts.always shows it open with no toggle, titled only by parts.title
  const det = panel.querySelector('#adv');
  if (!parts.adv.innerHTML.trim()) { det.remove(); if (parts.skipped) [parts.main, parts.below].forEach(n => n.classList.add('skipped')); return; }  // nothing extra to say: no empty section
  if (parts.title) det.querySelector('summary').textContent = parts.title;
  let sec = det;
  if (parts.always) {
    sec = document.createElement('div');
    sec.className = 'adv advbox';
    sec.innerHTML = (parts.title ? `<div class="advhead">${esc(parts.title)}</div>` : '') + '<div></div>';
    sec.lastChild.appendChild(parts.adv);
    det.replaceWith(sec);
  }
  if (parts.advAfter) parts.advAfter.after(sec);
  if (parts.skipped) [parts.main, parts.below, sec].forEach(n => n && n.classList.add('skipped'));
}
async function render() {
  S = await api('/api/guide/state');
  PROBLEMS = S.problems;
  document.getElementById('statusfile').textContent = S.status_file;
  if (!CUR || !S.steps.some(s => s.id === CUR)) {
    CUR = S.steps.some(s => s.id === S.current) ? S.current : (S.steps.find(s => s.state !== 'done') || S.steps[0]).id;
  }
  if (S.root_note) { const b = document.getElementById('banner'); b.className = 'warn'; b.textContent = S.root_note; }
  drawBar(); drawSummary(); drawNextUp(); await drawPanel();
  if (attnSteps.includes(CUR)) {  // what this step's page shows now decides its chip in the step bar
    const panel = document.getElementById('panel');
    ATTN[CUR] = attentionCount(panel);
    OPTL[CUR] = panel.querySelectorAll('.decision > h3 .stchip.st-opt').length;
    drawBar();
  }
  drawScanLine();
  autoScanOnce();
  drawHistory();
  if (JOB_RUNNING) setJobRunning(true);  // the redrawn page's scan buttons stay off while a job runs
  else if (!RESUMED) { RESUMED = true; api('/api/job').then(j => { if (((j || {}).job || {}).status === 'running' && !JOB_RUNNING) legacyJob(async () => { await render(); }); }).catch(() => {}); }
  if (!VPXUPD_CHECKED) { VPXUPD_CHECKED = true; refreshUpdates(false); }
}
let RESUMED = false;
// What each check found and why it changed (wizard-history.log): the entries for the step shown
async function drawHistory() {
  const box = document.getElementById('histbody'); if (!box) return;
  const r = await api('/api/guide/history', {step: CUR}).catch(() => null);
  if (!r) { box.textContent = ''; return; }
  const K = {needs: ['warn', 'needs attention'], changed: ['warn', 'changed'], resolved: ['ok', 'resolved'], first: ['muted', 'open at the first check']};
  box.innerHTML = (r.entries || []).length
    ? `<table class="fixes"><thead><tr><th>When</th><th>Check</th><th>What</th><th>Details</th></tr></thead><tbody>${r.entries.map(e => `<tr><td class="kv small">${esc(e.at)}</td><td class="small">${esc(e.label)}</td><td class="small"><span class="${K[e.kind][0]}">${K[e.kind][1]}</span><div><strong>${esc(e.key)}</strong></div></td><td class="small">${esc(e.text && e.text !== e.key ? e.text : '')}${e.cause ? `<div class="muted">${esc(e.cause)}</div>` : ''}</td></tr>`).join('')}</tbody></table>
       <div class="small muted" style="margin-top:4px">The full history is in <code>${esc(r.log)}</code>.</div>`
    : `Nothing changed in this step's checks yet. The full history is in <code>${esc(r.log)}</code>.`;
}
let AUTO_SCANNED = false;
const sessionScanned = () => !!(S.steps.find(z => z.id === 'migrate') || {}).scanned;
const canScan = () => ['cabinet', 'layout'].every(id => ((S.steps.find(z => z.id === id) || {}).state) === 'done');
// One line in the status area while there is no table scan this session: the sections that need one show grey
function drawScanLine() {
  const box = document.getElementById('scanline');
  if (!box) return;
  if (sessionScanned() || JOB_RUNNING || !canScan()) { box.innerHTML = ''; return; }
  const auto = (S.settings || {}).auto_scan === true;
  box.innerHTML = `<div class="notice"><strong>Table scan: not run since the wizard started.</strong><span class="small">Parts that need it show <em>Not checked yet</em>. Reads only.</span>
    <button type="button" id="scan-now" class="run-needed">Scan tables</button>
    <label class="small"><input type="checkbox" id="scan-auto" ${auto ? 'checked' : ''}> Scan when the wizard starts</label></div>`;
  box.querySelector('#scan-now').addEventListener('click', () => guard(async () => {
    const st = await migState();
    if (await startScan(st, st.options || {}) !== 'started') { await render(); return; }
    MIG.sel = new Set(); MIG.loaded = false;
    legacyJob(async () => { await render(); });
  }));
  box.querySelector('#scan-auto').addEventListener('change', e => guard(async () => {
    await api('/api/guide/setting', {key: 'auto_scan', value: e.target.checked}); S.settings = Object.assign(S.settings || {}, {auto_scan: e.target.checked});
  }));
}
// On start: scan the tables once, only if the user switched it on (off by default: a scan of a big library can hang a first start)
function autoScanOnce() {
  if (AUTO_SCANNED) return;
  AUTO_SCANNED = true;
  if ((S.settings || {}).auto_scan !== true || sessionScanned() || JOB_RUNNING || !canScan()) return;
  guard(async () => {
    const st = await migState();
    if ((st.job || {}).status === 'running') return;
    if (await startScan(st, st.options || {}) !== 'started') return;
    legacyJob(async () => { await render(); });
  });
}  // after a reload: show a scan or migration that is still running
// On start: is a newer VPX 10.9 build on GitHub than the installed one?
let VPXUPD_CHECKED = false, UPDATES = null, ML_WAIT_T = 0;
// The status bar's VPX and MediaLoop versions (GitHub looked up at most every 6 hours, or now with fresh)
async function refreshUpdates(fresh) {
  UPDATES = await api('/api/guide/updates', {fresh: !!fresh}).catch(() => UPDATES || {});
  const mlu = (UPDATES || {}).medialoop || {};
  clearTimeout(ML_WAIT_T);
  if (mlu.waiting) ML_WAIT_T = setTimeout(() => refreshUpdates('quiet'), 60000);  // installs by itself once VPX / Popper close
  if (mlu.warning && !(UPDATES || {}).medialoop_auto) { const b = document.getElementById('banner'); if (!b.textContent) { b.className = 'warn'; b.textContent = mlu.warning; } }
  if ((UPDATES || {}).medialoop_auto) { const b = document.getElementById('banner'); b.className = /could not/.test(UPDATES.medialoop_auto) ? 'warn' : 'ok'; b.textContent = UPDATES.medialoop_auto; }
  const ml = (UPDATES || {}).medialoop || {};
  if (ml.newest) MEDIALOOP_ONLINE = {version: ml.newest};  // the MediaLoop section shows the same newest build
  if (S) drawSummary();
  const sec = document.getElementById('st-medialoop');
  if (sec && sec.firstChild && fresh !== 'quiet') drawMediaLoop(sec, await api('/api/guide/medialoop-review', {}).catch(e => ({ok: false, reason: e.message})));
}
function checkVpxUpdate() {
  api('/api/guide/release-info', {}).then(r => {
    const box = document.getElementById('vpxupd');
    if (!box || !r || r.error || !r.installed_build || r.newer !== true) return;
    box.innerHTML = `<div class="notice"><strong>A newer VPX 10.9 is available:</strong> ${esc(r.name || r.tag)} (build ${r.release_build}). Installed: build ${r.installed_build}.
      <div class="row tight" style="margin-top:6px"><button type="button" id="vpxupd-go" class="primary">Download &amp; Install</button><button type="button" id="vpxupd-show" class="btn-outline">Show me (step ${stepNo('install')})</button>
      <a href="${esc(r.page)}" target="_blank" rel="noopener">What's new</a><button type="button" id="vpxupd-x" class="btn-outline small-btn" style="margin-left:auto">Later</button></div></div>`;
    box.querySelector('#vpxupd-go').addEventListener('click', () => downloadAndInstall(r));
    box.querySelector('#vpxupd-show').addEventListener('click', () => guard(() => gotoStep('install')));
    box.querySelector('#vpxupd-x').addEventListener('click', () => { box.innerHTML = ''; });
  }).catch(() => {});
}
// Download the newest release from GitHub, review its install plan, and install it (after one confirmation)
function downloadAndInstall(r) {
  const root = (S.layout && S.layout.root) || S.paths.vpx109_root || '';
  if (!root) { banner('Choose the layout first (step 3).', 'err'); return; }
  if (!confirm(`Download ${r.name || r.tag} from GitHub and install it into ${root}?\n\nYour settings and tables are kept; the program files it replaces move to _previous. Close VPX and Popper first.`)) return;
  guard(async () => {
    await api('/api/guide/download', {});
    watchJob(async j => {
      const zip = j && j.result && j.result.path;
      if (!zip) { banner('The download did not finish.', 'err'); return; }
      const plan = await api('/api/guide/install-plan', {root, zip_path: zip, verify: true});
      if (!plan.ok || (plan.errors || []).length) {
        installPlan = plan; await gotoStep('install');
        banner('Downloaded, but the install plan has a problem: see step ' + stepNo('install') + '.', 'err');
        return;
      }
      await api('/api/guide/install-execute', {root, zip_path: zip, verify: true, confirm: true});
      watchJob(async () => { document.getElementById('vpxupd').innerHTML = ''; installPlan = null; await refreshUpdates(true); await render(); banner(`Installed ${r.name || r.tag} (and the newest MediaLoop).`, 'ok'); });
    });
  });
}
/* ---------- native scan & migrate (steps 1 and 5): the migrator's own API ---------- */
const OPT_GROUPS = __OPTGROUPS__;
let MIG = {state:null, filter:'all', q:'', sel:new Set(), loaded:false, sort:'name'};

async function migState() { MIG.state = await api('/api/state'); return MIG.state; }
// Start a table scan only when one is needed: never while one is running (its progress is shown instead), and not
// again when this session's last scan already used these options (unless force).  'started' | 'skipped' | 'busy'
async function startScan(st, opts, force) {
  if ((st.job || {}).status === 'running') {
    banner('A scan or migration is already running: its progress is in the bar at the top.', 'warn');
    if (!JOB_RUNNING) legacyJob(async () => { await render(); });
    return 'busy';
  }
  const scanned = !!(S.steps.find(z => z.id === 'migrate') || {}).scanned;
  const last = st.scan_options || null;
  const same = last && Object.keys(opts || {}).every(k => JSON.stringify(last[k]) === JSON.stringify(opts[k]));
  if (!force && scanned && same) return 'skipped';
  await api('/api/scan', {paths: st.paths, options: opts, media_only: false});
  return 'started';
}
// A scan / migration started on any page: its progress shows in the status bar at the top (#jobbar)
let JOB_RUNNING = false, JOB_KIND = '';
function setJobRunning(on) {
  JOB_RUNNING = on;
  ['st-check', 'st-rescan', 'mig-scan', 'scan-now'].forEach(id => { const b = document.getElementById(id); if (b) b.disabled = on; });
  if (S) drawScanLine();
}
function legacyJob(onDone) {
  const bar = document.getElementById('jobbar'), msg = document.getElementById('jobmsg'), prog = document.getElementById('jobprog');
  bar.style.display = 'flex';
  setJobRunning(true);
  clearInterval(jobTimer);
  const cancel = document.getElementById('jobcancel');
  cancel.onclick = () => api('/api/cancel', {}).catch(() => {});
  const tick = async () => {
    let j; try { j = await api('/api/job'); } catch (e) { return; }
    const job = j.job || {};
    msg.textContent = (job.message || '') + (job.current_item ? ' \u00b7 ' + job.current_item : '');
    if (JOB_KIND !== (job.kind || '')) { JOB_KIND = job.kind || ''; drawBar(); }
    prog.value = job.total ? Math.round(100 * job.current / job.total) : 0;
    prog.style.display = job.total ? 'inline-block' : 'none';
    if (job.status !== 'running') {
      clearInterval(jobTimer); bar.style.display = 'none';
      setJobRunning(false); JOB_KIND = '';
      cancel.onclick = () => api('/api/guide/job-cancel', {});
      if (job.status === 'error') banner(job.error || job.message || 'The job failed.', 'err');
      else if (job.status === 'cancelled') banner('Cancelled.', 'err');
      if (onDone) await onDone(job);
    }
  };
  jobTimer = setInterval(tick, 700); tick();
}

/* ----- folders (step 1) ----- */
async function drawFolders(el) {
  const st = await migState();
  const meta = st.path_meta || {};
  const keys = Object.keys(meta);
  const POPPER_KEYS = ['source_popper_db', 'source_popper_media', 'source_pupvideos'];
  const noPop = !!((S.steps.find(x => x.id === 'popper') || {}).skip);
  const card = k => {
    const m = meta[k], v = (st.paths || {})[k] || '';
    const dot = m.exists ? 'ok' : (v ? 'err' : 'muted');
    const status = m.exists ? (m.summary || 'found') : (v ? 'not found' : 'not set');
    return `<div class="fcard${noPop && POPPER_KEYS.includes(k) ? ' skipped' : ''}"><div class="fhead"><strong>${esc(m.label)}</strong><span class="small ${dot}">\u25CF ${esc(status)}</span></div>
      <div class="frow"><input type="text" data-key="${esc(k)}" value="${esc(v)}" placeholder="${m.kind === 'file' ? 'File' : 'Folder'} on this PC">
        <button type="button" class="small-btn fbrowse" data-key="${esc(k)}" data-kind="${esc(m.kind)}">Browse\u2026</button></div></div>`;
  };
  const fsStep = S.steps.find(z => z.id === 'cabinet') || {};
  const foldersDone = (fsStep.items || []).slice(1).every(i => i.done) && keys.some(k => meta[k].exists);
  if (foldersDone && isLocked('folders')) {
    const found = keys.filter(k => meta[k].exists && !(noPop && POPPER_KEYS.includes(k))).length;
    const tbl = meta.source_tables && meta.source_tables.exists ? ` &middot; 10.8 tables: <code>${esc((st.paths || {}).source_tables || '')}</code>${meta.source_tables.summary ? ' (' + esc(meta.source_tables.summary) + ')' : ''}` : '';
    el.innerHTML = lockedBox('folders', 'vPin folders', `<strong>${found} folder${found === 1 ? '' : 's'} found</strong>${tbl}${noPop ? ' &middot; PinUP Popper not used' : ''}`);
    bindLocks(el);
    return;
  }
  el.innerHTML = `<div class="decision"><h3>vPin folders${foldersDone ? lockBtn('folders') : ''}</h3>
      <div class="row"><button id="f-disc" class="primary">Auto-Discover</button>
        <label class="small">Backup drive or folder <span class="muted">(optional; leave empty on the vPin)</span></label>
        <input type="text" id="f-root" value="${esc(st.scan_root || '')}" style="flex:0 1 260px;min-width:160px"></div>
      <div class="row"><label><input type="checkbox" id="cab-nopop" ${noPop ? 'checked' : ''}> I don't use PinUP Popper</label><span class="small muted">The Popper folders below are greyed out and skipped.</span></div>
      <div class="fgrid">${keys.filter(k => meta[k].primary).map(card).join('')}</div>
      <details class="fmore"><summary>More folders (music, user, scripts, POV, ROMs, NVRAM, AltSound, AltColor, VPMAlias ...)</summary>
        <div class="fgrid">${keys.filter(k => !meta[k].primary).map(card).join('')}</div></details></div>`;
  bindLocks(el);
  el.querySelector('#cab-nopop').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_skip', value:e.target.checked}); await render(); }));
  el.querySelector('#f-disc').addEventListener('click', () => guard(async () => {
    const r = await api('/api/discover', {scan_root: el.querySelector('#f-root').value.trim()});
    MIG.state = Object.assign(MIG.state || {}, r); MIG.state.path_meta = r.path_meta;
    await render();
    const pm = MIG.state.path_meta || {}, skipPop = !!((S.steps.find(x => x.id === 'popper') || {}).skip);
    const miss = Object.keys(pm).filter(k => pm[k].primary && !pm[k].exists && !(skipPop && ['source_popper_db', 'source_popper_media', 'source_pupvideos'].includes(k))).length;
    if (miss) { const b = document.getElementById('banner'); b.className = 'warn'; b.innerHTML = `<strong>Auto-Discover complete: ${miss} folder${miss === 1 ? '' : 's'} not found.</strong> Marked below; set ${miss === 1 ? 'it' : 'them'} by hand.`; }
    else { const b = document.getElementById('banner'); b.className = 'ok'; b.innerHTML = '<strong>Auto-Discover complete: all folders found.</strong> Check they are the right ones.'; }
  }));
  el.querySelectorAll('input[data-key]').forEach(inp => inp.addEventListener('change', () => guard(async () => {
    const r = await api('/api/guide/set-paths', {paths: {[inp.dataset.key]: inp.value}});
    MIG.state.paths = r.paths; MIG.state.path_meta = r.path_meta; await render();
  })));
  el.querySelectorAll('.fbrowse').forEach(b => b.addEventListener('click', () => guard(async () => {
    const inp = el.querySelector(`input[data-key="${b.dataset.key}"]`);
    const picked = await pickPath(b.dataset.kind, inp.value);
    if (picked) { inp.value = picked; inp.dispatchEvent(new Event('change')); }
  })));
}

/* a simple folder browser on the vPin (works from another PC too) */
async function pickPath(kind, start) {
  return new Promise(resolve => {
    const dlg = document.createElement('dialog'); dlg.className = 'fsdlg';
    let cur = start || '';
    const draw = async () => {
      let r; try { r = await api('/api/fs-list', {path: cur, kind}); } catch (e) { r = {error: e.message, entries: []}; }
      cur = r.path || cur;
      dlg.innerHTML = `<h3>${kind === 'file' ? 'Choose a file' : 'Choose a folder'}</h3>
        <div class="small"><code>${esc(cur || 'This PC')}</code></div>${r.error ? `<div class="err small">${esc(r.error)}</div>` : ''}
        <div class="fslist">${r.parent !== undefined && cur ? `<div class="fsitem" data-p="${esc(r.parent || '')}" data-d="1">\u2191 ..</div>` : ''}
          ${(r.entries || []).map(e => `<div class="fsitem" data-p="${esc(e.path)}" data-d="${e.is_dir ? 1 : 0}">${e.is_dir ? '\uD83D\uDCC1' : '\uD83D\uDCC4'} ${esc(e.name)}</div>`).join('')}</div>
        <div class="row">${kind !== 'file' ? '<button id="fs-use" class="primary">Use this folder</button>' : ''}<button id="fs-cancel">Cancel</button></div>`;
      dlg.querySelectorAll('.fsitem').forEach(it => it.addEventListener('click', () => {
        if (it.dataset.d === '1') { cur = it.dataset.p; draw(); }
        else { dlg.close(); dlg.remove(); resolve(it.dataset.p); }
      }));
      const use = dlg.querySelector('#fs-use'); if (use) use.addEventListener('click', () => { dlg.close(); dlg.remove(); resolve(cur); });
      dlg.querySelector('#fs-cancel').addEventListener('click', () => { dlg.close(); dlg.remove(); resolve(''); });
    };
    document.body.appendChild(dlg); dlg.showModal(); draw();
    dlg.addEventListener('cancel', () => { dlg.remove(); resolve(''); });
  });
}

/* ----- options, scan and migrate (step 5) ----- */
function optionRows(opts, locked) {
  const row = ([key, inverted, label, what]) => {
    const on = inverted ? !opts[key] : !!opts[key];
    const dis = locked || (key === 'skip_menu_media' && !opts.copy_media) || (key === 'force_dmd_ini' && !(opts.migrate_dmd_positions || opts.generate_nix));
    return `<label class="opt ${dis ? 'dim' : ''}"><input type="checkbox" class="migopt" data-key="${key}" data-inv="${inverted ? 1 : 0}" ${on ? 'checked' : ''} ${dis ? 'disabled' : ''}>
      <span><strong>${esc(label)}</strong><span class="hint">${esc(what)}</span></span></label>`;
  };
  return `<div class="cols2"><div><h4 class="sub">Exceptions</h4><p class="small muted" style="margin-top:0">Leave these unticked to migrate everything the VPX 10.9 way. Tick one only to keep something out.</p>
    <div class="opts">${OPT_GROUPS.exceptions.map(row).join('')}</div></div>
    <div><h4 class="sub">Extras</h4><p class="small muted" style="margin-top:0">Off unless ticked.</p>
    <div class="opts">${OPT_GROUPS.extras.map(row).join('')}</div></div></div>
    <div class="row"><label class="small">Renamed (parked) backglasses</label>
      <select id="mo-parked" ${locked ? 'disabled' : ''}><option value="auto">Find them automatically</option><option value="none">Ignore them</option></select>
      ${(opts.migrate_dmd_positions || opts.generate_nix) ? `<label class="small">DMD screen position X,Y <span class="muted">(optional; found automatically on the vPin)</span></label><input type="text" id="mo-origin" value="${esc(opts.dmd_origin || '')}" style="flex:0 1 160px;min-width:110px" ${locked ? 'disabled' : ''}>` : ''}</div>`;
}
function readOptions(root, opts) {
  const o = Object.assign({}, opts);
  root.querySelectorAll('.migopt').forEach(c => { o[c.dataset.key] = c.dataset.inv === '1' ? !c.checked : c.checked; });
  const pk = root.querySelector('#mo-parked'); if (pk) o.parked_b2s = pk.value;
  const og = root.querySelector('#mo-origin'); if (og) o.dmd_origin = og.value.trim();
  return o;
}
const MODES = [
  ['hardlink', 'Hardlink', 'Saves space: files that do not change are shared with 10.8 (one NTFS drive). Settings and saves are copied.'],
  ['copy', 'Copy', 'A full second copy. Uses the most space; 10.8 stays completely untouched.'],
  ['move', 'Move', 'Moves files only one table uses out of 10.8. Shared files, high scores, Popper media and PuP packs are copied.'],
];

async function drawMigrate(s, el, x) {
  const st = await migState();
  const opts = st.options || {};
  const tables = st.tables || [];
  const scanned = tables.length > 0 || !!st.scan_summary;
  const sum = st.scan_summary || {};
  const mode = opts.mode || 'copy';
  const drive = ((await api('/api/guide/layout-detect', {}).catch(() => ({}))).drive || []);
  const hlNote = `<strong>With Hardlink, 10.8 and 10.9 share some files.</strong> Nothing is moved or broken: the table (<code>.vpx</code>), script (<code>.vbs</code>), backglass (<code>.directb2s</code>), ROMs, PuP pack videos, music and Popper media are one file with a name in each version.
      Changing one of those files (for example editing a script for 10.9) changes it for 10.8 too, and the change may not work in 10.8. Saving a table from VPX 10.9, or replacing a file with a new download, gives 10.9 its own copy, so 10.8 keeps the old one.
      Table settings, high scores and other files VPX changes (<code>.ini</code>, <code>.nix</code>, nvram, cfg, <code>.info</code>) are always separate copies.`;
  const driveLine = drive.length ? `<div class="small muted" style="margin:6px 0 0">${drive.map(esc).join(' ')}</div>` : '';
  const migrated = (S.steps.find(z => z.id === 'migrate') || {}).migrated || 0;
  const modeLabel = (MODES.find(m => m[0] === mode) || MODES[1])[1];
  const typeWarn = migrated ? `${migrated} table${migrated === 1 ? ' is' : 's are'} already migrated with ${modeLabel}. A new type applies only to files migrated from now on: tables already migrated keep theirs, because files already there are not copied again. The removal check (step 9) looks at each file, so a mix works. Unlock anyway?` : '';
  const typeBox = isLocked('migtype') && migChosen()
    ? sectHtml('migtype', 'Migration type <span class="stchip st-done" style="vertical-align:middle">Done</span> <span class="small muted" title="Locked">&#x1F512;</span>', esc(modeLabel), `
      <div class="row tight" style="margin:0"><span><strong>${esc(modeLabel)}</strong> <span class="small muted">${esc((MODES.find(m => m[0] === mode) || MODES[1])[2])}</span></span><button type="button" class="btn-outline lk-open" data-lk="migtype" ${typeWarn ? `data-warn="${esc(typeWarn)}"` : ''}>&#x1F513; Unlock to change</button></div>
      ${mode === 'hardlink' ? `<details style="margin-top:6px"><summary class="small"><strong>With Hardlink, 10.8 and 10.9 share some files</strong></summary><div class="small muted infoline">${hlNote.replace(/^<strong>[^<]*<\/strong>\s*/, '')}</div></details>` : ''}${driveLine}`)
    : sectHtml('migtype', `Migration type${migChosen() ? lockBtn('migtype') : ''}`, esc(modeLabel), `<div class="modes">${MODES.map(([k, l, d]) => `<button type="button" class="mode ${mode === k ? 'sel' : ''}" data-mode="${k}"><strong>${l}</strong><span class="hint">${esc(d)}</span></button>`).join('')}</div>
      ${driveLine}
      <div class="small muted infoline">${hlNote}</div>
      ${sum.hardlink_issue && mode === 'hardlink' ? `<div class="err small">${esc(sum.hardlink_issue)}</div>` : ''}`);
  // under the scan buttons: Advanced Options, indented and without a border of its own; then the Migration type
  el.querySelector('#mig-adv').innerHTML = `<details class="advplain advopts" ${(S.ui || {})['advopts'] ? 'open' : ''}><summary>Advanced Options <span class="small muted" style="font-weight:400">${scanned ? 'locked to the last scan; click Scan again to change them' : 'everything is migrated unless an exception is ticked'}</span></summary>
      <div id="mig-opts">${optionRows(opts, scanned)}</div></details>`;
  el.querySelector('#mig-type').innerHTML = typeBox;
  bindSects(el);
  const ao = el.querySelector('details.advopts');
  ao.addEventListener('toggle', () => api('/api/guide/open', {id:'advopts', open:ao.open}).then(() => { S.ui = S.ui || {}; S.ui.advopts = ao.open; }).catch(() => {}));
  const bindOpts = () => {
    const pk = el.querySelector('#mo-parked'); if (pk) pk.value = opts.parked_b2s === 'none' ? 'none' : 'auto';
    el.querySelectorAll('.migopt, #mo-parked, #mo-origin').forEach(c => { c.onchange = () => {
      Object.assign(opts, readOptions(el, opts));
      api('/api/guide/mig-options', {options: readOptions(el, opts)}).catch(() => {});  // remembered after a restart
      el.querySelector('#mig-opts').innerHTML = optionRows(opts, scanned); bindOpts();
    }; });
  };
  bindOpts();
  bindLocks(el);
  el.querySelectorAll('.mode').forEach(b => b.addEventListener('click', () => guard(async () => {
    opts.mode = b.dataset.mode;
    await api('/api/set-mode', {mode: b.dataset.mode});  // kept on the server, before and after a scan
    await api('/api/guide/mig-options', {options: {mode: b.dataset.mode}});  // and remembered after a restart
    await render();
  })));
  const doScan = () => guard(async () => {
    const o = readOptions(el, opts);
    if (await startScan(await migState(), o, true) === 'busy') return;
    MIG.sel = new Set(); MIG.loaded = false;
    legacyJob(async job => {
      await render();
      if (job.status !== 'done') return;
      const ts = ((await migState()).tables || []);
      const n = ts.filter(t => (t.tags || []).includes('action-needed') || (t.missing || []).length).length;
      statusBanner('Scan complete', n, n === 1 ? 'table' : 'tables', 'USER ACTION NEEDED or Missing; marked yellow below.', 'Tick the tables to migrate, then Migrate.');
    });
  });
  const doReset = () => guard(async () => { await api('/api/reset-scan', {}); MIG.sel = new Set(); await render(); });
  MIG.scanAction = doScan; MIG.resetAction = doReset;  // the Scan results bar (drawResults) uses these
  if (!scanned) {
    el.querySelector('#mig-top').innerHTML = `<div class="decision"><h3>Scan results <span class="small muted" style="font-weight:400">not scanned yet</span></h3>
      <div class="scanbar"><button id="mig-scan" class="primary">Scan the tables</button><a class="btnlink" href="/api/guide/scan-export.json" download><button type="button" class="btn-outline" title="One JSON file with the reason for every table, to send to whoever helps you">Export scan results</button></a></div>
      <p class="small muted" style="margin:0">Scanning only reads; nothing is copied until Migrate. Export scan results saves one JSON file with what is in 10.8 and 10.9 and the reason for each table, to send to whoever helps you.</p></div>`;
  }
  const sbtn = el.querySelector('#mig-scan'); if (sbtn) sbtn.addEventListener('click', doScan);
  if (scanned) drawResults(el.querySelector('#mig-top'), el, st);
}

function drawResults(top, el, st) {
  const tables = st.tables || [];
  if (!MIG.loaded) { MIG.sel = new Set(tables.filter(t => t.selected && !t.migrated && !t.partial_new).map(t => t.stem)); MIG.loaded = true; }  // tables already in 10.9 with files to add stay unticked
  if (DMD_PENDING && tables.length) {  // Prepare (step 6's DMD positions): tick exactly the tables to migrate again
    const want = DMD_PENDING; DMD_PENDING = null;
    const can = tables.filter(t => want.has(t.stem) && !t.migrated);
    MIG.sel = new Set(can.map(t => t.stem));
    setTimeout(() => banner(`${can.length} of ${want.size} table(s) ticked to get their DMD position. Review them, then click Migrate.` + (can.length < want.size ? ' The others have nothing new to write: Scan again after closing VPX, or check them in step 6.' : ''), can.length ? 'ok' : 'err'), 0);
  }
  const sum = st.scan_summary || {};
  const has = (t, tag) => (t.tags || []).includes(tag);
  const cnt = tag => tables.filter(t => has(t, tag)).length;
  const cat = t => (t.migrated || ((t.exec_counts || {}).copied || 0) + ((t.exec_counts || {}).moved || 0) + ((t.exec_counts || {}).hardlinked || 0) > 0 && !t.partial_new) ? 'done' : t.partial_new ? 'add' : 'new';
  const attn = t => has(t, 'action-needed') || has(t, 'missing-rom') || has(t, 'errors');
  const nNew = tables.filter(t => cat(t) === 'new').length, nAdd = tables.filter(t => cat(t) === 'add').length, nDone = tables.filter(t => cat(t) === 'done').length, nAttn = tables.filter(attn).length;
  const F = [['all', 'All', tables.length], ['action-needed', 'User action needed', cnt('action-needed')], ['missing-rom', 'Missing ROM', cnt('missing-rom')],
    ['missing-b2s', 'No backglass or PuP', cnt('missing-b2s')], ['errors', 'Errors', cnt('errors')]];
  const matches = (t, f) => f === 'all' || (f === 'new' || f === 'add' || f === 'done' ? cat(t) === f : f === 'attn' ? attn(t) : has(t, f));
  const shown = tables.filter(t => matches(t, MIG.filter) && (!MIG.q || [t.stem, t.rom, t.pup_pack].join(' ').toLowerCase().includes(MIG.q)));
  shown.sort((a, b) => MIG.sort === 'size' ? (b.size_bytes || 0) - (a.size_bytes || 0) : a.stem.localeCompare(b.stem, undefined, {sensitivity:'base'}));
  const disk = sum.disk || {};  // free space of the destination drive (the server checks it again when Migrate starts)
  const selBytes = tables.filter(t => MIG.sel.has(t.stem)).reduce((n, t) => n + (disk.same_drive === false ? (t.size_bytes || 0) : (t.new_disk_bytes || 0)), 0);
  const noRoom = !!disk.available && selBytes > (disk.free_bytes || 0), tight = !!disk.available && !noRoom && selBytes > 0 && (disk.free_bytes || 0) - selBytes < 256 * 1048576;
  const roomLine = noRoom ? `<div class="small err" style="margin-top:4px"><strong>Not enough free space on ${esc(disk.drive_label)}</strong> &mdash; the ticked tables need ${fmt(selBytes)} and ${esc(disk.free_fmt)} is free (short by ${fmt(selBytes - disk.free_bytes)}). Untick tables or free some space.</div>`
    : tight ? `<div class="small warn" style="margin-top:4px">Low free space on ${esc(disk.drive_label)}: ${esc(disk.free_fmt)} free, ${fmt(selBytes)} needed.</div>` : '';
  const notes = (t, kind) => (t.notes || []).filter(n => n.kind === kind);
  const line = (n, cls, tag) => `<div class="note ${cls}" title="${esc(n.full)}"><span class="ntag">${tag}</span>${esc(n.short)}</div>`;
  // yellow: needs attention or action (when not 0); blue: information
  const pendingN = cnt('pending');
  const catBox = (k, num, lbl, sub, cls) => `<button type="button" class="cat ${cls} ${MIG.filter === k ? 'on' : ''}" data-f="${k}" title="Show these tables"><span class="num">${num}</span><span class="lbl">${lbl}</span><span class="sub">${sub}</span></button>`;
  top.innerHTML = `<div class="decision"${nNew || nAdd ? ' style="border-left-color:var(--warn)"' : ''}><h3>Scan results <span class="small muted" style="font-weight:400">${tables.length} tables &middot; ${esc(sum.mode_label || '')} into <code>${esc(sum.dest_tables || '')}</code></span></h3>
    <div class="cats">${catBox('new', nNew, 'Not in 10.9 yet', 'new tables to migrate', nNew ? 'c-attn' : '')}${catBox('add', nAdd, 'In 10.9, files to add', 'for example .info, settings files', nAdd ? 'c-attn' : '')}${catBox('done', nDone, 'Up to date', 'nothing to do', 'c-ok')}${catBox('attn', nAttn, 'Needs you', 'user action, missing ROM, errors', nAttn ? 'c-err' : '')}</div>
    <div class="scanbar"><button id="mig-scan" class="primary">Scan again</button><button id="mig-reset">Clear the scan</button>
      <a class="btnlink" href="/api/guide/scan-export.json" download><button type="button" class="btn-outline" title="One JSON file with the reason for every table, to send to whoever helps you">Export scan results</button></a>
      <a class="btnlink" href="/api/guide/report.html" download><button type="button" class="btn-outline">HTML report</button></a>
      <a class="btnlink" href="/api/guide/report.csv" download><button type="button" class="btn-outline">CSV report</button></a></div>
    <div class="scanbar"><button id="r-go" class="primary" ${MIG.sel.size ? '' : 'disabled'}>Migrate ${MIG.sel.size} selected table${MIG.sel.size === 1 ? '' : 's'}</button>
      <span class="small muted">${MIG.sel.size} ticked &middot; new disk space ${fmt(selBytes)}${disk.available ? ` of ${esc(disk.free_fmt)} free on ${esc(disk.drive_label)}` : ''} &middot; ${esc(sum.mode_label || '')}. Click a box above to see those tables below.</span></div>${roomLine}</div>`;
  let tb = el.querySelector('#mig-tables');
  if (!tb) { tb = document.createElement('div'); tb.id = 'mig-tables'; el.appendChild(tb); }
  tb.innerHTML = sectHtml('results', 'Tables', `${shown.length} of ${tables.length} shown${MIG.filter !== 'all' ? ' (filtered)' : ''} &middot; ${MIG.sel.size} ticked`, `
    <p class="small muted" style="margin:0 0 6px">Tables already in 10.9 with files to add start unticked: tick them (or <strong>Tick all that need files</strong>) and Migrate to add only the missing files.</p>
    <div class="row"><input type="text" id="r-q" placeholder="Search table, ROM or PuP pack" value="${esc(MIG.q)}" style="flex:0 1 280px">
      <select id="r-sort"><option value="name">Sort by name</option><option value="size">Sort by size</option></select>
      <button id="r-sel">Select shown</button><button id="r-desel">Deselect shown</button><button id="r-clean">Select tables with no user action</button><button id="r-addall">Tick all that need files</button></div>
    <div class="pills">${F.map(([k, l, n]) => `<button class="pill ${MIG.filter === k ? 'active' : ''}" data-f="${k}">${l} (${n})</button>`).join('')}</div>
    <div class="tscroll"><table class="results"><thead><tr><th></th><th>Table</th><th>Size</th><th>ROM</th><th>PuP pack</th><th>Action</th><th>Table info</th><th>Missing</th></tr></thead><tbody>
    ${shown.map(t => {
      const ec = t.exec_counts || {};
      const done = (ec.copied || 0) + (ec.moved || 0) + (ec.hardlinked || 0) + (ec.created || 0);
      const badge = ec.failed ? `<span class="stchip st-changed">failed ${ec.failed}</span>` : t.migrated || done ? '<span class="stchip st-done">migrated</span>' : t.partial_new ? `<span class="stchip st-todo" title="Already in 10.9. Migrating adds these files only (the first ones in the list), nothing else changes.">${t.partial_new} file${t.partial_new === 1 ? '' : 's'} to add</span>` : '';
      const rom = t.rom ? `<code class="nw">${esc(t.rom)}</code>${t.parent_roms.length ? `<div class="small muted">needs ${t.parent_roms.map(esc).join(', ')}</div>` : ''}` : `<span class="muted">${t.rom_source === 'non-ROM (Original/EM)' ? 'no ROM (original / EM)' : 'none'}</span>`;
      const act = notes(t, 'user').map(n => line(n, 'n-user', 'USER ACTION NEEDED')).concat(notes(t, 'fixed').map(n => line(n, 'n-fixed', 'FIXED BY APP'))).join('');
      return `<tr class="${t.migrated ? 'dim' : ''}"><td><input type="checkbox" class="r-chk" data-s="${esc(t.stem)}" ${MIG.sel.has(t.stem) ? 'checked' : ''} ${t.migrated ? 'disabled title="Already in 10.9"' : ''}></td>
        <td><strong>${esc(t.stem)}</strong> ${badge}<details class="small"><summary>${t.transfer_count} files</summary><ul class="files">${t.transfers.map(tr => `<li><span class="tag">${esc(tr.action)}</span> <code>${esc(tr.rel)}</code>${tr.size ? ` <span class="muted">${esc(tr.size)}</span>` : ''}${tr.status ? ` <span class="muted">[${esc(tr.status)}]</span>` : ''}</li>`).join('')}</ul></details></td>
        <td class="nowrap">${esc(t.size)}${t.new_disk_bytes !== t.size_bytes ? `<div class="small muted">new ${esc(t.new_disk)}</div>` : ''}</td>
        <td>${rom}</td><td>${t.pup_pack ? `<code class="nw">${esc(t.pup_pack)}</code>` : '<span class="muted">-</span>'}</td>
        <td>${act || '<span class="muted">-</span>'}</td>
        <td>${notes(t, 'info').map(n => line(n, 'n-info', 'INFO')).join('') || '<span class="muted">-</span>'}</td>
        <td>${(t.missing || []).map(m => `<div class="note n-miss">${esc(m)}</div>`).join('') || '<span class="muted">-</span>'}</td></tr>`;
    }).join('') || '<tr><td colspan="8" class="muted">Nothing matches.</td></tr>'}</tbody></table></div>
  `);
  bindSects(tb);
  const redraw = () => drawResults(top, el, st);
  tb.querySelector('#r-sort').value = MIG.sort;
  tb.querySelector('#r-sort').addEventListener('change', e => { MIG.sort = e.target.value; redraw(); });
  const q = tb.querySelector('#r-q');
  q.addEventListener('input', () => { MIG.q = q.value.toLowerCase(); redraw(); const n = el.querySelector('#r-q'); n.focus(); n.setSelectionRange(n.value.length, n.value.length); });
  top.querySelectorAll('.cat[data-f]').forEach(b => b.addEventListener('click', () => { MIG.filter = MIG.filter === b.dataset.f ? 'all' : b.dataset.f; setSect('results', true); redraw(); }));
  tb.querySelectorAll('.pill[data-f]').forEach(b => b.addEventListener('click', () => { MIG.filter = b.dataset.f; redraw(); }));
  tb.querySelector('#r-addall').addEventListener('click', () => { tables.filter(t => cat(t) === 'add').forEach(t => MIG.sel.add(t.stem)); redraw(); });
  const sb = top.querySelector('#mig-scan'); if (sb && MIG.scanAction) sb.addEventListener('click', MIG.scanAction);
  const rb = top.querySelector('#mig-reset'); if (rb && MIG.resetAction) rb.addEventListener('click', MIG.resetAction);
  tb.querySelectorAll('.r-chk').forEach(c => c.addEventListener('change', () => { c.checked ? MIG.sel.add(c.dataset.s) : MIG.sel.delete(c.dataset.s); redraw(); }));
  const pick = on => shown.filter(t => !t.migrated).forEach(t => on ? MIG.sel.add(t.stem) : MIG.sel.delete(t.stem));
  tb.querySelector('#r-sel').addEventListener('click', () => { pick(true); redraw(); });
  tb.querySelector('#r-desel').addEventListener('click', () => { pick(false); redraw(); });
  tb.querySelector('#r-clean').addEventListener('click', () => { MIG.sel = new Set(tables.filter(t => !t.migrated && !has(t, 'action-needed') && !has(t, 'errors')).map(t => t.stem)); redraw(); });
  top.querySelector('#r-go').addEventListener('click', () => guard(async () => {
    if (!confirm(`Migrate ${MIG.sel.size} table(s) now (${st.options.mode || 'copy'})? The 10.8 tables stay where they are.`)) return;
    if (noRoom && !confirm(`Not enough free space on ${disk.drive_label} (${fmt(selBytes)} needed, ${disk.free_fmt} free). Migrate anyway? It may stop part-way.`)) return;
    await api('/api/execute', {stems: [...MIG.sel], allow_low_space: noRoom});
    const did = [...MIG.sel];
    legacyJob(async job => {
      MIG.loaded = false; await render();
      if (job.status !== 'done') return;
      const ts = ((await migState()).tables || []).filter(t => did.includes(t.stem));
      const n = ts.filter(t => (t.tags || []).includes('action-needed') || (t.tags || []).includes('errors') || (t.missing || []).length).length;
      statusBanner('Migration complete', n, n === 1 ? 'table' : 'tables', 'Marked yellow below.', `${did.length} table${did.length === 1 ? '' : 's'} migrated. Next: Health Check (step ${stepNo('settings')}).`);
    });
  }));
}

/* ---------- step bodies: (step, main, {main, below, adv}) ---------- */
const BODY = {};
BODY.before = async (s, el, x) => {
  el.innerHTML = `<p>Back up all Visual Pinball related folders. Depending on the backup software, it may store hardlinked files twice, this is normal. More advanced backup software will store the file once, even with multiple hardlinks.</p>
    <div class="row"><label class="big"><input type="checkbox" id="tick-backup" ${s.backup ? 'checked' : ''}> I have a full backup of the vPin</label></div>`;
  el.querySelector('#tick-backup').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'backup', value:e.target.checked}); await render(); }));
};
/* Lock and fold a set-once section: isLocked(id) is true when it is done and the user has not unlocked it */
// They stay open while you work on them, and lock when you leave the step (or click Lock).
const isLocked = id => !!(S.ui || {})['lock:' + id];
const saveLock = async (id, locked) => { await api('/api/guide/open', {id: 'lock:' + id, open: locked}); S.ui = S.ui || {}; S.ui['lock:' + id] = locked; };
const setLock = (id, locked) => guard(async () => { await saveLock(id, locked); await render(); });
const migChosen = () => !!(((S.settings || {}).mig_options) || {}).mode;  // picked by the user (not the default Copy)
const LOCK_ON_LEAVE = {  // step -> its set-once sections, each locked on leaving the step when it is done
  migrate: () => [['migtype', migChosen()]],
  cabinet: st => [['where', !!st.where_chosen], ['folders', !!(st.items && st.items[1] && st.items[1].done)]],
  layout: () => [['layout', !!(S.layout && S.layout.kind)]],
};
const lockedBox = (id, title, summary, warn) => `<div class="decision"><h3>${title} <span class="stchip st-done" style="vertical-align:middle">Done</span> <span class="small muted" title="Locked">&#x1F512;</span></h3>
  <div class="row tight" style="margin:0"><span>${summary}</span><button type="button" class="btn-outline lk-open" data-lk="${id}" ${warn ? `data-warn="${esc(warn)}"` : ''}>&#x1F513; Unlock to change</button></div></div>`;
const lockBtn = id => ` <button type="button" class="btn-outline small-btn lk-close" data-lk="${id}" style="margin-left:8px;vertical-align:middle">&#x1F512; Lock</button>`;
const bindLocks = root => {
  root.querySelectorAll('.lk-open').forEach(b => b.addEventListener('click', () => { if (b.dataset.warn && !confirm(b.dataset.warn)) return; setLock(b.dataset.lk, false); }));
  root.querySelectorAll('.lk-close').forEach(b => b.addEventListener('click', () => setLock(b.dataset.lk, true)));
};
BODY.cabinet = async (s, el, x) => {
  const cfg = S.settings || {}, w = s.where_chosen ? S.where : '';
  const opt = (v, title, sub) => `<label class="opt ${w === v ? 'sel' : ''}"><input type="radio" name="where" value="${v}" ${w === v ? 'checked' : ''}> <strong>${title}</strong><span class="muted small"> ${sub}</span></label>`;
  const whereLocked = !!w && isLocked('where');
  const whereSum = `<strong>${{cabinet: 'On the vPin', remote: 'On a remote PC', backup: 'On a backup copy'}[w] || ''}</strong>${w !== 'cabinet' && (cfg.remote_local || cfg.remote_cabinet) ? ` <span class="small muted">(${esc(cfg.remote_local || '?')} here is ${esc(cfg.remote_cabinet || '?')} on the vPin)</span>` : ''}`;
  el.innerHTML = whereLocked ? lockedBox('where', 'Where is the wizard running?', whereSum) : `<div class="decision"><h3>Where is the wizard running?${w ? lockBtn('where') : ''}</h3>
      <div class="opts">${opt('cabinet', 'On the vPin', 'every step works')}${opt('remote', 'On a remote PC', 'the vPin on a mapped drive or share')}${opt('backup', 'On a backup copy', 'of the vPin')}</div>
      <div id="remote-map" style="display:${w === 'remote' || w === 'backup' ? 'block' : 'none'}">
        <div class="lrow"><span class="lab">Drive as seen here</span><input type="text" id="rm-local" placeholder="Z:\\" value="${esc(cfg.remote_local || '')}"></div>
        <div class="lrow"><span class="lab">Same folder on the vPin</span><input type="text" id="rm-cab" placeholder="C:\\" value="${esc(cfg.remote_cabinet || '')}"></div>
      </div></div>`;
  if (s.discover_note) el.insertAdjacentHTML('afterbegin', `<div class="notice">${esc(s.discover_note)}</div>`);
  x.below.innerHTML = '<div id="folders"></div>';
  x.adv.innerHTML = w === 'remote' || w === 'backup' ? `<p>Enter the vPin's drive as the backup drive or folder in the folders box. Fill in the two drive fields so the Popper values use the vPin's own paths (for example <code>Z:\\</code> here is <code>C:\\</code> on the vPin). Hardlinks do not work across a share: use Copy. Do not change Popper's database over the network while Popper runs.</p>` : '';
  const setting = (key, value) => guard(async () => { await api('/api/guide/setting', {key, value}); await render(); });
  bindLocks(el);
  el.querySelectorAll('input[name=where]').forEach(r => r.addEventListener('change', () => setting('where', r.value)));
  for (const [id, key] of [['rm-local', 'remote_local'], ['rm-cab', 'remote_cabinet']]) {
    const inp = el.querySelector('#' + id);
    if (inp) inp.addEventListener('change', () => guard(async () => { await api('/api/guide/setting', {key, value:inp.value}); }));
  }
  await drawFolders(x.below.querySelector('#folders'));
};
const KIND_LABEL = {unified:'Unified', default:'Default'};
let LAYOUT = {vals:null, kind:'', timer:null, saveTimer:null};
const splitRoot = p => { const t = (p || '').trim().replace(/[\\\/]+$/, ''); const i = Math.max(t.lastIndexOf('\\'), t.lastIndexOf('/'));
  if (i < 0) return {base:t, sub:''}; let b = t.slice(0, i); if (/^[A-Za-z]:$/.test(b)) b += '\\'; return {base:b, sub:t.slice(i + 1)}; };
const joinRoot = v => { const b = (v.base || '').trim().replace(/[\\\/]+$/, ''); const n = (v.sub || '').trim().replace(/^[\\\/]+|[\\\/]+$/g, '');
  return v.make && n ? b + '\\' + n : (v.base || '').trim(); };
/* Recheck all drive paths and path settings (step 3): a read-only list; each fix is its own button and asks first */
const RECHECK = {items:null, summary:null, note:'', busy:false, keep:new Set(), plan:null, open:false};
const recheckHtml = () => `<div class="decision" id="rc-box"><div class="row tight" style="margin:0"><button type="button" class="btn-outline" id="rc-run">Recheck all drive paths and path settings</button>
  <span class="small muted">Reads only. Nothing changes until you click a fix.</span></div><div id="rc-out"></div></div>`;
const rcPaint = el => {
  const out = el.querySelector('#rc-out'); if (!out) return;
  if (RECHECK.busy) { out.innerHTML = '<p class="small muted" style="margin:8px 0 0">Checking...</p>'; return; }
  if (RECHECK.note) { out.innerHTML = `<p class="small" style="margin:8px 0 0">${esc(RECHECK.note)}</p>`; return; }
  if (!RECHECK.items) { out.innerHTML = ''; return; }
  const ic = {ok:'\u2713', warn:'\u26A0', bad:'\u2717', info:'\u2022'}, cls = {ok:'ok', warn:'warn', bad:'err', info:'muted'};
  const all = RECHECK.items.map((it, i) => ({it, i}));
  const todo = all.filter(x => (x.it.status === 'warn' || x.it.status === 'bad') && !RECHECK.keep.has(x.it.id));
  const rest = all.filter(x => !todo.includes(x));
  const row = ({it, i}) => `<div class="small" style="margin:6px 0"><span class="${cls[it.status]}">${ic[it.status]}</span> <strong>${esc(it.area)}:</strong> ${esc(it.title)}
    ${it.detail ? `<div class="muted">${esc(it.detail)}</div>` : ''}
    ${(it.status === 'warn' || it.status === 'bad') && !RECHECK.keep.has(it.id) ? `<div class="row tight" style="margin:4px 0 0">${it.fix ? `<button type="button" class="btn-outline small-btn rc-fix" data-i="${i}">${esc(it.fix.label)}</button>` : ''}
      <button type="button" class="btn-outline small-btn rc-keep" data-i="${i}">Keep it as it is</button></div>` : ''}
    ${RECHECK.plan && RECHECK.plan.i === i ? `<pre class="small" style="white-space:pre-wrap">${esc(RECHECK.plan.text)}</pre><button type="button" class="btn-outline small-btn rc-popper-go">Change Popper's database (a backup is made first)</button>` : ''}</div>`;
  const n = todo.length;
  const head = `${n ? n + ' thing' + (n === 1 ? '' : 's') + ' to look at' : 'Everything matches'}${RECHECK.summary ? ', ' + (RECHECK.summary.ok || 0) + ' checks fine' : ''}`;
  out.innerHTML = `<details id="rc-det" class="small" style="margin-top:8px"${RECHECK.open || n ? ' open' : ''}><summary><strong>Path check: ${head}</strong></summary>`
    + todo.map(row).join('') + (rest.length ? `<details class="small"><summary>All other checks (${rest.length})</summary>${rest.map(row).join('')}</details>` : '') + '</details>';
  const det = out.querySelector('#rc-det'); if (det) det.addEventListener('toggle', () => { RECHECK.open = det.open; });
  out.querySelectorAll('.rc-keep').forEach(b => b.addEventListener('click', () => { RECHECK.keep.add(RECHECK.items[+b.dataset.i].id); rcPaint(el); }));
  out.querySelectorAll('.rc-fix').forEach(b => b.addEventListener('click', () => guard(() => rcFix(el, +b.dataset.i))));
  const go = out.querySelector('.rc-popper-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const r = await api('/api/guide/popper-apply', {confirm:true, digest:RECHECK.plan.digest});
    RECHECK.plan = null; banner(r.message || 'Popper changed.', 'ok'); await rcRun(el); }));
};
const rcRun = async el => {
  RECHECK.busy = true; rcPaint(el);
  try { const r = await api('/api/guide/paths-recheck', {}); RECHECK.items = r.items; RECHECK.summary = r.summary; RECHECK.note = r.note || ''; }
  finally { RECHECK.busy = false; rcPaint(el); }
};
const rcFix = async (el, i) => {
  const it = RECHECK.items[i], f = it.fix;
  if (f.kind === 'use-install') {
    if (!confirm('Make the wizard use ' + f.root + ' as the VPX 10.9 install folder?\n\nNothing is moved or deleted; only the wizard\'s saved folder changes.')) return;
    await api('/api/guide/use-install', {root:f.root}); banner('Now using ' + f.root + '.', 'ok'); await rcRun(el); await render();
  } else if (f.kind === 'write-launcher') {
    if (!confirm(f.label + ' in ' + f.root + '?')) return;
    const r = await api('/api/guide/paths-recheck-launcher', {}); banner(r.message, 'ok'); await rcRun(el);
  } else if (f.kind === 'popper') {
    const r = await api('/api/guide/popper-plan', {});
    if (!r.can_auto) { banner('Not automatic: ' + (r.reason || 'change it in Popper\'s setup.'), 'warn'); return; }
    RECHECK.plan = {i, text:r.text || '', digest:r.digest}; rcPaint(el);
  }
};
const rcBind = el => { const b = el.querySelector('#rc-run'); if (b) b.addEventListener('click', () => { RECHECK.open = true; guard(() => rcRun(el)); }); rcPaint(el); if (RECHECK.open && !RECHECK.items && !RECHECK.busy) guard(() => rcRun(el)); };
BODY.layout = async (s, el, x) => {
  const det = await api('/api/guide/layout-detect', {});
  // the layout chosen in the wizard, else the one the saved settings describe (an install made before the wizard)
  const chosen = S.layout && S.layout.kind ? S.layout
    : (S.paths.vpx109_root ? {kind: S.layout_kind === 'default' ? 'default' : 'unified', root: S.paths.vpx109_root, tables: S.paths.dest_tables || ''} : null);
  if (!LAYOUT.vals) {
    // root = the folder VPX is installed in. In the form it is a path plus, optionally, a folder the wizard creates in it.
    // A suggestion is shown as path + new folder; a saved layout as the saved folder itself (nothing is added to it).
    const mk = (o, saved) => { const sp = splitRoot(o.root); return saved ? {root:o.root, tables:o.tables, base:o.root, sub:'VPinballX', make:false}
      : {root:o.root, tables:o.tables, base:sp.base, sub:sp.sub || 'VPinballX', make:!!sp.sub}; };
    LAYOUT.vals = {unified:mk(det.unified, false), default:mk(det.default, false)};
    if (chosen) LAYOUT.vals[chosen.kind] = mk(chosen, true);
    LAYOUT.kind = chosen ? chosen.kind : '';
  }
  const rec = k => k === det.recommended ? '<span class="rec">Suggested</span>' : '';
  const whyBox = d => `<div class="decision" id="lay-why"><h3>Why ${KIND_LABEL[d.recommended] || 'this layout'} is suggested</h3><p class="small" style="margin:0">${esc(d.why)}</p>
    ${(d.facts || []).length ? `<ul class="small" style="margin:6px 0 0;padding-left:18px">${d.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}</div>`;
  const laySaved = S.layout && S.layout.kind ? S.layout : null;
  if (laySaved && isLocked('layout')) {
    const warn = S.installed_version ? 'VPX 10.9 is already installed in ' + laySaved.root + '. Changing the layout now points the wizard at a different VPX folder: it does not move the install. Unlock anyway?' : '';
    el.innerHTML = lockedBox('layout', 'Layout', `<strong>${KIND_LABEL[laySaved.kind]}</strong>: program in <code>${esc(laySaved.root)}</code>${laySaved.kind === 'default' && laySaved.tables ? `, tables in <code>${esc(laySaved.tables)}</code>` : ''}`, warn);
    el.insertAdjacentHTML('beforeend', whyBox(det));
    el.insertAdjacentHTML('afterbegin', recheckHtml()); rcBind(el);
    bindLocks(el);
    return;
  }
  el.innerHTML = `${laySaved ? `<div class="row tight" style="margin:0 0 6px"><span class="small muted">Layout saved.</span>${lockBtn('layout')}</div>` : ''}<div class="cards2">
      <button type="button" class="lcard" data-kind="default"><span class="lh"><span class="radio"></span><h4>Default</h4>${rec('default')}</span>
        <span class="muted small">VPX's own layout. Program in its own folder, settings in <code>%APPDATA%\\VPinballX\\10.9</code>, tables in a chosen folder.</span></button>
      <button type="button" class="lcard" data-kind="unified"><span class="lh"><span class="radio"></span><h4>Unified</h4>${rec('unified')}</span>
        <span class="muted small">Everything under one folder: program, <code>Settings\\10.9</code> and <code>Tables</code>. One folder to back up.</span></button>
    </div>
    <div id="lay-fields"></div>
    <div id="lay-status" class="small"></div>` + whyBox(det);
  x.adv.innerHTML = `<div id="lay-preview"></div>
    <p class="small">Unified is not the old "legacy" layout VPX discourages: every table still gets its own folder and settings stay per VPX version. If VPX 10.9 is already installed, choosing another layout does not move it; the next install goes to the new folders.</p>`;
  el.insertAdjacentHTML('afterbegin', recheckHtml()); rcBind(el);
  const fields = el.querySelector('#lay-fields');
  const drawFields = () => {
    if (!LAYOUT.kind) { fields.innerHTML = '<p class="muted small">Click a box to choose. The suggested one fits what the wizard found on this PC (what it found is under Details).</p>'; return; }
    const v = LAYOUT.vals[LAYOUT.kind], sug = det[LAYOUT.kind];
    const chip = (k, val) => val && val !== v[k] ? `<button type="button" class="chip" data-fill="${k}" data-v="${esc(val)}">Use ${esc(val)}</button>` : '';
    const whereText = () => 'Visual Pinball 10.9 will be installed in <code>' + esc(v.root) + '</code>' + (v.make && v.root !== (v.base || '').trim() ? ' (the wizard creates this folder).' : '.');
    const rootRows = `
      <div class="lrow"><span class="lab">Path to install Visual Pinball into</span><input type="text" id="lf-base" value="${esc(v.base)}"> ${chip('root', sug.root)}</div>
      <div class="lrow"><span class="lab"></span><label><input type="checkbox" id="lf-make"${v.make ? ' checked' : ''}> Create a new folder in this path</label></div>
      ${v.make ? `<div class="lrow"><span class="lab">Name of the folder to create</span><input type="text" id="lf-sub" value="${esc(v.sub)}"></div>` : ''}
      <div class="small" id="lf-where" style="margin:4px 0 8px">${whereText()}</div>`;
    fields.innerHTML = LAYOUT.kind === 'default' ? rootRows + `
      <div class="lrow"><span class="lab">Tables folder</span><input type="text" id="lf-tables" value="${esc(v.tables)}"> ${chip('tables', sug.tables)}</div>` : rootRows;
    const mkBox = fields.querySelector('#lf-make');
    if (mkBox) mkBox.addEventListener('change', () => { v.make = mkBox.checked; v.root = joinRoot(v); drawFields(); schedule(true); });
    fields.querySelectorAll('input[type=text]').forEach(inp => {
      inp.addEventListener('input', () => { v.base = fields.querySelector('#lf-base').value; const sb = fields.querySelector('#lf-sub'); if (sb) v.sub = sb.value; v.root = joinRoot(v);
        const w = fields.querySelector('#lf-where'); if (w) w.innerHTML = whereText(); if (LAYOUT.kind === 'default') v.tables = fields.querySelector('#lf-tables').value; schedule(false); });
      inp.addEventListener('change', () => schedule(true));
      inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); schedule(true); } });
    });
    fields.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => { if (c.dataset.fill === 'root') { const sp = splitRoot(c.dataset.v); v.base = sp.base; v.sub = sp.sub || 'VPinballX'; v.make = !!sp.sub; v.root = c.dataset.v; } else { v[c.dataset.fill] = c.dataset.v; } drawFields(); check(true); }));
  };
  const paintKind = () => el.querySelectorAll('.lcard').forEach(c => { const on = c.dataset.kind === LAYOUT.kind; c.classList.toggle('sel', on); c.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  const isSaved = v => S.layout && S.layout.kind === LAYOUT.kind && S.layout.root === v.root.trim() && (LAYOUT.kind === 'unified' || S.layout.tables === v.tables.trim());
  const check = async save => {
    if (!LAYOUT.kind) return;
    const v = LAYOUT.vals[LAYOUT.kind];
    const r = await api('/api/guide/layout-check', {kind:LAYOUT.kind, root:v.root, tables:v.tables});
    const hl = r.hardlink === true ? '<span class="ok">\u2713 Same drive as the 10.8 tables: hardlinks possible.</span>'
      : r.hardlink === false ? '<span class="warn">Different drive from the 10.8 tables: the table step uses Copy.</span>' : '';
    const st = el.querySelector('#lay-status');
    st.innerHTML = r.ok ? `${hl}${r.free_gb != null ? ` <span class="muted">${r.free_gb} GB free.</span>` : ''}` : r.errors.map(e => `<div class="err">${esc(e)}</div>`).join('');
    const pv = x.adv.querySelector('#lay-preview');
    if (pv) pv.innerHTML = `<div class="decision"><h3>What this layout looks like</h3><pre>${esc(r.tree.join('\n'))}</pre>
      ${r.launch ? `<div class="small">Launch line: <code>${esc(r.launch)}</code></div>` : ''}<div class="small">Settings: <code>${esc(r.settings)}</code></div>
      ${r.warnings.map(w => `<div class="warn small">${esc(w)}</div>`).join('')}</div>`;
    if (save && r.ok && !isSaved(v)) {
      await api('/api/guide/layout-set', {kind:LAYOUT.kind, root:v.root, tables:v.tables});
      LAYOUT.vals = null;
      banner('Layout saved: ' + KIND_LABEL[LAYOUT.kind] + '. Nothing was created or moved.', 'ok');
      await render();
    }
  };
  const schedule = save => { clearTimeout(LAYOUT.timer); LAYOUT.timer = setTimeout(() => guard(() => check(save)), save ? 0 : 350); };
  bindLocks(el);
  el.querySelectorAll('.lcard').forEach(c => c.addEventListener('click', () => { LAYOUT.kind = c.dataset.kind; paintKind(); drawFields(); guard(() => check(true)); }));
  paintKind(); drawFields(); await check(false);
};

BODY.install = async (s, el, x) => {
  const lay = S.layout && S.layout.root ? S.layout : null;
  const root = lay ? lay.root : (S.paths.vpx109_root || '');
  const kind = lay ? lay.kind : (S.layout_kind || 'unified');
  el.innerHTML = `<div class="small">${root ? `<strong>${KIND_LABEL[kind]}</strong> layout: program in <code>${esc(root)}</code>${kind === 'default' ? `, tables in <code>${esc(S.paths.dest_tables)}</code>` : ''}. <a href="#" id="in-change">Change</a>` : '<span class="warn">Choose the layout first (step 3).</span> <a href="#" id="in-change">Choose</a>'}</div>
    <div class="decision" id="rel-box"><span class="muted">Looking up the newest 10.9 release on GitHub...</span></div>
    <div class="lrow"><span class="lab">Release zip</span><input type="text" id="in-zip" placeholder="C:\\Users\\<name>\\Downloads\\VPinballX-10.9.0-...-windows-x64-Release.zip" value="${esc(S.zip_path || '')}"></div>
    <div class="row"><button id="in-preview" class="btn-pending" ${root ? '' : 'disabled'}>Review Plan</button>
      <label id="in-confirm-lab" class="muted"><input type="checkbox" id="in-confirm" disabled> Plan Reviewed &amp; Approved</label>
      <button id="in-go" class="primary" disabled>Install / update</button></div>`;
  x.below.innerHTML = '<div id="in-plan"></div>' + (S.installed_version ? `<details class="adv" id="in-first"${iniExists() ? '' : ' open'}><summary>First start of VPX 10.9${iniExists() ? ' <span class="stchip st-done" style="vertical-align:middle">Done</span>' : ''}</summary><div><ul style="margin:4px 0 0;padding-left:18px">
      <li>Start VPX 10.9 with ${startExe()}${S.layout_kind !== 'default' ? ': it uses the Unified layout\'s settings, the same ones Popper uses' : ''}.</li>
      <li>The first time, VPX shows its own setup wizard. Finish it, or dismiss it with "Don't ask again". Don't import settings from the 10.8 install. The screen choices are corrected in the Health Check (step 6).</li>
      <li>That first start creates VPX 10.9's settings file, which the Health Check reads.</li></ul></div></details>` : '');
  if (s.moved_to) {
    el.insertAdjacentHTML('afterbegin', `<div class="notice changed"><strong>VPX 10.9 was moved.</strong> It is now in <code>${esc(s.moved_to)}</code>.
      <div class="row"><button id="in-use-moved" class="primary">Use ${esc(s.moved_to)}</button><span class="small">Updates the wizard's folders; nothing is moved or installed. The Health Check (step 6) then checks the folders in VPinballX.ini.</span></div></div>`);
    el.querySelector('#in-use-moved').addEventListener('click', () => guard(async () => { await api('/api/guide/use-install', {root: s.moved_to}); banner('Now using ' + s.moved_to + '.', 'ok'); await render(); }));
  }
  x.adv.innerHTML = `<p>VPX 10.9 for Windows is a ZIP, not an installer. The wizard unpacks it into the chosen layout. On an update it keeps the settings and tables and moves the replaced program files to <code>_previous</code>. The wizard keeps the <strong>MediaLoop</strong> plugin installed and current in VPX 10.9 by itself, also when VPX 10.9 was installed before the wizard (it brings Popper's FullDMD media back on the DMD screen for tables without a PuP pack).</p>
    <p>Only <code>VPinballX-10.9.\u2026-windows-x64-Release.zip</code> (the BGFX 64-bit build) is accepted; the "Legacy" zips are the old editor builds. If the zip's SHA-256 does not match the one GitHub lists, the install stops.</p>`;
  el.querySelector('#in-change').addEventListener('click', e => { e.preventDefault(); gotoStep('layout'); });
  const go = el.querySelector('#in-go'), conf = el.querySelector('#in-confirm');
  const rv = el.querySelector('#in-preview'), lab = el.querySelector('#in-confirm-lab');
  const paint = () => {
    const have = !!(installPlan && installPlan.ok);
    conf.disabled = !have; if (!have) conf.checked = false;
    lab.classList.toggle('muted', !have);
    const idle = !!S.installed_version && !el.querySelector('#in-zip').value.trim();  // installed, nothing new to plan
    rv.className = idle ? '' : conf.checked ? 'btn-done' : 'btn-pending';
    go.disabled = !(conf.checked && have);
  };
  conf.addEventListener('change', paint);
  const payload = () => ({root, zip_path: el.querySelector('#in-zip').value.trim(), verify:true});
  el.querySelector('#in-preview').addEventListener('click', () => guard(async () => {
    installPlan = await api('/api/guide/install-plan', payload());
    conf.checked = false;
    renderInstallPlan(x.below.querySelector('#in-plan'));
    paint();
  }));
  el.querySelector('#in-zip').addEventListener('input', () => { installPlan = null; x.below.querySelector('#in-plan').innerHTML = ''; paint(); });
  go.addEventListener('click', () => guard(async () => {
    await api('/api/guide/install-execute', Object.assign(payload(), {confirm:true}));
    watchJob(async () => { await refreshUpdates(true); await render(); });
  }));
  if (installPlan) renderInstallPlan(x.below.querySelector('#in-plan'));
  paint();
  api('/api/guide/release-info', {}).then(r => {
    const box = el.querySelector('#rel-box'); if (!box) return;
    if (r.error) { box.innerHTML = `<span class="warn">${esc(r.error)}</span> <a href="https://github.com/vpinball/vpinball/releases" target="_blank" rel="noopener">Open the releases page</a> <button type="button" id="rel-refresh" class="btn-outline">&#x21BB; Refresh version info</button>`;
      box.querySelector('#rel-refresh').addEventListener('click', () => guard(async () => { await render(); })); return; }
    const have = r.installed || (S.installed_version !== 'installed' ? S.installed_version : '');
    const newer = r.newer === true || (r.newer == null && r.same === false && !!have) || !have;
    const ib = r.installed_build, rb = r.release_build, rc = S.rc_build || 7447;
    const stat = !have ? ['new', 'Not installed yet'] : newer ? ['new', 'New version available'] : ['none', '\u2713 No newer version'];
    box.innerHTML = `<div class="relgrid">
        <span class="k">Installed version</span><span class="v">${have ? esc(have) : '<span class="muted">none</span>'}${ib ? `<span class="sub">build ${ib}</span>` : ''}</span>
        <span class="k">Latest on GitHub</span><span class="v">${esc(r.name || r.tag)} ${r.prerelease ? '<span class="badge b-attention">beta</span>' : ''}<span class="sub">${rb ? 'build ' + rb + ' &middot; ' : ''}${esc(r.published)} &middot; ${fmt(r.size)}</span></span>
      </div>
      ${ib && ib < rc ? `<p class="warn" style="margin:12px 0 0">Build ${ib} is older than ${rc} (the Release Candidate). ${rc} fixes Popper's keys (no more low-level keyboard mode), stops the backglass and DMD windows stalling the playfield, and brings the new DMD look. Update to it.</p>` : ''}
      <div class="relstat"><span class="st ${stat[0]}">${stat[1]}</span>
        ${have && newer ? `<button id="rel-dlin" class="primary" title="Download the newest build, check its install plan and install it, after one confirmation">Download &amp; Install</button>` : ''}
        <button id="rel-dl" class="${newer && !have ? 'dl-go' : 'dl-idle'}" title="${newer ? 'Download the newest build from GitHub; review the plan and install it below' : 'The newest build is installed; this downloads it again'}">${have && newer ? 'Download only' : 'Download it for me'}</button>
        <a href="${esc(r.page)}" target="_blank" rel="noopener">Release page</a>
        <span class="spacer"></span><button type="button" id="rel-refresh" class="btn-outline" title="Read the installed VPinballX_BGFX64.exe and GitHub's newest release again (after updating VPX by hand, for example)">&#x21BB; Refresh version info</button></div>`;
    box.querySelector('#rel-refresh').addEventListener('click', () => guard(async () => { await api('/api/guide/release-info', {fresh: true}); await render(); banner('Version info read again.', 'ok'); }));
    box.querySelector('#rel-dl').addEventListener('click', () => guard(async () => { await api('/api/guide/download', {}); watchJob(async () => { installPlan = null; await render(); }); }));
    const dlin = box.querySelector('#rel-dlin'); if (dlin) dlin.addEventListener('click', () => downloadAndInstall(r));
  }).catch(() => {});
};

let planFilter = 'all', planText = '';
function renderInstallPlan(el) {
  const pl = installPlan;
  if (pl.installed_only) {
    el.innerHTML = `<div class="decision"><p style="margin:0">VPX 10.9 <strong>${esc(pl.installed_version)}</strong> is already installed, so there is nothing to plan. To update it, download a newer release zip (or enter one already downloaded), then click Review Plan.</p></div>`;
    return;
  }
  const acts = ['all', ...Array.from(new Set(pl.rows.map(r => r.action)))];
  const rows = pl.rows.filter(r => (planFilter === 'all' || r.action === planFilter) && (!planText || (r.path + ' ' + r.note).toLowerCase().includes(planText)));
  el.innerHTML = `<div>${pl.version ? `Release <strong>${esc(pl.version)}</strong> (${pl.update ? 'update' : 'new install'}).` : ''}
      ${pl.sha256 ? `<div class="small muted">Zip SHA-256 <code>${esc(pl.sha256)}</code>: compare it with the one GitHub lists next to the download.</div>` : ''}</div>
    ${pl.checksum ? `<div class="small ${pl.checksum.status === 'match' ? 'ok' : pl.checksum.status === 'mismatch' ? 'err' : 'muted'}">Checksum: ${esc(pl.checksum.text)}</div>` : ''}
    ${pl.errors.map(e => `<div class="err">Error: ${esc(e)}</div>`).join('')}
    ${(pl.notes || []).map(n => `<div class="muted small">\u2139 ${esc(n)}</div>`).join('')}
    ${pl.warnings.map(w => `<div class="warn">Warning: ${esc(w)}</div>`).join('')}
    ${pl.rows.length ? `<div class="pills">${acts.map(a => `<button class="pill ${planFilter === a ? 'active' : ''}" data-a="${esc(a)}">${esc(a)}${a === 'all' ? ' (' + pl.rows.length + ')' : ' (' + pl.rows.filter(r => r.action === a).length + ')'}</button>`).join('')}
      <input type="text" id="plan-search" placeholder="Search" value="${esc(planText)}" style="flex:0 1 200px;min-width:120px"></div>
    <details ${pl.rows.length < 25 || planFilter !== 'all' ? 'open' : ''}><summary>${rows.length} plan row(s)</summary>
    <table><tbody>${rows.map(r => `<tr><td><span class="tag">${esc(r.action)}</span></td><td><code>${esc(r.path)}</code><div class="muted small">${esc(r.note)}</div></td></tr>`).join('')}</tbody></table></details>` : ''}`;
  el.querySelectorAll('.pill').forEach(b => b.addEventListener('click', () => { planFilter = b.dataset.a; renderInstallPlan(el); }));
  const sb = el.querySelector('#plan-search');
  if (sb) sb.addEventListener('input', () => { planText = sb.value.toLowerCase(); renderInstallPlan(el); const n = el.querySelector('#plan-search'); n.focus(); n.setSelectionRange(n.value.length, n.value.length); });
}

let DISPLAY = null;  // /api/guide/display-detect
// which file starts VPX 10.9 for the layout (step 4's first-start card, step 6 and step 8 reminders)
const startExe = () => S.layout_kind !== 'default' ? '<code>VPinballX.cmd</code> (not the exe)' : '<code>VPinballX_BGFX64.exe</code>';
const iniExists = () => !!(((S.steps.find(z => z.id === 'settings') || {}).items || []).find(i => i.text === 'Settings file exists') || {}).done;
let CHECKS_AT = '';  // Run Checks was clicked (the time): every later render of step 6 runs the read-only checks again
BODY.settings = async (s, el, x) => {
  DISPLAY = await api('/api/guide/display-detect', {});
  const saved = DISPLAY.saved || {};
  const pick = saved.screens || 0;  // nothing pre-selected: a pre-ticked radio could not be saved by clicking it
  const real = saved.screens ? !!saved.real_dmd : DISPLAY.suggested_real_dmd;
  const mons = DISPLAY.monitors || [];
  const out = (DISPLAY.vpx || {}).outputs || {};
  const outputsHtml = `<p class="small" style="margin-top:0">VPX 10.9 has three extra outputs next to the playfield: Backglass, ScoreView (the DMD) and Topper. Each is Disabled, Floating (its own window) or Embedded in the playfield. Now in VPinballX.ini: ${['Backglass', 'ScoreView', 'Topper'].map(k => `${k} <strong>${esc((out[k] || {}).mode_name || 'not set')}</strong>`).join(', ')}.</p>
      <p class="small">Several plugins can draw on each output (Nixie for DMDs, B2S, PinUp Player, VPX's frontend). VPX tries them from the highest priority down and shows the first one that has something to draw. A real DMD is driven by the DMDUtil plugin and is not a Windows screen.</p>`;
  const scrLocked = !!saved.screens && !(S.ui || {})['unlock:screens'];
  const scrSum = `${esc((DISPLAY.setups || {})[String(saved.screens)] || '')}${saved.real_dmd ? ', with a real DMD' : ''}`;
  const scrHtml = (scrLocked ? `<div class="decision" id="st-screens"><h3>The vPin's screens <span class="stchip st-done" style="vertical-align:middle">Done</span> <span class="small muted" title="Locked">&#x1F512;</span></h3>
      <div class="row tight" style="margin:0"><span><strong>${saved.screens} screen${saved.screens > 1 ? 's' : ''}:</strong> ${scrSum}</span><button type="button" id="scr-unlock" class="btn-outline">&#x1F513; Unlock to change</button></div></div>`
    : `<div class="decision" id="st-screens"><h3>The vPin's screens ${saved.screens ? '<span class="stchip st-done" style="vertical-align:middle">Done</span>' : '<span class="stchip st-todo" style="vertical-align:middle">To do</span>'}${saved.screens ? ' <button type="button" id="scr-lock" class="btn-outline" style="margin-left:8px">&#x1F512; Lock</button>' : ''}</h3>
      ${outputsHtml}
      ${mons.length ? `<table class="fixes"><thead><tr><th>Screen</th><th>Size</th><th>Position</th><th>Popper uses it for</th><th>Name in VPX 10.9</th></tr></thead><tbody>${mons.map((m, i) => `<tr><td>${i + 1}${m.primary ? ' <span class="muted small">(main)</span>' : ''}</td><td>${m.width} &times; ${m.height}</td><td class="kv">${m.left}, ${m.top}</td><td>${esc(m.role || '-')}</td><td class="kv">${m.vpx_id ? esc(m.vpx_id) : '<span class="muted">-</span>'}</td></tr>`).join('')}</tbody></table>
        <div class="small muted">Found by ${esc(DISPLAY.source)}.${DISPLAY.real_dmd.length ? ' Real DMD switched on: ' + esc(DISPLAY.real_dmd.join(', ')) + '.' : ''}</div>`
        : '<p class="muted small">The wizard could not read the screens here (it reads them from Windows or Popper on the vPin). Pick the setup below.</p>'}
      <div class="row"><label><input type="checkbox" id="scr-real" ${real ? 'checked' : ''}> I have a real DMD (ZeDMD, PIN2DMD, PinDMD3 or Pixelcade), not a DMD screen</label></div>
      <div class="opts" style="margin-top:8px">${Object.entries(DISPLAY.setups).map(([k, label]) => `<label class="opt"><input type="radio" name="scr" value="${k}" ${String(pick) === k ? 'checked' : ''}> <strong>${esc(label)}</strong>${String(DISPLAY.suggested) === k ? ' <span class="rec">Detected</span>' : ''}</label>`).join('')}</div>
      ${saved.screens ? `<div class="small ok">\u2713 Saved: ${esc((DISPLAY.advice || {}).summary || '')}</div>` : '<div class="small warn">Pick the setup to finish this item.</div>'}
    </div>`);
  // Run Checks first, then every part in the order to work through it: the settings file itself (folders,
  // which file, clean-up), your screens, VPinballX.ini's fixes for them, the windows, then the tables
  const scanned = !!(S.steps.find(z => z.id === 'migrate') || {}).scanned;
  // with this session's table scan in hand (the scan on start, Scan tables, step 5), the checks are read-only and
  // quick: run them as the page is drawn, so Run Checks is only 'needed' while there is no scan
  if (scanned && !CHECKS_AT) CHECKS_AT = new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
  el.innerHTML = `<div class="row" id="st-run" style="margin-top:0"><button id="st-check" class="${CHECKS_AT && scanned ? 'run-optional' : 'run-needed'}" title="${CHECKS_AT && scanned ? 'Checked at ' + esc(CHECKS_AT) + ': run again after a change' : 'Not run this session: needed to see what to fix'}">${CHECKS_AT && scanned ? 'Run Checks' : 'Run Checks (needed)'}</button>${scanned ? '<button type="button" id="st-rescan" class="btn-outline" title="Scan the tables again (as in step 5), then run the checks: for tables added or changed outside the wizard">Scan the tables again</button>' : ''}<span class="small muted">${CHECKS_AT
      ? `Checked at ${esc(CHECKS_AT)}. Each part below shows what it found; work down the page, in this order.`
      : 'Runs every check on this page, in the order to work through them: VPinballX.ini, the screens and windows, the table settings, the ScoreView layouts and the backglasses. Reads only; nothing changes until a fix is clicked.'}${scanned ? '' : ' <strong>No table scan yet since the wizard started:</strong> it scans the tables first (as in step 5, with the step 5 options), which takes a moment.'}</span></div>`
    + '<div id="st-folders"></div><div id="st-input"></div><div id="st-clean"></div>' + scrHtml
    + '<div id="st-health"></div><div id="st-problems"></div><div id="st-place"></div><div id="st-bright"></div><div id="st-tini"></div><div id="st-pupdmd"></div><div id="st-medialoop"></div><div id="st-nix"></div><div id="st-b2sart"></div><div id="st-refresh"></div>';
  x.below.innerHTML = '';
  const fitem = (s.items || []).find(i => (i.problems || []).length);
  if (fitem) {  // the first thing to fix
    const fb = el.querySelector('#st-folders');
    fb.innerHTML = `<div class="decision" style="border-color:var(--warn)"><h3>Folders in VPinballX.ini</h3><ul style="margin:0;padding-left:18px">${fitem.problems.map(p => `<li>${esc(p)}</li>`).join('')}</ul>
      <div class="row"><button id="st-fix-folders" class="primary">Fix the folders</button><span class="small muted">Sets TableFolders (keeping the other folders that exist) and LoadDir to <code>${esc(S.paths.dest_tables)}</code>. A dated backup is made first. Close VPX first.</span></div></div>`;
    fb.querySelector('#st-fix-folders').addEventListener('click', () => guard(async () => { const r = await api('/api/guide/ini-fix-folders', {}); banner(r.message, 'ok'); await render(); }));
  }
  if (!iniExists()) {
    el.querySelector('#st-run').insertAdjacentHTML('afterend', `<div class="notice" id="st-first">No VPX 10.9 settings file yet: start VPX 10.9 once with ${startExe()}, then click Run Checks. <a href="#" id="st-first-go">First start of VPX 10.9</a> (step 4) says what to do.</div>`);
    el.querySelector('#st-first-go').addEventListener('click', e => { e.preventDefault(); guard(async () => { await gotoStep('install'); const f = document.getElementById('in-first'); if (f) { f.open = true; f.scrollIntoView({behavior: 'smooth'}); } }); });
  }
  const save = () => guard(async () => {
    const r = el.querySelector('input[name=scr]:checked'); if (!r) return;
    await api('/api/guide/display-set', {screens: Number(r.value), real_dmd: el.querySelector('#scr-real').checked});
    await render();
  });
  const lockUi = (id, unlocked) => guard(async () => { await api('/api/guide/open', {id, open: unlocked}); S.ui = S.ui || {}; S.ui[id] = unlocked; await render(); });
  el.querySelectorAll('input[name=scr]').forEach(r => r.addEventListener('change', save));
  const realBox = el.querySelector('#scr-real');
  if (realBox) realBox.addEventListener('change', () => { if (el.querySelector('input[name=scr]:checked')) save(); });
  const ul = el.querySelector('#scr-unlock'); if (ul) ul.addEventListener('click', () => lockUi('unlock:screens', true));
  const lk = el.querySelector('#scr-lock'); if (lk) lk.addEventListener('click', () => lockUi('unlock:screens', false));
  if ((S.beta_brightness || []).length) {
    const bb = el.querySelector('#st-bright');
    bb.innerHTML = `<div class="decision" style="border-color:var(--warn)"><h3>DMD brightness from an earlier beta <span class="stchip st-todo" style="vertical-align:middle">Check</span></h3>
      <p class="small" style="margin:0">VPX 10.9 build ${S.vpx_build} reworked DMD and segment brightness. Values saved by Beta 1 or 2 may now look far too bright: if they do, clear them (VPX then uses its new defaults), or scale DMD brightness by about 1/25 and segment brightness by about 1/2 in F12.</p>
      <ul class="small kv" style="margin:6px 0 0">${S.beta_brightness.map(v => `<li>${esc(v)}</li>`).join('')}</ul>
      <div class="row"><button type="button" id="br-clear" class="btn-outline">Backup &amp; Clear them</button><span class="small muted">Close VPX first. Leave them if the DMD looks right.</span></div></div>`;
    bb.querySelector('#br-clear').addEventListener('click', () => guard(async () => { const r = await api('/api/guide/dmd-brightness-reset', {}); banner(r.message, 'ok'); await render(); }));
  }
  const probs = (DISPLAY.advice || {}).problems || [];
  if (probs.length) el.querySelector('#st-problems').innerHTML = `<div class="decision"><h3>Display settings that do not match the screens</h3><table class="issues"><thead><tr><th>Found</th><th>What to do</th></tr></thead><tbody>${probs.map(p => `<tr><td>${esc(p.what)}</td><td>${esc(p.fix)}</td></tr>`).join('')}</tbody></table></div>`;
  const q = id => el.querySelector(id);
  drawInput(q('#st-input'), await api('/api/guide/input-drift', {}).catch(() => null));
  drawClean(q('#st-clean'), await api('/api/guide/ini-clean-scan', {}));
  const hitem = (s.items || []).find(i => /^VPinballX\.ini has nothing left/.test(i.text));
  if (CHECKS_AT) {
    const res = await api('/api/check-vpx109-ini', {ini_path:'', paths:{vpx109_root:S.paths.vpx109_root, vpx109_pref_path:S.paths.vpx109_pref_path}});
    renderHealth(q('#st-health'), res.vpx109_ini_check);
  } else {
    q('#st-health').innerHTML = `<div class="decision"><h3>VPinballX.ini settings to fix ${hitem && hitem.done ? '<span class="stchip st-done" style="vertical-align:middle">Done</span>' : '<span class="stchip st-todo" style="vertical-align:middle">To do</span>'}</h3>
      <p class="small muted" style="margin:0">${hitem && hitem.done ? 'Nothing to fix when the page loaded.' : 'Some settings need a fix.'} Click <strong>Run Checks</strong> at the top to see ${hitem && hitem.done ? 'the details' : 'them and apply them'}.</p></div>`;
  }
  if (saved.screens >= 2) drawPlace(q('#st-place'), await api('/api/guide/display-place-plan', {}).catch(e => ({ok: false, reason: e.message})));
  drawTini(q('#st-tini'), await api('/api/guide/table-ini-review', {}).catch(() => null));
  drawPupDmd(q('#st-pupdmd'), await api('/api/guide/pupdmd-review', {}).catch(() => null));
  drawMediaLoop(q('#st-medialoop'), await api('/api/guide/medialoop-review', {}).catch(e => ({ok: false, reason: e.message})));
  drawNix(q('#st-nix'), CHECKS_AT ? await api('/api/guide/nix-review', {}).catch(() => null) : null);
  drawB2sArt(q('#st-b2sart'), await api('/api/guide/b2sart-review', {}).catch(() => null));
  {
    const rf = await api('/api/guide/refresh-review', {}).catch(() => null), box = q('#st-refresh'), n = rf && rf.ok ? (rf.tables || []).length : 0;
    box.innerHTML = n ? `<div class="decision" style="border-color:var(--warn)"><h3>Tables changed in 10.8 since they were migrated <span class="stchip st-changed" style="vertical-align:middle">Changed in 10.8</span></h3>
      <p class="small" style="margin:0">${n} table${n === 1 ? ' has' : 's have'} files that are newer or different in 10.8 than in 10.9 (for example a new version of the table put in the 10.8 folder): ${esc(rf.tables.slice(0, 6).map(x => x.table).join(', '))}${n > 6 ? ' and ' + (n - 6) + ' more' : ''}. <a href="#" id="st-refresh-go">Update them in step ${stepNo('migrate')}</a>.</p></div>` : '';
    const g = box.querySelector('#st-refresh-go'); if (g) g.addEventListener('click', e => { e.preventDefault(); guard(async () => { await gotoStep('migrate'); }); });
  }
  const runChecks = rescan => guard(async () => {
    ['#st-check', '#st-rescan'].forEach(id => { const b = q(id); if (b) b.disabled = true; });  // until the checks are done (render() redraws them)
    const finish = async note => {
      CHECKS_AT = new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
      B2SART_SEL = null;
      PUPDMD_SEL = null;
      MEDIALOOP_SEL = null;
      await render();
      const n = attentionCount();
      statusBanner('Checks complete', n, n === 1 ? 'section' : 'sections', 'Marked yellow below; work down from the top.', '', (note || '').trim());
    };
    if (scanned && !rescan) { await finish(); return; }
    // the table checks (DMD positions, backglass art) need this session's scan: scan first, as step 5 does
    const st = await migState();
    const ticked = MIG.sel.size;
    const how = await startScan(st, st.options || {}, rescan);
    if (how === 'busy') return;
    if (how === 'skipped') { await finish(); return; }
    MIG.sel = new Set(); MIG.loaded = false;
    banner('Scanning the tables (reads only), then running the checks.', 'ok');
    legacyJob(async job => {
      if (job.status === 'done') await finish(ticked ? ` The scan cleared the ${ticked} table${ticked === 1 ? '' : 's'} ticked in step 5: tick ${ticked === 1 ? 'it' : 'them'} again before migrating.` : '');
      else await render();
    });
  }).finally(() => { ['#st-check', '#st-rescan'].forEach(id => { const b = q(id); if (b && b.isConnected && !JOB_RUNNING) b.disabled = false; }); });
  q('#st-check').addEventListener('click', () => runChecks(false));
  const rs = q('#st-rescan'); if (rs) rs.addEventListener('click', () => runChecks(true));
};
function drawPopperCheck(el, r) {
  if (!r || !r.found) { el.innerHTML = ''; return; }
  const P = r.problems || [], shares = r.shares, paths = r.paths || [];
  const opens = v => v === true ? '<span class="ok">\u2713 opens</span>' : v === false ? '<span class="warn">does not open from this PC</span>' : '';
  const cell = v => !v ? '<span class="muted">(empty)</span>' : /[\r\n]/.test(v) ? `<pre class="small" style="white-space:pre-wrap;margin:0">${esc(v)}</pre>` : `<div class="kv">${esc(v)}</div>`;
  const fixable = P.some(p => p.fixable), emus = [...new Set(P.map(p => p.emulator || 'Visual Pinball X 10.9'))];
  // one row per field: every path (local, then network), then any other field with a problem (scripts, Keep Displays, hand-made emulators)
  const rows = paths.map(x => ({label: x.label, now: x.value, column: x.column, emulator: 'Visual Pinball X 10.9', network: x.network}));
  for (const q of P) if (!rows.some(x => x.column === q.column && x.emulator === (q.emulator || 'Visual Pinball X 10.9'))) rows.push({label: q.label, now: q.now, column: q.column, emulator: q.emulator || 'Visual Pinball X 10.9'});
  const status = x => {
    const q = P.find(p => p.column === x.column && (p.emulator || 'Visual Pinball X 10.9') === x.emulator);
    const sv = (shares || []).find(y => y.column === x.column && x.emulator === 'Visual Pinball X 10.9');
    if (!q) return (x.now ? '<span class="ok">\u2713</span>' : '') + (sv ? ' <span class="small">' + opens(sv.opens) + '</span>' : '');
    return q.fixable ? `<div class="small warn">Should be:</div>${cell(q.should_be)}${'should_be_opens' in q ? `<div class="small">${opens(q.should_be_opens)}</div>` : ''}${q.why ? `<div class="small muted">${esc(q.why)}</div>` : ''}`
      : `<div class="small warn">${esc(q.why || 'change it in Popper')}</div>`;
  };
  const nLocal = paths.filter(x => !x.network).length, nNet = paths.filter(x => x.network).length;
  const chip = P.length ? `<span class="stchip st-todo" style="vertical-align:middle">${P.length} to fix</span>` : '<span class="stchip st-done" style="vertical-align:middle">Done</span>';
  el.innerHTML = `<details class="decision pathbox"${P.length ? ' open style="border-color:var(--warn)"' : ''}><summary><h3 style="display:inline">10.9 Emulator Paths</h3> ${chip}
      <span class="small muted">${nLocal} local, ${nNet} network${P.length ? '' : ': every path points at the 10.9 install and is written correctly' + (S.where === 'cabinet' ? ', and the local folders are there' : '')}</span></summary>
    ${P.length ? `<p class="small" style="margin:8px 0 0">The fields marked below do not point at the 10.9 install, or are not written as a Windows path should be. Builds before 2026.12.20.33 copied some of them from the 10.8 emulator unchanged.</p>` : ''}
    <table class="fixes"><thead><tr>${emus.length > 1 ? '<th>Emulator</th>' : ''}<th>Field</th><th>Now</th><th></th></tr></thead><tbody>
    ${rows.map(x => `<tr>${emus.length > 1 ? `<td>${esc(x.emulator)}</td>` : ''}<td><strong>${esc(x.label)}</strong></td><td>${cell(x.now)}</td><td>${status(x)}</td></tr>`).join('')}</tbody></table>
    ${fixable ? `<div class="row"><button id="pc-fix" class="primary">Backup &amp; Fix the 10.9 emulator</button><span class="small muted">Writes the "Should be" values into Visual Pinball X 10.9 after a backup of PUPDatabase.db. Close Popper first. The 10.8 emulator is not touched; fix the others in Popper's setup.</span></div>` : ''}
    ${nNet && !shares ? '<div class="row"><button type="button" id="pc-shares" class="btn-outline">Test the network shares</button><span class="small muted">Tries to open each share from this PC (5 seconds at most each).</span></div>' : ''}</details>`;
  const sh = el.querySelector('#pc-shares');
  if (sh) sh.addEventListener('click', () => guard(async () => { drawPopperCheck(el, await api('/api/guide/popper-check', {shares: true})); el.querySelector('details').open = true; }));
  const fix = el.querySelector('#pc-fix');
  if (fix) fix.addEventListener('click', () => guard(async () => {
    if (!confirm('Fix the Visual Pinball X 10.9 emulator in Popper? Popper must be closed. A backup of PUPDatabase.db is made first.')) return;
    const plan = await api('/api/guide/popper-plan', {});
    if (!plan.can_auto) { banner('Not automatic: ' + plan.reason, 'err'); return; }
    const res = await api('/api/guide/popper-apply', {confirm: true, digest: plan.digest});
    banner(res.message, 'ok'); await render();
  }));
}
function drawKeys(el, k) {
  k = k || {};
  const folder = (k.exe || '').replace(/[\\/][^\\/]*$/, '') || 'PinUPSystem';
  const nb = k.vpx_build && k.vpx_build >= (S.rc_build || 7447);
  const chip = !k.ok ? '<span class="stchip st-todo" style="vertical-align:middle">To do</span>'
    : k.recommended ? '<span class="stchip st-todo" style="vertical-align:middle" title="Done: Popper works, but the update is still recommended">Recommended</span>'
    : '<span class="stchip st-done" style="vertical-align:middle">Done</span>';
  el.innerHTML = `<div class="decision"${k.ok && !k.recommended ? '' : ' style="border-color:var(--warn)"'}><h3>Update Popper Install ${chip}</h3>
    <p class="small" style="margin:0">${nb ? ''
      : `VPX 10.9 before build ${S.rc_build || 7447} reads the keyboard at a low level. Popper's <code>PinUpMenu.exe</code> before v2.0.0.24 then misses key presses, and Popper does not come back after leaving a table.`}
      ${k.ok && !k.recommended ? `<span class="ok">\u2713 ${esc(k.why || '')}</span>` : `<strong class="warn">${esc(k.why || '')}</strong>`}</p>
    ${k.ok && !k.recommended ? '' : `<ol class="small" style="margin:6px 0 0;padding-left:20px"><li>Close Popper.</li>
      <li>Download <a href="${esc(k.update_url || '')}" target="_blank" rel="noopener">PinUpMenu v2.0.0.24</a> from nailbuster, unblock the ZIP (right-click, Properties, Unblock), and copy <code>PinUpMenu.exe</code> over the one in <code>${esc(folder)}</code>.</li>
      ${nb ? '' : `<li>Or update VPX 10.9 to build ${S.rc_build || 7447} or newer (step 4), which no longer reads the keyboard at a low level.</li>`}</ol>
      <p class="small muted" style="margin:4px 0 0">From nailbuster's <a href="${esc(k.page || '')}" target="_blank" rel="noopener">Popper and VPX 10.9 page</a>.</p>`}</div>`;
}
const MV = {plan: null, want: new Map(), text: ''};
const sectOpen = id => !!(S.ui || {})['sect:' + id];
const sectHtml = (id, title, stat, body, style) => `<details class="decision sect" data-sect="${id}" ${sectOpen(id) ? 'open' : ''}${style ? ` style="${style}"` : ''}><summary><h3>${title}</h3>${stat ? `<span class="stat">${stat}</span>` : ''}</summary>${body}</details>`;
const setSect = (id, open) => { S.ui = S.ui || {}; S.ui['sect:' + id] = open; return api('/api/guide/open', {id: 'sect:' + id, open}).catch(() => {}); };
const bindSects = root => root.querySelectorAll('details.sect[data-sect]').forEach(d => { if (d._bound) return; d._bound = true; d.addEventListener('toggle', () => { setSect(d.dataset.sect, d.open); }); });
let ADD_SEL = null;
async function drawAdd(box) {
  const p = await api('/api/guide/popper-add-plan', {}).catch(() => null);
  if (!p) { box.innerHTML = ''; return; }
  if (!p.ok) { box.innerHTML = `<div class="decision"><h3>Add tables to Popper</h3><p class="muted small" style="margin:0">${esc(p.reason || 'Not available.')}</p></div>`; return; }
  const c = p.counts || {}, miss = p.tables.filter(t => t.status === 'missing'), other = p.tables.filter(t => t.status === 'on108' || t.status === 'name-taken');
  if (!ADD_SEL) ADD_SEL = new Set(miss.map(t => t.stem));
  box.innerHTML = `<div class="decision"${miss.length ? ' style="border-color:var(--warn)"' : ''}><h3>Add tables to Popper ${miss.length ? '<span class="stchip st-todo" style="vertical-align:middle">To do</span>' : '<span class="stchip st-done" style="vertical-align:middle">Done</span>'}</h3>
    <p class="small" style="margin-top:0">Looks in your 10.9 Tables folder for tables Popper has no game for. <strong>${c.in109 || 0}</strong> are in Popper${c.on108 ? `, <strong>${c.on108}</strong> are in Popper under the 10.8 emulator (move them above instead)` : ''}${c['name-taken'] ? `, <strong>${c['name-taken']}</strong> have a name another game already uses` : ''}, <strong>${miss.length}</strong> can be added.</p>
    ${miss.length ? `<div class="row tight"><button type="button" class="btn-outline small-btn" id="ad-all">Tick all</button><button type="button" class="btn-outline small-btn" id="ad-none">Untick all</button></div>
    <div style="max-height:320px;overflow:auto"><table class="fixes"><thead><tr><th></th><th>Table</th><th>ROM</th></tr></thead><tbody>
    ${miss.map(t => `<tr><td class="ck"><input type="checkbox" class="adchk" data-t="${esc(t.stem)}" ${ADD_SEL.has(t.stem) ? 'checked' : ''}></td><td><strong>${esc(t.stem)}</strong><div class="small muted kv">${esc(t.file)}</div></td><td class="small">${t.rom ? `<code>${esc(t.rom)}</code>` : '<span class="muted">-</span>'}</td></tr>`).join('')}</tbody></table></div>
    <div class="row"><button type="button" id="ad-go" class="primary">Backup &amp; Add ticked to Popper</button><span class="small muted">Close Popper first. A backup of PUPDatabase.db is made; the game's name is the file name, its ROM comes from the scan (empty if none).</span></div>` : '<p class="small ok" style="margin:0">Every table in the 10.9 Tables folder that can be added is in Popper.</p>'}
    ${other.length ? `<details class="tini"><summary class="small"><strong>${other.length} table${other.length === 1 ? '' : 's'} not offered</strong></summary><ul class="small files">${other.map(t => `<li><strong>${esc(t.stem)}</strong> <span class="muted">${esc(t.why)}</span></li>`).join('')}</ul></details>` : ''}</div>`;
  box.querySelectorAll('.adchk').forEach(cb => cb.addEventListener('change', () => { cb.checked ? ADD_SEL.add(cb.dataset.t) : ADD_SEL.delete(cb.dataset.t); }));
  const all = box.querySelector('#ad-all'); if (all) all.addEventListener('click', () => { ADD_SEL = new Set(miss.map(t => t.stem)); drawAdd(box); });
  const none = box.querySelector('#ad-none'); if (none) none.addEventListener('click', () => { ADD_SEL = new Set(); drawAdd(box); });
  const go = box.querySelector('#ad-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const pick = [...ADD_SEL].filter(x => miss.some(t => t.stem === x));
    if (!pick.length) { banner('Tick at least one table.', 'err'); return; }
    if (!confirm(`Add ${pick.length} table(s) to Popper? Popper must be closed. A backup of PUPDatabase.db is made first.`)) return;
    const r = await api('/api/guide/popper-add', {tables: pick, confirm: true}); banner(r.message, 'ok'); ADD_SEL = null; await render();
  }));
}
async function drawMove(box, keysBox, adv) {
  const p = MV.plan = await api('/api/guide/popper-move-plan', {});
  drawKeys(keysBox, p.keys);
  if (!p.ok) { box.innerHTML = `<div class="decision"><h3>Set Tables to launch with 10.9</h3><p class="muted small" style="margin:0">${esc(p.reason || 'Not available.')}</p></div>`; return; }
  const games = p.games || [], c = p.counts || {};
  MV.want = new Map(games.map(g => [g.id, g.on === '10.9']));
  const NOTE = {ready: '', on109: '', altexe: 'warn', missing: 'muted', other: 'muted'};
  const rows = () => games.filter(g => !MV.text || (g.display + ' ' + g.file).toLowerCase().includes(MV.text)).map(g => {
    const can = g.status === 'ready' || g.status === 'on109';
    return `<tr><td class="ck"><input type="checkbox" class="mvchk" data-id="${g.id}" ${MV.want.get(g.id) ? 'checked' : ''} ${can ? '' : 'disabled'} aria-label="${esc(g.display)}"></td>
      <td><strong>${esc(g.display)}</strong><div class="small muted kv">${esc(g.file)}</div></td><td>${g.on === '10.9' ? '<span class="ok">10.9</span>' : '10.8'}</td>
      <td class="small ${NOTE[g.status] || ''}">${esc(g.status === 'ready' || g.status === 'on109' ? '' : g.why)}</td></tr>`; }).join('') || '<tr><td colspan="4" class="muted">Nothing matches.</td></tr>';
  const pending = () => { let a = 0, b = 0; for (const g of games) { const w = MV.want.get(g.id); if (w && g.on === '10.8') a++; if (!w && g.on === '10.9') b++; } return [a, b]; };
  box.innerHTML = `<div class="decision"${c.ready ? ' style="border-color:var(--warn)"' : ''}><h3>Set Tables to launch with 10.9 ${c.ready ? `<span class="stchip st-todo" style="vertical-align:middle">${c.on109 ? 'MORE' : 'To do'}</span>` : (c.on109 ? '<span class="stchip st-done" style="vertical-align:middle">Done</span>' : '')}</h3>
    <p class="small" style="margin-top:0">Ticked tables play in VPX 10.9: they move to the <strong>Visual Pinball X 10.9</strong> emulator, with their 10.9 file names. Their media, playlists, favorites and play counts move with them. Untick a table to move it back to 10.8. Tables with an Alt Launch EXE (an older VPX) stay on 10.8.</p>
    <div style="font-size:15px;font-weight:600;color:var(--warn);margin:4px 0">${c.on109 || 0} in 10.9 &middot; ${c.ready || 0} ready to move &middot; ${c.altexe || 0} with an Alt Launch EXE &middot; ${c.missing || 0} not migrated yet${c.other ? ' &middot; ' + c.other + ' other' : ''}</div>
    ${(p.playlists || []).length ? `<div class="small" style="margin-top:6px">The first move also widens ${p.playlists.map(x => '<strong>' + esc(x.name) + '</strong>').join(', ')} to both emulators: <code>${esc(p.playlists[0].new_sql)}</code>, so the playlist keeps every table.</div>` : ''}
    <div class="row"><button type="button" id="mv-apply" class="primary">Backup &amp; Apply</button><span class="small muted" id="mv-sum"></span></div>
    <div class="row"><input type="text" id="mv-search" placeholder="Search table" value="${esc(MV.text)}" style="flex:0 1 260px">
      <button type="button" id="mv-all" class="btn-outline">Tick all that can move</button><button type="button" id="mv-none" class="btn-outline">Untick all</button></div>
    <div style="max-height:460px;overflow:auto"><table class="fixes"><thead><tr><th>10.9</th><th>Table</th><th>Now</th><th></th></tr></thead><tbody id="mv-rows">${rows()}</tbody></table></div>
</div>`;
  const sum = () => { const [a, b] = pending(); box.querySelector('#mv-sum').textContent = a || b ? `${a} to move to 10.9, ${b} back to 10.8. Close Popper first; a backup of PUPDatabase.db is made.` : 'Nothing to change.'; box.querySelector('#mv-apply').disabled = !(a || b); };
  const bind = () => box.querySelectorAll('.mvchk').forEach(cb => cb.addEventListener('change', () => { MV.want.set(Number(cb.dataset.id), cb.checked); sum(); }));
  const redraw = () => { box.querySelector('#mv-rows').innerHTML = rows(); bind(); sum(); };
  box.querySelector('#mv-search').addEventListener('input', e => { MV.text = e.target.value.toLowerCase(); redraw(); });
  box.querySelector('#mv-all').addEventListener('click', () => { games.forEach(g => { if (g.status === 'ready' || g.status === 'on109') MV.want.set(g.id, true); }); redraw(); });
  box.querySelector('#mv-none').addEventListener('click', () => { games.forEach(g => MV.want.set(g.id, false)); redraw(); });
  const apply = (to109, to108) => guard(async () => {
    if (!confirm(`Move ${to109.length} table(s) to 10.9 and ${to108.length} back to 10.8 in Popper? Popper must be closed. A backup of PUPDatabase.db is made first.`)) return;
    const r = await api('/api/guide/popper-move', {to_109: to109, to_108: to108, confirm: true});
    banner(r.message, 'ok'); await render();
  });
  box.querySelector('#mv-apply').addEventListener('click', () => {
    const a = games.filter(g => MV.want.get(g.id) && g.on === '10.8').map(g => g.id), b = games.filter(g => !MV.want.get(g.id) && g.on === '10.9').map(g => g.id);
    apply(a, b);
  });
  const ba = adv.querySelector('#pp-back-all');
  if (ba) { ba.disabled = !c.on109; ba.addEventListener('click', () => apply([], games.filter(g => g.on === '10.9').map(g => g.id))); }
  bind(); sum();
}
function drawPlace(el, p) {
  if (!p) { el.innerHTML = ''; return; }
  const todo = p.ok && Object.keys(p.updates || {}).length;
  const plLocked = p.ok && !todo && !(S.ui || {})['unlock:place'];
  if (plLocked) {
    el.innerHTML = `<div class="decision"><h3>Place the windows <span class="stchip st-done" style="vertical-align:middle">Done</span> <span class="small muted" title="Locked">&#x1F512;</span></h3>
      <div class="row tight" style="margin:0"><span class="small">${p.assign.map(a => `<strong>${esc(a.output)}</strong> on <code>${esc(a.monitor)}</code>`).join(' &middot; ')}</span><button type="button" id="pl-unlock" class="btn-outline">&#x1F513; Unlock to change</button></div></div>`;
    el.querySelector('#pl-unlock').addEventListener('click', () => guard(async () => { await api('/api/guide/open', {id: 'unlock:place', open: true}); S.ui = S.ui || {}; S.ui['unlock:place'] = true; drawPlace(el, p); }));
    return;
  }
  el.innerHTML = `<div class="decision"${todo ? ' style="border-color:var(--warn)"' : ''}><h3>Place the windows ${p.ok ? (todo ? '<span class="stchip st-todo" style="vertical-align:middle">To do</span>' : '<span class="stchip st-done" style="vertical-align:middle">Done</span> <button type="button" id="pl-lock" class="btn-outline" style="margin-left:8px">&#x1F512; Lock</button>') : ''}</h3>
    ${!p.ok ? `<p class="small muted" style="margin:0">${esc(p.reason || '')}</p>`
      : `<p class="small" style="margin-top:0">${todo ? 'VPX 10.9 draws the backglass and the DMD itself, each in its own window on its own monitor. These monitors are not set yet:' : '\u2713 Each window is on its own monitor:'}</p>
      <table class="fixes"><thead><tr><th>Output</th><th>Monitor (as VPX 10.9 names it)</th><th>Size</th></tr></thead><tbody>
      ${p.assign.map(a => `<tr><td><strong>${esc(a.output)}</strong>${a.role ? `<div class="small muted">Popper: ${esc(a.role)}</div>` : ''}</td><td class="kv">${esc(a.monitor)}</td><td>${esc(a.size)}</td></tr>`).join('')}</tbody></table>
      ${p.fulldmd ? `<div class="small" style="margin:6px 0">The DMD screen is a FullDMD (${esc(p.fulldmd.monitor)}): the DMD goes in a window where it sat in 10.8 (from ${esc(p.fulldmd.source)}), so Popper's FullDMD media stays visible around it, as in 10.8. For that:
        <ul style="margin:4px 0 0;padding-left:18px"><li>Popper keeps showing that media while a table runs: <strong>Keep Displays On</strong> of the 10.9 emulator must be the same as on 10.8 (for example 5). The PinUP Popper step's emulator check shows it.</li>
        <li>Tables with their own DMD position in dmddevice.ini get it in their own settings: step 5 with <strong>Migrate DMD positions</strong> (switched on when the windows are placed) and, for tables already migrated, the option that updates DMD settings in existing files, then Scan again and Migrate.</li></ul></div>` : ''}
      ${p.medialoop ? `<div class="small" style="margin:6px 0">MediaLoop is on, so the DMD screen gets a window over the whole screen: MediaLoop (or a PuP pack) draws the FullDMD video and puts the live DMD on it, at each table's own position (Health Check).</div>` : ''}
      <details><summary class="small">The lines for VPinballX.ini</summary><pre>${esc(p.lines)}</pre></details>
      ${todo ? `<div class="row"><button type="button" id="pl-go" class="primary">Backup &amp; Place the windows</button><span class="small muted">Sets each output to Floating on its monitor${p.fulldmd ? ' (the DMD in its window, the others borderless fullscreen)' : ', borderless fullscreen'}, in <code>${esc(p.ini)}</code>. A dated backup is made first. Close VPX first.</span></div>` : ''}`}</div>`;
  const go = el.querySelector('#pl-go');
  if (go) go.addEventListener('click', () => guard(async () => { const r = await api('/api/guide/display-place', {}); await api('/api/guide/open', {id: 'unlock:place', open: false}); S.ui = S.ui || {}; S.ui['unlock:place'] = false; banner(r.message, 'ok'); await render(); }));
  const lk = el.querySelector('#pl-lock');
  if (lk) lk.addEventListener('click', () => guard(async () => { await api('/api/guide/open', {id: 'unlock:place', open: false}); S.ui = S.ui || {}; S.ui['unlock:place'] = false; drawPlace(el, p); }));
}
let DMDF = 'all', DMD_LAST = null, DMD_PENDING = null;  // the last DMD report; the tables Prepare ticks in step 5
function dmdHtml(d) {
  if (!d) return '';
  DMD_LAST = d;
  const L = {migrated: ['ok', 'migrated'], check: ['warn', 'migrated, check the screen'], global: ['ok', 'covered by the global position'], kept: ['ok', 'kept on purpose'], b2s: ['ok', '3-screen B2S'], not: ['warn', 'not migrated'], fulldmd: ['ok', 'on its FullDMD video']};
  const V = {migrate: ['stchip st-todo', 'Migrate again'], leave: ['stchip st-idle', 'Leave it'], check: ['stchip st-todo', 'Check on screen']};
  const c = d.counts || {}, f = d.in_file || {}, tm = c.to_migrate || 0;
  const todo = d.scanned && tm > 0;
  const chip = !d.scanned ? SCAN_CHIP
    : todo ? '<span class="stchip st-todo" style="vertical-align:middle">To do</span>' : '<span class="stchip st-done" style="vertical-align:middle">Done</span>';
  const head = !d.scanned ? 'Shown after this session\'s table scan: what happened to each table\'s DMD position.'
    : `${f.per_rom !== undefined ? `dmddevice.ini has ${f.per_rom} per-table position(s)${f.global ? ' and a global one' : ''}. ` : ''}${c.migrated || 0} migrated, ${c.check || 0} to check on screen, ${c.global || 0} covered by the global position, ${((c.kept || 0) + (c.b2s || 0))} 3-screen B2S, ${c.not || 0} not migrated${c.fulldmd ? `, ${c.fulldmd} on their FullDMD video (set up in DMD &amp; FullDMD below, not by migrating again)` : ''}.`;
  const rec = !d.scanned ? '' : tm
    ? `<div class="notice" style="margin:8px 0"><strong>Recommended: migrate ${tm} table${tm === 1 ? '' : 's'} again</strong> to carry ${tm === 1 ? 'its' : 'their'} 10.8 DMD position over${c.leave ? `; ${c.leave} other${c.leave === 1 ? ' is' : 's are'} fine as ${c.leave === 1 ? 'it is' : 'they are'}` : ''}.
        <div class="row tight" style="margin-top:6px"><button type="button" id="dmd-prep" class="primary">Prepare ${tm === 1 ? 'it' : 'these ' + tm} in step 5</button><span class="small muted">Switches on Migrate DMD positions and Update existing 10.9 .ini / .nix files, scans the tables again if the last scan did not use those options, and ticks ${tm === 1 ? 'that table' : 'those tables'}. Nothing is written until Migrate is clicked there, and then only each table's [ScoreView].</span></div></div>`
    : `<p class="small ok" style="margin:8px 0">\u2713 Nothing to migrate again.${c.leave ? ` ${c.leave} table${c.leave === 1 ? '' : 's'} without a position ${c.leave === 1 ? 'is' : 'are'} fine as ${c.leave === 1 ? 'it is' : 'they are'} (see the reasons).` : ''}</p>`;
  const pills = [['all', 'All', (d.rows || []).length], ['migrate', 'To migrate', tm], ['leave', 'Leave it', c.leave || 0], ['migrated', 'Migrated', c.migrated || 0], ['check', 'Check on screen', c.check || 0], ['global', 'Global position', c.global || 0], ['b2s', '3-screen B2S', (c.kept || 0) + (c.b2s || 0)], ['fulldmd', 'On the FullDMD video', c.fulldmd || 0]];
  const keep = x => DMDF === 'all' || (DMDF === 'migrate' || DMDF === 'leave' ? x.verdict === DMDF : x.status === DMDF || (DMDF === 'b2s' && x.status === 'kept'));
  return `<div class="decision"${todo ? ' style="border-color:var(--warn)"' : ''}><h3>DMD positions from dmddevice.ini (10.8) ${chip}</h3>
    <p class="small" style="margin:0">${head}</p>
    ${rec}
    ${d.scanned ? `<div class="row tight" style="margin:6px 0"><a class="btnlink" href="/api/guide/scoreview-report.csv" download><button type="button" class="btn-outline" title="Every table's DMD position result and recommendation (and the ScoreView layouts) in one CSV file">Export CSV</button></a><a class="btnlink" href="/api/guide/scoreview-report.html" download><button type="button" class="btn-outline" title="The same as an HTML page">Export HTML</button></a><span class="small muted">One report with the DMD positions and the ScoreView layouts.</span></div>` : ''}
    ${(d.rows || []).length ? `<div class="pills">${pills.filter(([k, , n]) => k === 'all' || n).map(([k, lab, n]) => `<button type="button" class="pill dmdf ${DMDF === k ? 'active' : ''}" data-f="${k}">${lab} (${n})</button>`).join('')}</div>` : ''}
    ${(d.rows || []).length ? `<div style="max-height:360px;overflow:auto"><table class="fixes"><thead><tr><th>Table</th><th>ROM</th><th>Result</th><th>Recommendation</th></tr></thead><tbody>${d.rows.filter(keep).map(x => `<tr><td><strong>${esc(x.table)}</strong></td><td class="kv small">${esc(x.rom)}</td><td class="small"><span class="${L[x.status][0]}">${L[x.status][1]}</span><div class="muted">${esc(x.text)}</div></td><td class="small">${x.verdict ? `<span class="${V[x.verdict][0]}">${V[x.verdict][1]}</span><div class="muted" style="margin-top:3px">${esc(x.advice || '')}</div>` : ''}</td></tr>`).join('')}</tbody></table></div>` : (d.scanned ? '<p class="small muted">No table has its own DMD position in dmddevice.ini, so there was nothing to carry over.</p>' : '')}</div>`;
}
// Buttons that act on ticked items are off while nothing is ticked (in their own section).  A button another rule
// switched off (for example a vPin-only action on a remote run) is left alone.
const TICK_GATES = {'ml-go': '.mlchk', 'ml-undo': '.mlundo', 'ml-reset': '.mlreset', 'pd-go': '.pdchk', 'pd-undo': '.pdundo',
  'pd-reset': '.pdreset', 'pd-restore': '.pdrest', 'ml-restore': '.mlrest', 'ba-go': '.bachk', 'ba-undo': '.baundo', 'nix-fix': '.nixchk', 'clean-go': '.cleanchk', 'st-apply': '.fixchk'};
function updateTickGates() {
  for (const [id, sel] of Object.entries(TICK_GATES)) {
    const b = document.getElementById(id);
    if (!b) continue;
    if (b.disabled && b.dataset.gated !== '1') continue;
    const box = b.closest('.decision') || document;
    const any = !!box.querySelector(sel + ':checked');
    if (b.dataset.tip === undefined) b.dataset.tip = b.title || '';
    b.disabled = !any;
    b.dataset.gated = any ? '' : '1';
    b.title = any ? b.dataset.tip : 'Tick at least one first';
  }
}
let TICK_GATE_PENDING = false;
const scheduleTickGates = () => { if (TICK_GATE_PENDING) return; TICK_GATE_PENDING = true; requestAnimationFrame(() => { TICK_GATE_PENDING = false; updateTickGates(); }); };
document.addEventListener('change', e => { if (e.target && e.target.type === 'checkbox') scheduleTickGates(); });
new MutationObserver(scheduleTickGates).observe(document.body, {childList: true, subtree: true});
/* A section that is Done shows its headline line and folds the rest ("Show details"): the lists and tables stay one click away.
   Locked boxes are already one line, and a section with anything to do (a To do / changed chip) is never folded. */
const FOLD_OPEN = new Set();
function foldDone(root) {
  root.querySelectorAll('.decision').forEach(d => {
    if (d.dataset.folded) return;
    const kids = Array.from(d.children);
    const h = kids.find(c => c.tagName === 'H3');
    if (!h) return;
    if (!h.querySelector('.stchip.st-done') || h.querySelector('.stchip.st-todo, .stchip.st-changed')) return;
    if (d.querySelector('.lk-open') || d.querySelector('.notice')) return;
    const rest = kids.filter(c => c !== h);
    if (rest.length < 3) return;
    const first = rest[0];
    const headline = (first.tagName === 'P' || first.classList.contains('small')) && (first.textContent || '').length < 500;
    const hide = headline ? rest.slice(1) : rest;
    const det = document.createElement('details');
    det.className = 'folded small';
    const sum = document.createElement('summary');
    sum.textContent = 'Show details';
    det.appendChild(sum);
    hide.forEach(k => det.appendChild(k));
    const key = (h.textContent || '').replace(/\s+/g, ' ').trim();
    if (FOLD_OPEN.has(key)) det.open = true;
    det.addEventListener('toggle', () => { if (det.open) FOLD_OPEN.add(key); else FOLD_OPEN.delete(key); });
    d.appendChild(det);
    d.dataset.folded = '1';
  });
}
let FOLD_PENDING = false;
const scheduleFold = () => { if (FOLD_PENDING) return; FOLD_PENDING = true; requestAnimationFrame(() => { FOLD_PENDING = false; foldDone(document.body); }); };
new MutationObserver(scheduleFold).observe(document.body, {childList: true, subtree: true});
// DMD positions the user set (not the 10.8 one, not written by the wizard): kept; ticked ones go back to 10.8
function customHtml(rows, cls, id, fmt) {
  if (!rows.length) return '';
  return `<details class="tini"><summary class="small"><strong>${rows.length} DMD position${rows.length === 1 ? '' : 's'} set by hand: kept</strong> <span class="muted">(nothing to do)</span></summary>
    <p class="small" style="margin:6px 0">These tables use a DMD position that was set by hand (in F12, in the file, or a file copied in), not the one from the 10.8 <code>DmdDevice.ini</code>. The wizard never changes them. <strong>Leave them as they are</strong> unless one of them is wrong on screen and the 10.8 position is known to be right for that table.</p>
    <table class="fixes"><thead><tr><th></th><th>Table</th><th>Now (set by hand)</th><th>10.8 position</th></tr></thead><tbody>
    ${rows.map(x => `<tr><td class="ck"><input type="checkbox" class="${cls}" data-t="${esc(x.table)}"></td><td><strong>${esc(x.table)}</strong></td><td class="small">${fmt(x.have)}</td><td class="small">${fmt(x.plan.displays || x.plan.dmd)}<div class="muted">${esc(x.from || '')}</div></td></tr>`).join('')}</tbody></table>
    <div class="row tight"><button type="button" id="${id}" class="btn-outline">Replace ticked with the 10.8 position</button><span class="small muted">Only for a position set by hand that is wrong. A backup is made first, and <em>Put back the position set by hand</em> undoes it. Close VPX first.</span></div></details>`;
}
// positions set by hand that a repair replaced with the 10.8 one: offered back (from the table's backup)
function restoreHtml(rows, cls, id, fmt) {
  if (!rows.length) return '';
  return `<div class="tini" style="border-left:3px solid var(--warn);padding-left:8px"><strong>${rows.length} DMD position${rows.length === 1 ? '' : 's'} set by hand ${rows.length === 1 ? 'was' : 'were'} replaced with the 10.8 position</strong>
    <p class="small" style="margin:4px 0">The backup in the table's <code>vpxwiz-backup</code> still holds the position set by hand. If the DMD looks wrong now, put it back.</p>
    <table class="fixes"><thead><tr><th></th><th>Table</th><th>Now (10.8)</th><th>Set by hand (backup)</th></tr></thead><tbody>
    ${rows.map(x => `<tr><td class="ck"><input type="checkbox" class="${cls}" data-t="${esc(x.table)}" checked></td><td><strong>${esc(x.table)}</strong></td><td class="small">${fmt(x.now)}</td><td class="small">${fmt(x.mine)}${x.at ? `<div class="muted">saved ${esc(x.at)}</div>` : ''}</td></tr>`).join('')}</tbody></table>
    <div class="row tight"><button type="button" id="${id}" class="primary">Put back the position set by hand</button><span class="small muted">A backup of the current file is made first. Close VPX first.</span></div></div>`;
}
function bindRestore(el, cls, id, url, again) {
  const b = el.querySelector('#' + id);
  if (b) b.addEventListener('click', () => guard(async () => {
    const t = [...el.querySelectorAll('.' + cls + ':checked')].map(c => c.dataset.t);
    if (!t.length) { banner('Tick at least one table.', 'err'); return; }
    const res = await api(url, {tables: t}); banner(res.message, 'ok'); await again();
  }));
}
function bindReset(el, cls, id, url, again) {
  const b = el.querySelector('#' + id);
  if (b) b.addEventListener('click', () => guard(async () => {
    const t = [...el.querySelectorAll('.' + cls + ':checked')].map(c => c.dataset.t);
    if (!t.length) { banner('Tick at least one table.', 'err'); return; }
    if (!confirm(`Replace the DMD position set by hand with the 10.8 position for:\n\n${t.join('\n')}\n\nOnly do this if the position set by hand is wrong on screen. The current file is backed up, and "Put back the position set by hand" undoes it.`)) return;
    const res = await api(url, {tables: t}); banner(res.message, 'ok'); await again();
  }));
}
let MEDIALOOP_SEL = null, MEDIALOOP_ONLINE = null;
function drawMediaLoop(el, r) {
  if (!r) { el.innerHTML = ''; return; }
  const head = `<h3>DMD &amp; FullDMD: tables without a PuP pack (MediaLoop)${r.ok ? '' : ' ' + SCAN_CHIP}</h3>`;
  const gap = `<p class="small" style="margin:0"><strong>The gap it fills:</strong> in 10.8, Popper showed each table's FullDMD video or image on the DMD screen and the DMD sat on top of it. VPX 10.9 draws the DMD screen itself, so that media is gone, unless the table has a PuP pack (the PuP plugin draws it, section above) or B2S backglass art.
      <strong>MediaLoop</strong>, a small VPX 10.9 plugin, brings it back for every other table: it loops the table's <code>medias\\(ScoreView)</code> file (Popper's FullDMD media) on the whole DMD screen, with the live DMD where the 10.8 <code>DmdDevice.ini</code> put it. It works whether the table is started from Popper or from VPX's own menu.</p>
    <p class="small muted" style="margin:4px 0 0">Not needed for: tables with a PuP pack on the DMD screen, tables whose DMD screen belongs to B2S art or their own <code>.nix</code> layout (MediaLoop steps aside), tables without a <code>(ScoreView)</code> file, and cabinets with a real DMD or no DMD screen.</p>`;
  if (MEDIALOOP_ONLINE === null && UPDATES && (UPDATES.medialoop || {}).newest) MEDIALOOP_ONLINE = {version: UPDATES.medialoop.newest};
  const pi = r.plugin || {}, on = MEDIALOOP_ONLINE;
  const newer = on && on.version && (!pi.version || on.version.split('.').map(Number).join('.') !== pi.version.split('.').map(Number).join('.'));
  const plugRow = `<div class="tini"><div class="row tight" style="margin:0"><span><strong>MediaLoop plugin:</strong> ${pi.installed ? `installed, version ${esc(pi.version || '?')} <span class="small muted">(${esc(pi.folder)})</span>` : '<span class="warn">not installed</span>'}${on ? ` <span class="small muted">&middot; newest on GitHub: ${esc(on.version)}</span>` : ''}</span>
      <button type="button" id="ml-online" class="btn-outline small-btn">Check GitHub</button>
      ${on && (newer || !pi.installed) ? `<button type="button" id="ml-install" class="primary small-btn">${pi.installed ? 'Update' : 'Install'} MediaLoop ${esc(on.version)}</button>` : ''}</div>
      <div class="small muted" style="margin-top:4px">From the release-files branch of Ltek/vpx-medialoop, into VPX's <code>plugins\\medialoop</code>; an existing copy moves to <code>_previous</code>. Close VPX first.</div></div>`;
  if (!r.ok) { el.innerHTML = `<div class="decision">${head}${plugRow}<p class="small muted" style="margin:8px 0 0">${esc(r.reason || '')}</p></div>`; bindML(el, r); return; }
  if (!pi.installed) {
    const n = (r.fix || []).length + (r.good || []).length;
    el.innerHTML = `<div class="decision">${head}${gap}${plugRow}<p class="small" style="margin:8px 0 0">${n ? `${n} tables could use it. ` : ''}Install MediaLoop first; the tables to set up are listed here then.</p></div>`;
    bindML(el, r); return;
  }
  const fix = r.fix || [], good = r.good || [], other = r.other || [], applied = r.applied || [], g = r.global;
  if (MEDIALOOP_SEL === null) MEDIALOOP_SEL = new Set(fix.map(x => x.table));
  const todo = fix.length + (g && g.needs ? 1 : 0) + ((r.restore || []).length ? 1 : 0);
  const plan = x => [x.plan.window ? 'make the DMD screen whole (a window over the whole screen, in the table\'s .ini)' : '', x.plan.dmd ? `ScoreView.DMD = ${x.plan.dmd}` : '', x.plan.none ? 'ScoreView = none (MediaLoop steps aside)' : ''].filter(Boolean).join('; ');
  const custom = r.custom || [];
  el.innerHTML = `<div class="decision"${todo ? ' style="border-color:var(--warn)"' : ''}>${head}
    ${gap}
    <details class="adv" style="margin-top:10px"><summary>More info</summary><div class="small"><ul style="margin:4px 0 0;padding-left:18px">
      <li>MediaLoop reads <code>[Plugin.MediaLoop]</code> in the table's own <code>.ini</code> itself, so it works the same from Popper and from VPX's table menu.</li>
      <li><strong>Whole screen:</strong> the table's <code>.ini</code> gets a ScoreView window over the whole DMD screen, so a DMD-sized window (in <code>VPinballX.ini</code> or the table's <code>.ini</code>) does not squeeze the video; <strong>the DMD's place:</strong> <code>ScoreView.DMD</code> from the table's <code>DmdDevice.ini</code> section, else <code>[virtualdmd]</code>.</li>
      <li><strong>A position set by hand</strong> (a <code>ScoreView.DMD</code> the wizard did not write) is kept and listed under <em>Positions set by hand</em>; tick one there only to put it back to the 10.8 position.</li>
      <li>Tables whose DMD screen belongs to B2S (backglass art, a self-contained B2S DMD) or to their own <code>.nix</code> layout get <code>ScoreView = none</code>.</li>
      <li>Tables without a <code>(ScoreView)</code> video keep their DMD window. Segment (alphanumeric) tables are left to Nixie by MediaLoop itself.</li>
      <li>Globally: <code>[Plugin.MediaLoop] Enable = 1</code> and <code>[ScoreView] Priority.MediaLoop = 35</code> (above Nixie 30, below PuP).</li>
      <li>Each table's <code>.ini</code> is copied to <code>vpxwiz-backup</code> first; <strong>Put ticked back as before</strong> undoes it.</li></ul></div></details>
    ${plugRow}
    ${g && g.needs ? `<div class="tini"><strong>VPinballX.ini:</strong> <span class="small">${Object.entries(g.updates).map(([sec, kv]) => `[${esc(sec)}] ` + Object.entries(kv).map(([k, v]) => `${esc(k)} = ${esc(v)}`).join(', ')).join('; ')}</span>
      <div class="row tight"><button type="button" id="ml-global" class="primary">Backup &amp; Switch MediaLoop on</button><span class="small muted">Close VPX first.</span></div></div>` : ''}
    ${g && g.pup_below ? `<p class="small warn" style="margin:6px 0 0">[ScoreView] Priority.PUP (${g.pup}) is not above MediaLoop's 35: fix it in the PuP section above first, or MediaLoop covers PuP FullDMD videos.</p>` : ''}
    ${fix.length ? `<div class="tini"><div class="row tight" style="margin:0"><strong>${fix.length} table${fix.length === 1 ? '' : 's'} to change</strong><button type="button" class="btn-outline small-btn" id="ml-all">Tick all</button><button type="button" class="btn-outline small-btn" id="ml-none">Untick all</button></div>
      <div style="max-height:360px;overflow:auto"><table class="fixes"><thead><tr><th></th><th>Table</th><th>Found</th><th>Change</th></tr></thead><tbody>
      ${fix.map(x => `<tr><td class="ck"><input type="checkbox" class="mlchk" data-t="${esc(x.table)}" ${MEDIALOOP_SEL.has(x.table) ? 'checked' : ''}></td><td><strong>${esc(x.table)}</strong>${x.media ? `<div class="small muted">${esc(x.media)}</div>` : ''}</td>
        <td class="small">${x.issues.map(i => `<div>${esc(i)}</div>`).join('')}${x.note ? `<div class="muted">${esc(x.note)}</div>` : ''}</td><td class="small">${plan(x)}${x.from ? `<div class="muted">${esc(x.from)}</div>` : ''}</td></tr>`).join('')}</tbody></table></div>
      <div class="row"><button type="button" id="ml-go" class="primary">Backup &amp; Change ticked</button><span class="small muted">Close VPX first.</span></div></div>` : ''}
    ${good.length ? `<details class="tini"><summary class="small"><strong>${good.length} table${good.length === 1 ? ' is' : 's are'} set up</strong></summary>
      <ul class="small files">${good.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${x.why ? esc(x.why) + ': MediaLoop steps aside' : 'DMD at ' + esc(x.have || 'auto') + (x.custom ? ' (set by hand)' : '')}${x.note ? ' &middot; ' + esc(x.note) : ''}</span></li>`).join('')}</ul></details>` : ''}
    ${restoreHtml(r.restore || [], 'mlrest', 'ml-restore', v => esc(v))}
    ${customHtml(custom, 'mlreset', 'ml-reset', v => esc(v))}
    ${other.length ? `<details class="tini"><summary class="small"><strong>${other.length} table${other.length === 1 ? '' : 's'} not changed</strong></summary>
      <ul class="small files">${other.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${esc(x.why)}</span></li>`).join('')}</ul></details>` : ''}
    ${applied.length ? `<div class="tini"><strong>${applied.length} table${applied.length === 1 ? '' : 's'} changed for MediaLoop</strong>
      <ul class="small files">${applied.map(x => `<li><label><input type="checkbox" class="mlundo" data-t="${esc(x.table)}"> ${esc(x.table)}</label></li>`).join('')}</ul>
      <div class="row tight"><button type="button" id="ml-undo" class="btn-outline">Put ticked back as before</button><span class="small muted">Restores each table's .ini from <code>vpxwiz-backup</code>.</span></div></div>` : ''}
  </div>`;
  bindML(el, r);
}
function bindML(el, r) {
  const fix = (r && r.fix) || [];
  const again = async () => { MEDIALOOP_SEL = null; drawMediaLoop(el, await api('/api/guide/medialoop-review', {}).catch(e => ({ok: false, reason: e.message}))); };
  el.querySelectorAll('.mlchk').forEach(c => c.addEventListener('change', () => { c.checked ? MEDIALOOP_SEL.add(c.dataset.t) : MEDIALOOP_SEL.delete(c.dataset.t); }));
  const all = el.querySelector('#ml-all'); if (all) all.addEventListener('click', () => { MEDIALOOP_SEL = new Set(fix.map(x => x.table)); drawMediaLoop(el, r); });
  const none = el.querySelector('#ml-none'); if (none) none.addEventListener('click', () => { MEDIALOOP_SEL = new Set(); drawMediaLoop(el, r); });
  const onl = el.querySelector('#ml-online');
  if (onl) onl.addEventListener('click', () => guard(async () => { MEDIALOOP_ONLINE = await api('/api/guide/medialoop-online', {}); drawMediaLoop(el, r); refreshUpdates('quiet'); }));
  const ins = el.querySelector('#ml-install');
  if (ins) ins.addEventListener('click', () => guard(async () => { const res = await api('/api/guide/medialoop-install', {}); banner(res.message, 'ok'); await again(); await refreshUpdates('quiet'); }));
  const gb = el.querySelector('#ml-global');
  if (gb) gb.addEventListener('click', () => guard(async () => { const res = await api('/api/guide/medialoop-global', {}); banner(res.message, 'ok'); await again(); }));
  const go = el.querySelector('#ml-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const t = [...MEDIALOOP_SEL].filter(x => fix.some(o => o.table === x));
    if (!t.length) { banner('Tick at least one table.', 'err'); return; }
    const res = await api('/api/guide/medialoop-apply', {tables: t}); banner(res.message, 'ok'); await again();
  }));
  bindReset(el, 'mlreset', 'ml-reset', '/api/guide/medialoop-reset', again);
  bindRestore(el, 'mlrest', 'ml-restore', '/api/guide/medialoop-restore', again);
  const un = el.querySelector('#ml-undo');
  if (un) un.addEventListener('click', () => guard(async () => {
    const t = [...el.querySelectorAll('.mlundo:checked')].map(c => c.dataset.t);
    if (!t.length) { banner('Tick at least one table to put back.', 'err'); return; }
    const res = await api('/api/guide/medialoop-undo', {tables: t}); banner(res.message, 'ok'); await again();
  }));
}
let PUPDMD_SEL = null;
function drawPupDmd(el, r) {
  if (!r) { el.innerHTML = ''; return; }
  if (!r.ok) {
    el.innerHTML = `<div class="decision"><h3>DMD &amp; FullDMD: tables with a PuP pack ${SCAN_CHIP}</h3>
      <p class="small muted" style="margin:0">${esc(r.reason || '')}</p></div>`;
    return;
  }
  const fix = r.fix || [], good = r.good || [], other = r.other || [], applied = r.applied || [], g = r.global;
  if (!fix.length && !good.length && !other.length && !applied.length && !(r.custom || []).length && !(r.restore || []).length) { el.innerHTML = ''; return; }
  if (PUPDMD_SEL === null) PUPDMD_SEL = new Set(fix.map(x => x.table));
  const todo = fix.length + (g && g.needs ? 1 : 0) + ((r.restore || []).length ? 1 : 0);
  const rect = a => a ? `${a[0]}, ${a[1]}, ${a[2]} &times; ${a[3]}` : '-';
  const plan = x => [x.plan.window ? 'make the DMD screen whole (a window over the whole screen, in the table\'s .ini)' : '', x.plan.prio ? 'Priority.PUP = 40' : '',
    x.plan.displays ? `DMD at ${rect(x.plan.displays)}` : '', x.plan.copy ? 'copy the FullDMD video from PinUPSystem' : ''].filter(Boolean).join('; ');
  const top = g ? Object.entries(g.others).sort((a, b) => b[1] - a[1])[0] : null;
  el.innerHTML = `<div class="decision"${todo ? ' style="border-color:var(--warn)"' : ''}><h3>DMD &amp; FullDMD: tables with a PuP pack ${todo ? `<span class="stchip st-todo" style="vertical-align:middle">${todo} to fix</span>` : '<span class="stchip st-done" style="vertical-align:middle">Done</span>'}</h3>
    <p class="small" style="margin:0">For tables whose PuP pack draws the DMD screen: the pack's FullDMD video on the whole screen, and the live DMD where the 10.8 <code>DmdDevice.ini</code> put it${r.screen ? ` (measured from the DMD screen's top left, ${r.screen.origin[0]}, ${r.screen.origin[1]}, ${r.screen.size[0]} &times; ${r.screen.size[1]})` : ''}.</p>
    <details class="adv" style="margin-top:10px"><summary>More info</summary><div class="small">
      <ul style="margin:4px 0 0;padding-left:18px">
        <li>VPX 10.9's PuP plugin draws the pack's FullDMD screen (5), or its DMD screen (1), on the ScoreView, and puts the live DMD where the pack's <code>displays.pup</code> says.</li>
        <li><strong>Whole screen:</strong> a DMD-sized ScoreView window (for Popper-style play, in <code>VPinballX.ini</code> or, from earlier builds, in the table's <code>.ini</code>) squeezes the PuP video into it. The repair gives these tables only a window over the whole DMD screen in their own <code>.ini</code>.</li>
        <li><strong>PuP wins the screen:</strong> <code>Priority.PUP = 40</code> in the table's <code>.ini</code>. VPX ignores a table's own priorities when the table is started from VPX's table menu (a VPX bug), so the global <code>[ScoreView] Priority.PUP</code> must be above the other renderers too.</li>
        <li><strong>The DMD's place:</strong> the table's own <code>DmdDevice.ini</code> section, else <code>[virtualdmd]</code>. A <code>displays.pup</code> the pack's author made is left alone (adjust it in F12 &gt; PUP &gt; Displays). A position set in F12 &gt; PUP &gt; Displays or by hand is kept and listed under <em>Positions set by hand</em>; tick one there only to put it back to the 10.8 position.</li>
        <li><strong>The video:</strong> the background video the pack's <code>screens.pup</code> names must be in the table's copy of the pack; a missing one is copied from <code>PinUPSystem</code>. <code>PinUPSystem</code> itself is never changed.</li>
        <li>Only a <code>pupvideos</code> folder with a <code>screens.pup</code> counts as a PuP pack: PinUP makes an empty folder for every ROM table.</li>
        <li>Each changed file is copied to <code>vpxwiz-backup</code> in the table folder first; <strong>Put ticked back as before</strong> undoes it.</li></ul></div></details>
    ${!r.dmddevice ? '<p class="small warn" style="margin:8px 0 0">DmdDevice.ini was not found (step 1, VPinMAME folder): the DMD places are not checked.</p>' : ''}
    ${g && g.needs ? `<div class="tini"><strong>VPinballX.ini: <code>[ScoreView] Priority.PUP = ${g.pup}</code> is not above ${esc(top ? ({nixie: 'Nixie', b2s: 'B2S', medialoop: 'MediaLoop', 'vpx.frontend': 'VPX.Frontend'}[top[0]] || top[0]) : 'the others')} (${top ? top[1] : 0}).</strong> <span class="small">Started from VPX's table menu, PuP then never gets the DMD screen.</span>
      <div class="row tight"><button type="button" id="pd-global" class="primary">Backup &amp; Set Priority.PUP = ${esc(g.set_to)}</button><span class="small muted">Safe for every table: PuP only takes the DMD screen when the table's pack uses it. Close VPX first.</span></div></div>` : ''}
    ${fix.length ? `<div class="tini"><div class="row tight" style="margin:0"><strong>${fix.length} table${fix.length === 1 ? '' : 's'} to fix</strong><button type="button" class="btn-outline small-btn" id="pd-all">Tick all</button><button type="button" class="btn-outline small-btn" id="pd-none">Untick all</button></div>
      <div style="max-height:360px;overflow:auto"><table class="fixes"><thead><tr><th></th><th>Table</th><th>Found</th><th>Fix</th></tr></thead><tbody>
      ${fix.map(x => `<tr><td class="ck"><input type="checkbox" class="pdchk" data-t="${esc(x.table)}" ${PUPDMD_SEL.has(x.table) ? 'checked' : ''}></td><td><strong>${esc(x.table)}</strong><div class="small muted">${esc(x.pack.split(/[\\/]/).pop())}${x.video ? ' &middot; ' + esc(x.video) : ''}</div></td>
        <td class="small">${x.issues.map(i => `<div>${esc(i)}</div>`).join('')}${x.note ? `<div class="muted">${esc(x.note)}</div>` : ''}</td><td class="small">${plan(x)}<div class="muted">${esc(x.from || '')}</div></td></tr>`).join('')}</tbody></table></div>
      <div class="row"><button type="button" id="pd-go" class="primary">Backup &amp; Fix ticked</button><span class="small muted">Close VPX first. Then start a table to check the video and the DMD's place.</span></div></div>` : ''}
    ${good.length ? `<details class="tini"><summary class="small"><strong>${good.length} table${good.length === 1 ? ' is' : 's are'} right</strong></summary>
      <ul class="small files">${good.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">DMD at ${rect(x.have || x.want)}${x.custom ? ' (set by hand)' : ''}${x.note ? ' &middot; ' + esc(x.note) : ''}</span></li>`).join('')}</ul></details>` : ''}
    ${restoreHtml(r.restore || [], 'pdrest', 'pd-restore', rect)}
    ${customHtml(r.custom || [], 'pdreset', 'pd-reset', rect)}
    ${other.length ? `<details class="tini"><summary class="small"><strong>${other.length} table${other.length === 1 ? '' : 's'} not changed</strong> <span class="muted">(their PuP pack does not use the DMD screen, or the PuP folder is empty)</span></summary>
      <p class="small" style="margin:4px 0">Started from Popper, these show Popper's FullDMD video around their DMD window, as in 10.8.</p>
      <ul class="small files">${other.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${esc(x.why)}</span></li>`).join('')}</ul></details>` : ''}
    ${applied.length ? `<div class="tini"><strong>${applied.length} table${applied.length === 1 ? '' : 's'} changed by this repair</strong>
      <ul class="small files">${applied.map(x => `<li><label><input type="checkbox" class="pdundo" data-t="${esc(x.table)}"> ${esc(x.table)}</label></li>`).join('')}</ul>
      <div class="row tight"><button type="button" id="pd-undo" class="btn-outline">Put ticked back as before</button><span class="small muted">Restores each table's .ini and displays.pup from <code>vpxwiz-backup</code> and removes a video the repair copied.</span></div></div>` : ''}
  </div>`;
  const redraw = () => drawPupDmd(el, r);
  el.querySelectorAll('.pdchk').forEach(c => c.addEventListener('change', () => { c.checked ? PUPDMD_SEL.add(c.dataset.t) : PUPDMD_SEL.delete(c.dataset.t); }));
  const all = el.querySelector('#pd-all'); if (all) all.addEventListener('click', () => { PUPDMD_SEL = new Set(fix.map(x => x.table)); redraw(); });
  const none = el.querySelector('#pd-none'); if (none) none.addEventListener('click', () => { PUPDMD_SEL = new Set(); redraw(); });
  const again = async () => { PUPDMD_SEL = null; drawPupDmd(el, await api('/api/guide/pupdmd-review', {})); };
  const gb = el.querySelector('#pd-global');
  if (gb) gb.addEventListener('click', () => guard(async () => { const res = await api('/api/guide/pupdmd-global', {}); banner(res.message, 'ok'); await again(); }));
  const go = el.querySelector('#pd-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const t = [...PUPDMD_SEL].filter(x => fix.some(o => o.table === x));
    if (!t.length) { banner('Tick at least one table.', 'err'); return; }
    const res = await api('/api/guide/pupdmd-apply', {tables: t}); banner(res.message, 'ok'); await again();
  }));
  bindReset(el, 'pdreset', 'pd-reset', '/api/guide/pupdmd-reset', again);
  bindRestore(el, 'pdrest', 'pd-restore', '/api/guide/pupdmd-restore', again);
  const un = el.querySelector('#pd-undo');
  if (un) un.addEventListener('click', () => guard(async () => {
    const t = [...el.querySelectorAll('.pdundo:checked')].map(c => c.dataset.t);
    if (!t.length) { banner('Tick at least one table to put back.', 'err'); return; }
    const res = await api('/api/guide/pupdmd-undo', {tables: t}); banner(res.message, 'ok'); await again();
  }));
}
let REFRESH_SEL = null;
function drawRefresh(el, r) {
  if (!r || !r.ok) { el.innerHTML = r && r.reason && r.mode !== 'move' ? `<p class="small muted" style="margin:8px 0 0">Update changed tables: ${esc(r.reason)}</p>` : ''; return; }
  const t = r.tables || [], nw = r.newer || [];
  if (!t.length && !nw.length) { el.innerHTML = `<p class="small muted" style="margin:8px 0 0">Update changed tables: the ${r.checked} migrated table${r.checked === 1 ? '' : 's'} match 10.8 (nothing replaced there since the migration).</p>`; return; }
  if (!REFRESH_SEL) REFRESH_SEL = new Set(t.map(x => x.table));
  const hl = r.mode === 'hardlink';
  el.innerHTML = sectHtml('refresh', 'Update changed tables', `${t.length} table${t.length === 1 ? '' : 's'} changed in 10.8${nw.length ? `, ${nw.length} newer in 10.9` : ''}`, `
    <p class="small" style="margin:0">The table files below are different in 10.8 than in 10.9: a new version was put in the 10.8 folder after the table was migrated${hl ? ', so the hardlink to the old file no longer points at it' : ''}. <strong>Update</strong> replaces only those files in 10.9 with ${hl ? 'a new hardlink (no extra space)' : 'a copy of the 10.8 file'}. Settings, high scores, <code>nvram</code>, <code>.ini</code>, <code>.info</code> and <code>.nix</code> are never touched. A file saved later in 10.9 than in 10.8 is left alone. Close VPX and Popper first.</p>
    ${t.length ? `<div class="row tight"><button type="button" class="btn-outline small-btn" id="rf-all">Tick all</button><button type="button" class="btn-outline small-btn" id="rf-none">Untick all</button></div>
    <div style="max-height:320px;overflow:auto"><table class="fixes"><thead><tr><th></th><th>Table</th><th>What changes</th><th>Size</th></tr></thead><tbody>
    ${t.map(x => `<tr><td class="ck"><input type="checkbox" class="rfchk" data-t="${esc(x.table)}" ${REFRESH_SEL.has(x.table) ? 'checked' : ''}></td><td><strong>${esc(x.table)}</strong></td>
      <td class="small">${x.update ? `${x.update} file${x.update === 1 ? '' : 's'} newer or new in 10.8` : ''}${x.update && x.relink ? '; ' : ''}${x.relink ? `${x.relink} identical cop${x.relink === 1 ? 'y' : 'ies'} to link` : ''}
        <details><summary class="small muted">Show files</summary><ul class="small files">${x.files.map(f => `<li><code>${esc(f.rel)}</code> <span class="muted">${f.state === 'update' ? 'replaced' : f.state === 'new' ? 'added' : 'linked'}, ${fmt(f.size)}</span></li>`).join('')}</ul></details></td>
      <td class="small">${fmt(x.bytes)}</td></tr>`).join('')}</tbody></table></div>
    <div class="row"><button type="button" id="rf-go" class="primary">Update ticked tables</button><span class="small muted">${hl ? 'Each file is relinked from 10.8; the old 10.9 data is freed.' : 'Each file is copied through a temporary name, so a failure keeps the old file.'}</span></div>` : ''}
    ${nw.length ? `<details class="tini"><summary class="small"><strong>${nw.length} table${nw.length === 1 ? ' has' : 's have'} a newer file in 10.9 than in 10.8</strong> <span class="muted">(left alone: saved in VPX 10.9 after the 10.8 file)</span></summary>
      <ul class="small files">${nw.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${x.files.map(esc).join(', ')}</span></li>`).join('')}</ul></details>` : ''}
  `, t.length ? 'border-color:var(--warn)' : '');
  bindSects(el);
  el.querySelectorAll('.rfchk').forEach(c => c.addEventListener('change', () => { c.checked ? REFRESH_SEL.add(c.dataset.t) : REFRESH_SEL.delete(c.dataset.t); }));
  const all = el.querySelector('#rf-all'); if (all) all.addEventListener('click', () => { REFRESH_SEL = new Set(t.map(x => x.table)); drawRefresh(el, r); });
  const none = el.querySelector('#rf-none'); if (none) none.addEventListener('click', () => { REFRESH_SEL = new Set(); drawRefresh(el, r); });
  const go = el.querySelector('#rf-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const pick = [...REFRESH_SEL].filter(x => t.some(o => o.table === x));
    if (!pick.length) { banner('Tick at least one table.', 'err'); return; }
    const res = await api('/api/guide/refresh-apply', {tables: pick}); banner(res.message, res.errors && res.errors.length ? 'err' : 'ok'); REFRESH_SEL = null;
    drawRefresh(el, await api('/api/guide/refresh-review', {}));
  }));
}
let B2SART_SEL = null;
function drawB2sArt(el, r) {
  const sk = (r && r.skipped) || [];
  if (r && !r.ok && r.reason) {  // no scan this session: say so, instead of hiding the part
    el.innerHTML = `<div class="decision"><h3>DMD screen: backglass art ${SCAN_CHIP}</h3>
      <p class="small muted" style="margin:0">Some backglasses bring their own picture for the DMD screen. The tables that can show it are listed after this session's table scan.</p></div>`;
    return;
  }
  if (!r || !r.ok || (!r.offer.length && !r.empty.length && !r.applied.length && !sk.length)) { el.innerHTML = ''; return; }
  if (B2SART_SEL === null) B2SART_SEL = new Set(r.popper ? [] : r.offer.map(x => x.table));  // Popper keeps its FullDMD video: off by default
  const n = r.offer.length;
  el.innerHTML = `<div class="decision"${r.empty.length ? ' style="border-color:var(--warn)"' : ''}><h3>DMD screen: backglass art ${r.empty.length ? `<span class="stchip st-todo" style="vertical-align:middle">${r.empty.length} empty DMD window${r.empty.length === 1 ? '' : 's'}</span>` : (r.offer.length ? OPT_CHIP : '')}</h3>
    <p class="small" style="margin:0">${r.popper
      ? 'These tables have a DMD picture in their backglass (<code>.directb2s</code>) that is not shown now: the DMD screen shows Popper\'s FullDMD media, when the table has some. <strong>Tick a table</strong> to show its backglass\'s DMD picture instead, with the live DMD in it. Popper\'s media then no longer shows for that table; Popper\'s settings are not changed.'
      : 'These tables have a DMD picture in their backglass (<code>.directb2s</code>) that is not shown now: the DMD screen shows only the DMD. <strong>Tick a table</strong> to show its backglass\'s DMD picture, with the live DMD in it.'}</p>
    <details class="adv" style="margin-top:10px"><summary>More info</summary><div class="small">
      <p style="margin:0">A table is listed only when all of these are true:</p>
      <ul style="margin:4px 0 0;padding-left:18px">
        <li>Its <code>.directb2s</code> has its own full-DMD picture with an empty DMD window in it.</li>
        <li>That picture doesn't draw its own scores in that window.</li>
        <li>It has no <code>.nix</code> file.</li>
        <li>Its PuP pack doesn't use the DMD screen. The wizard checks the pack's <code>screens.pup</code> for an active ScoreView screen, the same check it makes when migrating.</li>
        <li>The 10.8 <code>DmdDevice.ini</code> gives a DMD position for it (its own or the global one), on one of the screens.</li></ul>
      <p style="margin:6px 0 0">The <strong>Screens</strong> column says what else the table shows: <strong>B2S only</strong>, or its PuP pack and the screens that pack uses (Topper, Backglass). Ticking a table changes only its DMD screen: its own <code>.ini</code> gets <code>Priority.B2S = 40</code> and <code>ScoreViewFullScreen = 1</code> under <code>[ScoreView]</code>; the backglass and topper stay as they are, so a PuP pack on those keeps playing there.</p>
      <p style="margin:6px 0 0">The wizard only knows a PuP pack that step 5's scan matched to the table. A pack in a folder with another name is not seen: if such a pack uses the DMD screen, the table can be listed by mistake. <strong>Put ticked back as before</strong> undoes it.</p>
      <p style="margin:6px 0 0"><strong>Before ticking a table:</strong></p>
      <ul style="margin:4px 0 0;padding-left:18px">
        <li>With Popper, its FullDMD video no longer shows for that table.</li>
        <li>The DMD may not line up with the window in the picture, most likely on rows that use <em>the global DmdDevice.ini position</em> (one position for every table). Fine-tune it in VPX with F12 &gt; B2S.</li>
        <li>The picture is stretched to fill the DMD screen, so art of another shape (for example 4:3 on a 16:9 screen) looks squashed. The picture's size is in the last column.</li>
        <li>B2S then wins that table's DMD screen: a PuP pack or <code>.nix</code> that uses the DMD screen, added later, doesn't show until the table is put back.</li>
        <li>The DMD's place is written into the <code>.directb2s</code>: a newly downloaded backglass doesn't have it. Tick the table again after replacing it.</li>
        <li><strong>Put ticked back as before</strong> undoes all of it. Try two tables first, one of each position kind, and play them.</li></ul></div></details>
    ${r.empty.length ? `<div class="tini"><strong>${r.empty.length} table${r.empty.length === 1 ? ' shows' : 's show'} an empty DMD window today:</strong> <span class="small">B2S draws the backglass picture on the DMD screen, but the backglass has no place for the DMD in it, so the DMD is not shown. Tick ${r.empty.length === 1 ? 'it' : 'them'} below (when listed), or lower <code>Priority.B2S</code> below Nixie for ${r.empty.length === 1 ? 'it' : 'them'}.</span>
      <ul class="small files">${r.empty.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${esc(x.why)}</span></li>`).join('')}</ul></div>` : ''}
    ${n ? `<div class="tini"><div class="row tight" style="margin:0"><strong>${n} table${n === 1 ? '' : 's'} can show ${n === 1 ? 'its' : 'their'} backglass art</strong><button type="button" class="btn-outline small-btn" id="ba-all">Tick all</button><button type="button" class="btn-outline small-btn" id="ba-none">Untick all</button></div>
      <div style="max-height:320px;overflow:auto"><table class="fixes"><thead><tr><th></th><th>Table</th><th>Screens</th><th>DMD in the picture</th></tr></thead><tbody>
      ${r.offer.map(x => `<tr><td class="ck"><input type="checkbox" class="bachk" data-t="${esc(x.table)}" ${B2SART_SEL.has(x.table) ? 'checked' : ''}></td><td><strong>${esc(x.table)}</strong></td><td class="small">${esc(x.screens || 'B2S only')}</td><td class="small kv">${x.rect[2]} &times; ${x.rect[3]} at ${x.rect[0]}, ${x.rect[1]} <span class="muted">(picture ${x.size[0]} &times; ${x.size[1]}, from ${esc(x.from)})</span></td></tr>`).join('')}</tbody></table></div>
      <div class="row"><button type="button" id="ba-go" class="primary">Backup &amp; Use the backglass art for ticked</button><span class="small muted">Adds the DMD's place to each backglass (a copy of the original goes to <code>vpxwiz-backup</code>; a hardlinked 10.8 backglass is not changed) and gives the table a full-screen ScoreView with B2S first. Close VPX first. Fine-tune a position in VPX with F12 &gt; B2S.</span></div></div>`
      : (r.reason ? `<p class="small muted" style="margin:8px 0 0">${esc(r.reason)}</p>` : '<p class="small muted" style="margin:8px 0 0">No table can show its backglass art: see why below.</p>')}
    ${sk.length ? `<details class="tini"><summary class="small"><strong>${sk.length} table${sk.length === 1 ? '' : 's'} left out</strong> <span class="muted">(${sk.length === 1 ? 'its backglass has' : 'their backglasses have'} the picture, but the DMD can't go in it as things are)</span></summary>
      <ul class="small files">${sk.map(x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${esc(x.why)}</span></li>`).join('')}</ul></details>` : ''}
    ${r.applied.length ? `<div class="tini"><strong>${r.applied.length} table${r.applied.length === 1 ? ' uses' : 's use'} the backglass art</strong> <span class="small muted">(set by the wizard)</span>
      <ul class="small files">${r.applied.map(x => `<li><label><input type="checkbox" class="baundo" data-t="${esc(x.table)}"> ${esc(x.table)}</label></li>`).join('')}</ul>
      <div class="row tight"><button type="button" id="ba-undo" class="btn-outline">Put ticked back as before</button><span class="small muted">Restores the original backglass and table settings from <code>vpxwiz-backup</code>.</span></div></div>` : ''}
  </div>`;
  const redraw = () => drawB2sArt(el, r);
  el.querySelectorAll('.bachk').forEach(c => c.addEventListener('change', () => { c.checked ? B2SART_SEL.add(c.dataset.t) : B2SART_SEL.delete(c.dataset.t); }));
  const all = el.querySelector('#ba-all'); if (all) all.addEventListener('click', () => { B2SART_SEL = new Set(r.offer.map(x => x.table)); redraw(); });
  const none = el.querySelector('#ba-none'); if (none) none.addEventListener('click', () => { B2SART_SEL = new Set(); redraw(); });
  const go = el.querySelector('#ba-go');
  if (go) go.addEventListener('click', () => guard(async () => {
    const t = [...B2SART_SEL].filter(x => r.offer.some(o => o.table === x));
    if (!t.length) { banner('Tick at least one table.', 'err'); return; }
    const res = await api('/api/guide/b2sart-apply', {tables: t}); banner(res.message, 'ok'); B2SART_SEL = null;
    drawB2sArt(el, await api('/api/guide/b2sart-review', {}));
  }));
  const un = el.querySelector('#ba-undo');
  if (un) un.addEventListener('click', () => guard(async () => {
    const t = [...el.querySelectorAll('.baundo:checked')].map(c => c.dataset.t);
    if (!t.length) { banner('Tick at least one table to put back.', 'err'); return; }
    const res = await api('/api/guide/b2sart-undo', {tables: t}); banner(res.message, 'ok');
    drawB2sArt(el, await api('/api/guide/b2sart-review', {}));
  }));
}
function drawInput(el, d) {
  if (!d || !d.found || d.kept) { el.innerHTML = ''; return; }
  const nice = v => v == null ? '<span class="muted">(not set)</span>' : v === '' ? '<span class="muted">(empty)</span>' : `<code>${esc(v)}</code>`;
  const need = !!d.newer;  // the setup was most likely made in the default-location file: yellow; otherwise optional
  const n = d.diffs.length;
  el.innerHTML = `<div class="decision"${need ? ' style="border-color:var(--warn)"' : ''}><h3>Sync VPX settings: default location &rarr; custom location ${need ? '<span class="stchip st-todo" style="vertical-align:middle">To do</span>' : OPT_CHIP}</h3>
    <p class="small" style="margin:0">VPX 10.9 has two settings files here. Its <strong>default location</strong> <code>${esc(d.app)}</code> is used when VPX is started without <code>-PrefPath</code> (for example <code>VPinballX_BGFX64.exe</code> on its own). The <strong>custom location</strong> <code>${esc(d.pref)}</code> (the Unified layout) is used by <code>VPinballX.cmd</code>, the Desktop shortcut and Popper. Their plunger, nudge or button settings differ.
      ${d.newer ? '<strong>The default-location file was saved last, so the current setup is most likely there</strong>: that is why it can work when the exe is started directly, and not from Popper or <code>VPinballX.cmd</code>.' : 'The custom-location file was saved last. If the plunger, nudge and buttons work from Popper, keep it as it is.'}</p>
    <p class="small" style="margin:6px 0 0"><strong>${n} input setting${n === 1 ? '' : 's'} differ${n === 1 ? 's' : ''}</strong>${d.labels_only ? ` <span class="muted">(${d.labels_only} more only differ in their button or axis names, which a new VPX build renames: ignored)</span>` : ''}. ${need ? 'Copy them so Popper and <code>VPinballX.cmd</code> use the same setup.' : 'Popper and <code>VPinballX.cmd</code> use the custom location, so nothing is broken; copy them only if the setup made with the exe should win.'}</p>
    <details style="margin-top:4px"><summary class="small">Show the ${n} setting${n === 1 ? '' : 's'}</summary>
    <table class="fixes" style="margin-top:6px"><thead><tr><th>Setting</th><th>Custom location (now)</th><th>Default location</th></tr></thead><tbody>
      ${d.diffs.map(x => `<tr><td class="kv small">[${esc(x.section)}] ${esc(x.key)}</td><td class="small">${nice(x.unified)}</td><td class="small">${nice(x.appdata)}</td></tr>`).join('')}</tbody></table></details>
    <div class="row"><button type="button" id="in-copy" class="${d.newer ? 'primary' : 'btn-outline'}">Backup &amp; Copy into the custom location</button><button type="button" id="in-keep" class="btn-outline">Keep the custom location as it is</button>
      <span class="small muted">Copies only these input settings (<code>[Input]</code>, and the lockbar, nudge, tilt and plunger settings); the windows, DMD and other settings stay. Close VPX first. From now on start VPX with <code>VPinballX.cmd</code> (or its Desktop shortcut).</span></div></div>`;
  el.querySelector('#in-copy').addEventListener('click', () => guard(async () => { const r = await api('/api/guide/input-copy', {}); banner(r.message, 'ok'); await render(); }));
  el.querySelector('#in-keep').addEventListener('click', () => guard(async () => { const r = await api('/api/guide/input-keep', {}); banner(r.message, 'ok'); await render(); }));
}
function drawTini(el, r) {
  if (!r) { el.innerHTML = ''; return; }
  const w = r.windows || [], dc = r.default_cfg || {}, miss = dc.missing || [], tg = r.ties_global || [], tt = r.ties_tables || [], dof = r.dof_twice || {};
  const n = w.length + (miss.length ? 1 : 0) + tg.length + tt.length + (dof.risk ? 1 : 0);
  const list = (arr, f) => `<details><summary class="small">Show ${arr.length}</summary><ul class="small files">${arr.slice(0, 200).map(f).join('')}</ul></details>`;
  const tie = t => `${esc(t.window)}: ${t.renderers.map(esc).join(' and ')} both at ${t.value}`;
  el.innerHTML = `<div class="decision"${n ? ' style="border-color:var(--warn)"' : ''}><h3>Table settings carried over from 10.8 ${n ? `<span class="stchip st-todo" style="vertical-align:middle">${n} to fix</span>` : '<span class="stchip st-done" style="vertical-align:middle">Done</span>'}</h3>
    ${!n ? '<p class="small ok" style="margin:0">\u2713 No 10.8 window settings in the table settings, no tied renderer priorities, every table has PinMAME\'s default.cfg, and DOF is not driven twice.</p>' : ''}
    ${w.length ? `<div class="tini"><strong>${w.length} table${w.length === 1 ? '' : 's'} with 10.8 window settings.</strong> <span class="small">Their <code>.ini</code> names a window's display the 10.8 way (a number), so VPX 10.9 puts that window on the main screen, whatever VPinballX.ini says.</span>
      ${list(w, x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${x.keys.map(esc).join(', ')}</span></li>`)}
      <div class="row tight"><button type="button" class="primary tini-fix" data-what="windows">Backup &amp; Remove them</button><span class="small muted">Removes only those lines; VPinballX.ini then places the windows. A dated backup of each file is made first.</span></div></div>` : ''}
    ${miss.length ? `<div class="tini"><strong>${miss.length} table${miss.length === 1 ? '' : 's'} without PinMAME's default.cfg.</strong> <span class="small">VPinMAME applied <code>cfg\\default.cfg</code> (its defaults for every ROM) in 10.8; VPX 10.9 reads it from each table's <code>pinmame\\cfg</code>.</span>
      ${list(miss, x => `<li>${esc(x)}</li>`)}
      <div class="row tight"><button type="button" class="primary tini-fix" data-what="default_cfg">Copy default.cfg into them</button><span class="small muted">From <code>${esc(dc.source)}</code>. Existing files are not touched.</span></div></div>` : ''}
    ${tg.length ? `<div class="tini"><strong>Tied renderer priorities in VPinballX.ini:</strong> ${tg.map(tie).join('; ')}. <span class="small">With a tie, the order the plugins load decides which one shows. Apply the priorities recommended above, under VPinballX.ini settings to fix (click Run Checks at the top if it is not filled in).</span></div>` : ''}
    ${tt.length ? `<div class="tini"><strong>${tt.length} table${tt.length === 1 ? '' : 's'} with tied renderer priorities</strong> <span class="small">(their own <code>.ini</code> against VPinballX.ini). Give the one that should show a higher number in that table's <code>[ScoreView]</code> / <code>[Backglass]</code> / <code>[Topper]</code>.</span>
      ${list(tt, x => `<li><strong>${esc(x.table)}</strong> <span class="muted">${x.ties.map(tie).join('; ')}</span></li>`)}</div>` : ''}
    ${dof.risk ? `<div class="tini"><strong>DOF may fire twice.</strong> <span class="small">${esc(dof.why)} Fix: in <code>${esc(dof.xml)}</code> set <code>&lt;ArePluginsOn&gt;0&lt;/ArePluginsOn&gt;</code> (or turn plugins off in the B2S settings), or move DirectOutput out of <code>${esc(dof.plugin_dir)}</code>. 10.8 needs that plugin, so change it once only 10.9 is played.</span></div>` : ''}
  </div>`;
  el.querySelectorAll('.tini-fix').forEach(b => b.addEventListener('click', () => guard(async () => {
    const res = await api('/api/guide/table-ini-repair', {what: [b.dataset.what]}); banner(res.message, 'ok');
    drawTini(el, await api('/api/guide/table-ini-review', {}));
  })));
}
function drawNix(el, r) {
  const ST = {ok: ['ok', '\u2713 fine'], warning: ['warn', 'shows part of it'], problem: ['err', 'VPX ignores it'], unused: ['warn', 'never loaded']};
  if (!r) {
    el.innerHTML = `<div class="decision"><h3>ScoreView layouts (.nix): Review &amp; repair ${SCAN_CHIP}</h3>
      <p class="small" style="margin:0">VPX 10.9 draws the DMD and score displays from a table's <code>.nix</code> layout, when it has one. VPX drops a whole file on its first mistake, with no message, and uses a plain DMD instead. The review reads every table's layout the way VPX does.</p>
      <div class="row"><button type="button" id="nix-go" class="btn-outline">Review the layouts</button><span class="small muted">Reads only. Run Checks at the top reviews them too.</span></div></div>`;
    el.querySelector('#nix-go').addEventListener('click', () => guard(async () => drawNix(el, await api('/api/guide/nix-review', {}))));
    return;
  }
  const items = r.items || [], c = r.counts || {}, fixable = items.filter(i => i.fix);
  const bad = items.filter(i => i.status !== 'ok');
  el.innerHTML = `<div class="decision"${bad.length ? ' style="border-color:var(--warn)"' : ''}><h3>ScoreView layouts (.nix): Review &amp; repair ${bad.length ? `<span class="stchip st-todo" style="vertical-align:middle">${bad.length} to look at</span>` : '<span class="stchip st-done" style="vertical-align:middle">Done</span>'}</h3>
    <p class="small" style="margin:0">${(() => { const nx = items.filter(i => i.kind === 'nix'), n = k => nx.filter(i => i.status === k).length, b = items.filter(i => i.kind === 'b2s').length;
      return `${nx.length} <code>.nix</code> layout file(s) in ${esc(r.tables)}${nx.length ? `: ${n('ok')} fine, ${n('warning')} that show only part, ${n('problem')} VPX ignores, ${n('unused')} never loaded` : ' (none were found, so VPX uses its plain DMD)'}. ${b} table(s) whose B2S draws the DMD screen itself${b ? ' would be squeezed into the DMD window' : ''}.${r.scoreview_windowed ? ' The ScoreView is a window (FullDMD), so these are checked too.' : ''}`; })()}</p>
    ${items.length ? `<div style="max-height:420px;overflow:auto"><table class="fixes"><thead><tr><th>Fix</th><th>Table</th><th>File</th><th>Found</th></tr></thead><tbody>
      ${items.map(i => `<tr><td class="ck">${i.fix ? `<input type="checkbox" class="nixchk" data-id="${esc(i.id)}" checked aria-label="${esc(i.table)}">` : ''}</td>
        <td><strong>${esc(i.table)}</strong></td><td class="kv small">${esc(i.file.split(/[\\/]/).pop())}</td>
        <td class="small"><span class="${ST[i.status][0]}">${i.kind === 'b2s' ? 'B2S DMD squeezed' : ST[i.status][1]}</span>${i.problems.map(x => `<div>${esc(x)}</div>`).join('')}${i.notes.map(x => `<div class="muted">${esc(x)}</div>`).join('')}${i.fix ? `<div class="ok">Repair: ${esc(i.fix_text)}</div>` : ''}</td></tr>`).join('')}</tbody></table></div>`
      : '<p class="small muted">No table has a .nix layout: VPX uses its plain DMD for all of them, which is fine.</p>'}
    <div class="row">${fixable.length ? `<button type="button" id="nix-fix" class="primary">Backup &amp; Repair ticked</button>` : ''}<button type="button" id="nix-again" class="btn-outline">Review again</button>
      <a class="btnlink" href="/api/guide/scoreview-report.csv" download><button type="button" class="btn-outline" title="The ScoreView layouts and the DMD positions in one CSV file">Export CSV</button></a>
      <a class="btnlink" href="/api/guide/scoreview-report.html" download><button type="button" class="btn-outline" title="The ScoreView layouts and the DMD positions as an HTML page">Export HTML</button></a>
      <span class="small muted">${fixable.length ? 'A misnamed layout is copied under the right name (the original stays); a table settings file is backed up before it changes. Close VPX first.' : 'Files VPX ignores are not changed: fix them by hand, at the line named, or remove them.'}</span></div></div>
    ${dmdHtml(r.dmd)}`;
  el.querySelector('#nix-again').addEventListener('click', () => guard(async () => drawNix(el, await api('/api/guide/nix-review', {}))));
  const prep = el.querySelector('#dmd-prep');
  if (prep) prep.addEventListener('click', () => guard(async () => {
    const want = (r.dmd || {}).to_migrate || [];
    const st = await migState();
    const o = Object.assign({}, st.options || {}, {migrate_dmd_positions: true, force_dmd_ini: true});
    await api('/api/guide/mig-options', {options: {migrate_dmd_positions: true, force_dmd_ini: true}});
    DMD_PENDING = new Set(want);
    const how = await startScan(st, o);
    if (how === 'busy') return;
    MIG.sel = new Set(); MIG.loaded = false;
    await gotoStep('migrate');
    if (how === 'started') legacyJob(async () => { await render(); });
  }));
  el.querySelectorAll('.dmdf').forEach(b => b.addEventListener('click', () => { DMDF = b.dataset.f; const y = window.scrollY; drawNix(el, r); window.scrollTo(0, y); }));
  const fx = el.querySelector('#nix-fix');
  if (fx) fx.addEventListener('click', () => guard(async () => {
    const ids = Array.from(el.querySelectorAll('.nixchk:checked')).map(x => x.dataset.id);
    if (!ids.length) { banner('Tick at least one item to repair.', 'err'); return; }
    const res = await api('/api/guide/nix-repair', {ids});
    banner(res.message, 'ok'); drawNix(el, await api('/api/guide/nix-review', {}));
  }));
}
function drawClean(el, r) {
  const f = (r && r.findings) || [];
  if (!f.length) { el.innerHTML = ''; return; }
  el.innerHTML = `<div class="decision"><h3>Settings file clean-up (${f.length})</h3>
    <p class="small muted" style="margin-top:0">Settings carried over from 10.8 that are written more than once, or that VPX 10.9 no longer reads. VPX reads setting names without regard to capitals and uses the last line of a repeated setting, so removing the extra lines changes nothing in how it behaves.</p>
    <table class="fixes"><thead><tr><th>Fix</th><th>Setting</th><th>Found</th><th>After the clean-up</th><th>Why</th></tr></thead><tbody>
    ${f.map(x => `<tr><td class="ck"><input type="checkbox" class="cleanchk" data-id="${esc(x.id)}" checked aria-label="${esc(x.key)}"></td>
      <td><strong>${esc(x.key)}</strong><div class="small muted">[${esc(x.section)}]</div></td>
      <td>${x.lines.map(([n, t]) => `<div class="kv">line ${n}: ${esc(t.trim())}</div>`).join('')}</td>
      <td>${x.keep ? `<div class="kv">${esc(x.keep)}</div>` : '<span class="muted">(removed)</span>'}</td>
      <td class="small">${esc(x.why)}</td></tr>`).join('')}</tbody></table>
    <div class="row"><button id="clean-go" class="primary">Clean up ticked settings</button><span class="muted small">A dated backup of <code>${esc(r.ini)}</code> is made first. Close VPX first.</span></div></div>`;
  el.querySelector('#clean-go').addEventListener('click', () => guard(async () => {
    const ids = Array.from(el.querySelectorAll('.cleanchk:checked')).map(c => c.dataset.id);
    if (!ids.length) { banner('Tick at least one setting.', 'err'); return; }
    const res = await api('/api/guide/ini-clean-apply', {ids});
    banner(res.message, 'ok'); await render();
  }));
}
function renderHealth(el, chk) {
  const box = inner => `<div class="decision" style="border-color:var(--warn)"><h3>VPinballX.ini settings to fix</h3>${inner}</div>`;
  if (!chk) { el.innerHTML = box('<p class="muted" style="margin:0">No result.</p>'); return; }
  const warns = (chk.warnings || []).map(w => `<div class="warn">Warning: ${esc(w)}</div>`).join('');
  if (!chk.exists) { el.innerHTML = box(`${warns}<p class="warn" style="margin:0">No VPinballX.ini found at <code>${esc(chk.ini_path || chk.pref_ini || '')}</code>. Install VPX 10.9 (step 4) and start it once.</p>`); return; }
  const fixes = (chk.fixes || []).filter(f => f.needs_fix);
  const adv = ((DISPLAY || {}).advice || {}).fixes || {};
  const verdict = f => (adv[f.id] || {}).verdict || (f.tier === 1 ? 'recommended' : 'optional');
  const VLAB = {recommended:['Recommended','ok'], optional:['Optional','muted'], not_needed:['Not needed for these screens','muted']};
  const name = t => String(t).replace(/\s*\(.*\)\s*$/, '');
  const kv = (sec, o) => Object.keys(o || {}).length ? Object.entries(o).map(([k, v]) => `<div class="kv">${esc(k)} = ${v === '' || v == null ? '<span class="muted">(not set)</span>' : esc(v)}</div>`).join('') : '<span class="muted">(not set)</span>';
  const now = f => { const o = {}; for (const k of Object.keys(f.updates || {})) o[k] = (f.current || {})[k] ?? ''; return o; };
  el.innerHTML = `<div class="decision"${fixes.length ? ' style="border-color:var(--warn)"' : ''}><h3>VPinballX.ini settings to fix ${fixes.length ? `<span class="stchip st-todo" style="vertical-align:middle">${fixes.length} to fix</span>` : '<span class="stchip st-done" style="vertical-align:middle">Done</span>'}</h3>
    ${warns}<div class="small muted">Checked <code>${esc(chk.ini_path)}</code></div>
    ${chk.can_save_to_pref ? `<div class="row"><button id="st-save">Save this file as ${esc(chk.pref_ini)}</button></div>` : ''}
    ${fixes.length ? `<div>
      <table class="fixes"><thead><tr><th>Fix</th><th>Setting</th><th>Why</th><th>Now</th><th>Will be</th></tr></thead><tbody>
      ${fixes.map(f => { const v = verdict(f), [vl, vc] = VLAB[v]; return `<tr class="${v === 'not_needed' ? 'dim' : ''}"><td class="ck"><input type="checkbox" class="fixchk" data-id="${esc(f.id)}" ${v === 'recommended' ? 'checked' : ''} aria-label="${esc(name(f.title))}"></td>
        <td><strong>${esc(name(f.title))}</strong><div class="small ${vc}">${vl}</div><div class="small muted">[${esc(f.section)}]</div></td>
        <td>${esc(f.reason)}${adv[f.id] ? `<div class="small" style="margin-top:4px">For these screens: ${esc(adv[f.id].why)}</div>` : ''}</td><td>${kv(f.section, now(f))}</td><td>${kv(f.section, f.updates)}</td></tr>`; }).join('')}</tbody></table>
      <div class="row"><button id="st-apply" class="primary">Apply ticked fixes</button><span class="muted small">A dated backup of the file is made first.</span></div></div>`
      : '<p class="ok" style="margin:6px 0 0">\u2713 Nothing to fix.</p>'}</div>`;
  const apply = el.querySelector('#st-apply');
  if (apply) apply.addEventListener('click', () => guard(async () => {
    const ids = Array.from(el.querySelectorAll('.fixchk:checked')).map(c => c.dataset.id);
    if (!ids.length) { banner('Tick at least one fix.', 'err'); return; }
    const res = await api('/api/fix-vpx109-ini', {ini_path: chk.ini_path, fix_ids: ids});
    banner(res.message || 'Updated.', 'ok'); await render();
  }));
  const save = el.querySelector('#st-save');
  if (save) save.addEventListener('click', () => guard(async () => { const r = await api('/api/save-ini-to-pref', {paths:{vpx109_root:S.paths.vpx109_root, vpx109_pref_path:S.paths.vpx109_pref_path}}); banner('Saved ' + r.saved_to, 'ok'); await render(); }));
}

BODY.popper = async (s, el, x) => {
  const saved = (S.settings || {}).popper_mode, pmode = saved === 'auto' ? 'auto' : 'manual';
  const box = (mode, title, hint, body) => `<div class="opt pm-box ${pmode === mode ? 'sel' : ''}" data-mode="${mode}">
      <label><input type="radio" name="pm" value="${mode}" ${pmode === mode ? 'checked' : ''}> <strong>${title}</strong><span class="muted small"> ${hint}</span></label>
      <div class="pm-body" ${pmode === mode ? '' : 'hidden'}>${body}</div></div>`;
  const pcheck = S.paths.source_popper_db && !s.skip ? await api('/api/guide/popper-check', {}).catch(() => null) : null;
  const added = !!(pcheck && pcheck.found) || !!s.manual_done;
  el.innerHTML = `<div class="decision"><h3>Add 10.9 Emulator${added ? ' <span class="stchip st-done" style="vertical-align:middle">Done</span>' : ''}
      ${added ? '<button type="button" id="pp-unlock" class="btn-outline small-btn" style="margin-left:8px;vertical-align:middle" title="Show the options again, to add or update the emulator once more">\u{1F512} Unlock to redo</button>' : ''}</h3>
    <p class="warn" style="margin:0 0 8px">Do not run Scan for new games on the 10.9 emulator. The wizard moves the tables to it below (Set Tables to launch with 10.9), with their media, playlists and play counts. A scan would add every table a second time.</p>
    <div class="opts" id="pp-opts" ${added ? 'hidden' : ''}>
      ${box('manual', 'Manual', 'show me the values, I type them into Popper',
        `<div class="row"><button id="pp-show" class="primary">Show</button><label><input type="checkbox" id="pp-manual-done" ${s.manual_done ? 'checked' : ''}> I added the emulator by hand</label></div><div id="pp-manual-out"></div>`)}
      ${box('auto', 'Automatic', 'back up PUPDatabase.db and add or update one row',
        `<div class="row"><label><input type="checkbox" id="pp-confirm" disabled> I reviewed the before/after</label><button id="pp-apply" class="primary" disabled>Back up and write</button></div><div id="pp-auto-out"></div>`)}
    </div></div>`;
  el.insertAdjacentHTML('afterbegin', '<div id="pp-keys"></div>');  // Update Popper Install, first
  x.below.innerHTML = '<div id="pp-check"></div><div id="pp-move"></div><div id="pp-add"></div>';
  x.title = 'Advanced';
  x.skipped = !!s.skip;
  x.adv.innerHTML = `<div class="row"><button id="pp-back-all">Move every table back to 10.8</button>
      <span class="muted small">Puts each moved table back on the 10.8 emulator with its old file name, and the playlists back as they were. A backup is made first.</span></div>
    <div class="row"><button id="pp-hide">Hide the old 10.8 emulator in Popper</button>
      <span class="muted small">Only when no table launches from it any more. Backs up the database first; sets the emulator to hidden, nothing is deleted.</span></div>
    <div class="row"><input type="text" id="pp-restore" placeholder="Backup file to restore (in the _vpx109_db_backups folder next to PUPDatabase.db)"><button id="pp-restore-go">Restore Popper database</button></div>
    <div class="muted small">Restoring needs Popper closed; the file it replaces is kept.</div>`;
  const unlock = el.querySelector('#pp-unlock');
  if (unlock) unlock.addEventListener('click', () => guard(async () => {
    const o = el.querySelector('#pp-opts'), open = o.hidden;
    o.hidden = !open; unlock.textContent = open ? '\u{1F513} Lock' : '\u{1F512} Unlock to redo';
    if (open && mode() === 'auto') await loadPlan();
  }));
  const mode = () => el.querySelector('input[name=pm]:checked').value;
  const loadPlan = async () => {
    const out = el.querySelector('#pp-auto-out'), c = el.querySelector('#pp-confirm'), a = el.querySelector('#pp-apply');
    popperPlan = await api('/api/guide/popper-plan', {});
    c.checked = false; a.disabled = true; c.disabled = !popperPlan.can_auto;
    out.innerHTML = `<pre>${esc(popperPlan.text)}</pre>` + (popperPlan.can_auto ? '' : '<p class="warn">Not automatic here; use the manual values.</p>');
  };
  el.querySelectorAll('input[name=pm]').forEach(r => r.addEventListener('change', () => guard(async () => {
    await api('/api/guide/setting', {key:'popper_mode', value:mode()});
    S.settings = Object.assign(S.settings || {}, {popper_mode: mode()});
    el.querySelectorAll('.pm-box').forEach(b => { const on = b.dataset.mode === mode(); b.classList.toggle('sel', on); b.querySelector('.pm-body').hidden = !on; });
    if (mode() === 'auto') await loadPlan();
  })));
  el.querySelector('#pp-show').addEventListener('click', () => guard(async () => {
    const r = await api('/api/guide/popper-manual', {});
    el.querySelector('#pp-manual-out').innerHTML = '<p>In Popper: Setup &rarr; Emulators &rarr; add:</p><table><tbody>' + Object.entries(r.values).map(([k, v]) => `<tr><td>${esc(k)}</td><td><code>${esc(v)}</code></td></tr>`).join('') + '</tbody></table><p class="muted small">Name it exactly <strong>Visual Pinball X 10.9</strong>, then tick <em>I added the emulator by hand</em> and move the tables to it below. Do not run <em>Scan for new games</em> on it: that adds every table a second time.</p>';
  }));
  el.querySelector('#pp-confirm').addEventListener('change', e => { el.querySelector('#pp-apply').disabled = !e.target.checked; });
  el.querySelector('#pp-apply').addEventListener('click', () => guard(async () => {
    const r = await api('/api/guide/popper-apply', {confirm:true, digest:popperPlan.digest}); banner(r.message, 'ok'); await render();
  }));
  el.querySelector('#pp-manual-done').addEventListener('change', e => guard(async () => { await api('/api/guide/tick', {key:'popper_manual', value:e.target.checked}); await render(); }));
  if (saved && S.paths.source_popper_db && !s.skip && !added) {  // show what the saved choice shows (reading only)
    if (pmode === 'auto') await loadPlan().catch(() => {}); else el.querySelector('#pp-show').click();
  }
  x.adv.querySelector('#pp-hide').addEventListener('click', () => guard(async () => {
    if (!confirm('Hide the 10.8 Visual Pinball emulator in Popper? Popper must be closed. A backup is made first.')) return;
    const r = await api('/api/guide/popper-hide-old', {confirm:true}); banner('Hidden: ' + r.hidden.join(', ') + '. Backup: ' + r.backup, 'ok');
  }));
  if (S.paths.source_popper_db && !s.skip) {
    drawPopperCheck(x.below.querySelector('#pp-check'), pcheck || await api('/api/guide/popper-check', {}));
    await drawMove(x.below.querySelector('#pp-move'), el.querySelector('#pp-keys'), x.adv);
    await drawAdd(x.below.querySelector('#pp-add'));
  }
  x.adv.querySelector('#pp-restore-go').addEventListener('click', () => guard(async () => {
    const f = x.adv.querySelector('#pp-restore').value.trim();
    if (!f || !confirm('Put this backup back as PUPDatabase.db?')) return;
    const r = await api('/api/guide/popper-restore', {file:f}); banner('Restored. The file it replaced is kept as ' + r.kept, 'ok'); await render();
  }));
};
function remainingBox(s) {
  const rem = s.remaining || [], lo = s.left_out || [];
  if (!rem.length && !lo.length) return '';
  return sectHtml('notmig', 'Not migrated yet', `${rem.length} table${rem.length === 1 ? '' : 's'}${lo.length ? `, ${lo.length} left out` : ''}`, `
    ${rem.length ? `<table class="issues"><thead><tr><th>Table</th><th>Why</th><th></th></tr></thead><tbody>${rem.map(r => `<tr><td><strong>${esc(r.stem)}</strong></td><td>${esc(r.why)}</td>
      <td><button type="button" class="small-btn leaveout" data-s="${esc(r.stem)}" title="Do not migrate this table; the step can then be Done">Leave out</button></td></tr>`).join('')}</tbody></table>` : '<p class="small ok">Every wanted table is in 10.9.</p>'}
    ${lo.length ? `<p class="small muted">Left out by hand: ${lo.map(x => `${esc(x)} <a href="#" class="putback" data-s="${esc(x)}">put back</a>`).join(', ')}</p>` : ''}`, rem.length ? 'border-color:var(--warn)' : '');
}
function bindRemaining(root) {
  root.querySelectorAll('.leaveout').forEach(b => b.addEventListener('click', () => guard(async () => { await api('/api/guide/leave-out', {stem: b.dataset.s, value: true}); await render(); })));
  root.querySelectorAll('.putback').forEach(a => a.addEventListener('click', e => { e.preventDefault(); guard(async () => { await api('/api/guide/leave-out', {stem: a.dataset.s, value: false}); await render(); }); }));
}
BODY.migrate = async (s, el, x) => {
  const remote = S.where !== 'cabinet';
  if (s.scanned) DMD_LAST = await api('/api/guide/dmd-report', {}).catch(() => DMD_LAST);  // fresh: a migration may have fixed some
  else DMD_LAST = null;
  // FullDMD media to set up in the Health Check: PuP packs on the DMD screen, and MediaLoop for the other tables
  let fdm = null;
  if (s.scanned) {
    const [pd, ml] = await Promise.all([api('/api/guide/pupdmd-review', {}).catch(() => null), api('/api/guide/medialoop-review', {}).catch(() => null)]);
    const nPup = pd && pd.ok ? (pd.fix || []).length : 0;
    const mlOn = !!(ml && ml.plugin && ml.plugin.installed);
    const nMl = ml && ml.ok ? (ml.fix || []).filter(x => x.media).length + (mlOn ? 0 : (ml.good || []).filter(x => x.media).length) : 0;
    if (nPup + nMl) fdm = {pup: nPup, ml: nMl, mlOn};
  }
  const fdmN = fdm ? fdm.pup + fdm.ml : 0, dmdN = DMD_LAST ? (DMD_LAST.to_migrate || []).length : 0;
  el.innerHTML = `<div id="mig-top"></div><div id="mig-adv"></div><div id="mig-type"></div>
    <div class="small">Tables go to <code>${esc(S.paths.dest_tables || '(choose the layout in step 3)')}</code>.</div>
    ${remote ? '<div class="notice">Remote or backup run: use <strong>Copy</strong>, then copy the finished Tables folder onto the vPin.</div>' : ''}
    ${remainingBox(s)}
    <div id="mig-refresh"></div>
    ${dmdN ? sectHtml('dmdagain', 'DMD positions to migrate again', `${dmdN} table${dmdN === 1 ? '' : 's'}`, `<p class="small" style="margin:0"><strong>${dmdN} table(s) should be migrated again for their 10.8 DMD position</strong> (step 6, DMD positions from dmddevice.ini). Use <strong>Prepare</strong> there, or switch on Update existing 10.9 .ini / .nix files below, Scan again and tick: ${esc(DMD_LAST.to_migrate.slice(0, 6).join(', '))}${dmdN > 6 ? ' and ' + (dmdN - 6) + ' more' : ''}.</p>`, 'border-color:var(--warn)') : ''}
    ${fdm ? sectHtml('fdmedia', 'FullDMD media to set up', `${fdmN} table${fdmN === 1 ? '' : 's'}`, `<p class="small" style="margin:0"><strong>${fdmN} migrated table${fdmN === 1 ? ' has' : 's have'} FullDMD media to set up</strong>, so the FullDMD video or image shows under the DMD as in 10.8:
      ${[fdm.pup ? `${fdm.pup} with a PuP pack` : '', fdm.ml ? `${fdm.ml} with Popper FullDMD media and no PuP pack (through MediaLoop${fdm.mlOn ? '' : ', which the Health Check installs'})` : ''].filter(Boolean).join('; ')}.
      <a href="#" id="mig-fdm">Set them up in the Health Check</a> (step ${stepNo('settings')}, DMD &amp; FullDMD).</p>`, 'border-color:var(--warn)') : ''}
    ${(s.notes || []).length ? sectHtml('found108', 'Found in the 10.8 Tables folder', `${s.notes.length} thing${s.notes.length === 1 ? '' : 's'} found`, `
      <table class="issues"><thead><tr><th>What was found</th><th>What it could cause</th><th>What to do</th></tr></thead><tbody>
      ${s.notes.map(n => `<tr><td><strong>${esc(n.issue)}</strong>${n.items && n.items.length ? `<details><summary class="small">Show ${n.items.length}${n.more ? '+' : ''}</summary><ul class="files">${n.items.map(i => `<li><code>${esc(i)}</code></li>`).join('')}${n.more ? `<li class="muted">and ${n.more} more</li>` : ''}</ul></details>` : ''}</td>
        <td>${esc(n.risk)}</td><td>${esc(n.fix)}</td></tr>`).join('')}</tbody></table>`) : ''}`;
  x.below.innerHTML = '';
  bindRemaining(el);
  bindSects(el);
  if (s.scanned) drawRefresh(el.querySelector('#mig-refresh'), await api('/api/guide/refresh-review', {}).catch(() => null));
  const fl = el.querySelector('#mig-fdm');
  if (fl) fl.addEventListener('click', e => { e.preventDefault(); guard(async () => { await gotoStep('settings'); const t = document.getElementById('st-pupdmd'); if (t) t.scrollIntoView({behavior: 'smooth'}); }); });
  x.title = 'Details';
  x.adv.innerHTML = `<p>After a scan, each table row shows:</p><ul>
      <li><span class="stchip st-changed">USER ACTION NEEDED</span> something to do or check by hand (download a file, check a setting in VPX 10.9, replace a table).</li>
      <li><span class="stchip st-done">FIXED BY APP</span> something the wizard handles during the migration: nothing to do.</li>
      <li><strong>Table info</strong>: information only.</li>
      <li><strong>Missing</strong>: files the table needs but the wizard could not find. A missing backglass is only listed when the table also has no PuP pack (most tables have one or the other).</li></ul>
    <p class="small muted">Hover over a line to see the full note. The checklist of what to do after migrating is in step 8.</p>`;
  await drawMigrate(s, el, x);
};

/* ---------- table checklist ---------- */
BODY.test = async (s, el, x) => {
  const res = await api('/api/guide/tables');
  TABLES = res.tables;
  el.innerHTML = `<div class="small muted" style="margin-bottom:6px">Start tables with ${startExe()}, or from Popper, so VPX uses the settings the Health Check fixed.</div><label class="small"><input type="checkbox" id="aud-after" ${(S.settings || {}).audit_after ? 'checked' : ''}> Audit new tables automatically after a migration</label>`;
  x.below.innerHTML = '<div id="post-chk"></div><div id="tbl-ctl"></div><div id="aud-report"></div><div id="tbl"></div>';
  drawPostChecklist(x.below.querySelector('#post-chk'), await api('/api/guide/post-checklist', {}));
  x.advAfter = x.below.querySelector('#post-chk');
  x.adv.innerHTML = `<p><strong>Audit</strong> runs VPX 10.9's own check (<code>-Audit</code>) on a table without playing it: script, sound and settings problems show up early. ROM, backglass, PuP, DOF and display problems still need a real play. Close VPX and Popper first, and try one table before <em>Audit all tables</em>. An audit that runs longer than two minutes is stopped and shown as Timed out.</p><p>The wizard sorts what VPX reports: <strong>to check</strong> (may break or misbehave: script errors, sounds that can't be played, a table that loaded empty), <strong>may stutter</strong> (very fast timers, <code>Execute</code> in the script, 4 GiB or more of GPU memory) and <strong>notes</strong> that are safe to ignore on a vPin (stereo table sounds, storage formats, desktop and VR only). VPX's own error and warning counts include those notes.</p>`;
  el.querySelector('#aud-after').addEventListener('change', e => guard(async () => { await api('/api/guide/setting', {key:'audit_after', value:e.target.checked}); }));
  drawChecklist(x.below);
  if (SHOW_REPORT) { SHOW_REPORT = false; await showAuditReport(x.below.querySelector('#aud-report')); }
};
function drawPostChecklist(el, r) {
  const items = (r && r.items) || [];
  if (!items.length) { el.innerHTML = r && !r.scanned ? '<p class="muted small">The after-migration checklist appears here after the tables are scanned in step 5.</p>' : ''; return; }
  const done = items.filter(i => i.done).length;
  el.innerHTML = `<div class="decision"><h3>After migrating: check these (${done} of ${items.length} done)</h3>
    <p class="small muted" style="margin-top:0">From the last scan. Installing, the settings and PinUP Popper are steps 4, 6 and 7, so they are not repeated here.</p>
    ${items.map(i => `<label class="opt"><input type="checkbox" class="postchk" data-id="${esc(i.id)}" ${i.done ? 'checked' : ''}> <span>${i.html}</span></label>`).join('')}</div>`;
  el.querySelectorAll('.postchk').forEach(c => c.addEventListener('change', () => guard(async () => drawPostChecklist(el, await api('/api/guide/post-tick', {id: c.dataset.id, value: c.checked})))));
}
function auditText(a) {
  if (!a) return 'Not audited';
  if (a.status === 'timeout') return 'Timed out';
  if (a.status === 'failed') return 'Failed';
  if (a.problem === undefined) return !a.errors && !a.warnings ? 'Clean' : `${a.errors} error(s) \u00b7 ${a.warnings} warning(s)`;
  const parts = [];
  if (a.problem) parts.push(`${a.problem} to check`);
  if (a.stutter) parts.push(`${a.stutter} may stutter`);
  if (!parts.length) return a.info ? `Clean (${a.info} note${a.info === 1 ? '' : 's'})` : 'Clean';
  return parts.join(' \u00b7 ');
}
function auditKey(a) {
  if (!a) return 'notaudited';
  if (a.status === 'timeout') return 'timeout';
  if (a.status === 'failed') return 'failed';
  const bad = a.problem === undefined ? a.errors : a.problem, slow = a.problem === undefined ? a.warnings : a.stutter;
  return bad ? 'auderr' : (slow ? 'audwarn' : 'clean');
}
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
    ['auderr','Audit: to check',count(r => auditKey(r.audit) === 'auderr')], ['audwarn','Audit: may stutter',count(r => auditKey(r.audit) === 'audwarn')],
    ['clean','Clean',count(r => auditKey(r.audit) === 'clean')], ['notaudited','Not audited',count(r => auditKey(r.audit) === 'notaudited')], ['timeout','Timed out',count(r => auditKey(r.audit) === 'timeout')]];
  const probCounts = PROBLEMS.map(p => [p, TABLES.filter(r => r.problems.includes(p.id)).length]).filter(x => x[1] > 0);
  const failSummary = probCounts.length ? `Fail: ${count(r => r.result === 'fail')} \u00b7 ` + probCounts.map(([p, n]) => `<a href="#" class="pf" data-p="${p.id}">${esc(p.label)} ${n}</a>`).join(' \u00b7 ') : '';
  root.querySelector('#tbl-ctl').innerHTML = `
    <div class="row"><input type="text" id="tbl-search" placeholder="Search table name or note" value="${esc(filter.text)}" style="flex:0 1 280px">
      <select id="tbl-sort"><option value="name">Sort by name</option><option value="played">Sort by last played</option><option value="result">Sort by result</option></select>
      <button id="aud-all" class="primary">Audit all tables</button><button id="aud-cancel" style="display:none">Cancel</button>
      <a href="/api/guide/audit-report-view" target="_blank" rel="noopener" title="Every table's findings grouped by cause (what to check first, what may stutter, what is safe to ignore), in a new tab with a Download button"><button type="button" class="btn-green">View Audit</button></a>
      <a href="/api/guide/audit-report.html" download title="The audit report as an HTML file"><button type="button" class="btn-outline">Download audit report</button></a>
      <a href="/api/guide/audit-logs.zip" download title="Every audit log plus a summary in one ZIP, ready to upload to an AI for analysis"><button type="button" class="btn-outline">Download audit logs (ZIP)</button></a>
      <a href="/api/guide/export.csv" download="table-checklist.csv"><button type="button" class="btn-outline">Export CSV</button></a></div>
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
  root.querySelector('#aud-all').addEventListener('click', () => guard(async () => { await api('/api/guide/audit-run', {stems:null}); watchJob(async () => { SHOW_REPORT = true; await render(); }); }));
  root.querySelector('#aud-cancel').addEventListener('click', () => api('/api/guide/job-cancel', {}));
  drawRows(root);
}
let SHOW_REPORT = false;  // open the report once after "Audit all tables" finishes
async function showAuditReport(box) {
  const r = await api('/api/guide/audit-report');
  if (!r.counts.audited) { box.innerHTML = '<div class="decision"><p class="muted" style="margin:0">No audits yet: audit some tables first.</p></div>'; return; }
  box.innerHTML = `<div class="decision audrep"><div class="row" style="justify-content:flex-end;margin:0"><a href="/api/guide/audit-report-view" target="_blank" rel="noopener"><button type="button" class="btn-green">Open in a new tab</button></a><a href="/api/guide/audit-report.html" download><button type="button" class="btn-outline">Download report</button></a><button type="button" id="aud-rep-close">Close</button></div>${r.html}</div>`;
  box.querySelector('#aud-rep-close').addEventListener('click', () => { box.innerHTML = ''; });
  box.scrollIntoView({block:'start', behavior:'smooth'});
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
    tr.querySelectorAll('.pf-btn').forEach(b => b.addEventListener('click', () => guard(async () => { await save({result:b.dataset.r}); drawChecklist(document.getElementById('below')); })));
    tr.querySelectorAll('.pchk').forEach(c => c.addEventListener('change', () => guard(async () => {
      const ids = Array.from(tr.querySelectorAll('.pchk:checked')).map(x => x.dataset.id);
      const keep = (row().problems || []).filter(p => !PROBLEMS.some(q => q.id === p)); // unknown ids stay
      await save({problems: ids.concat(keep)}); drawChecklist(document.getElementById('below'));
    })));
    const note = tr.querySelector('.note');
    note.addEventListener('blur', () => { if (note.value !== row().note) guard(async () => { await save({note: note.value}); }); });
    tr.querySelector('.aud-one').addEventListener('click', () => guard(async () => { await api('/api/guide/audit-run', {stems:[stem]}); watchJob(async () => { await render(); }); }));
  });
}

/* ---------- remove check ---------- */
BODY.remove = async (s, el, x) => {
  el.innerHTML = `<div class="row"><button id="rm-run" class="primary">Run the check</button><span class="muted small">Read-only: nothing is moved or deleted.</span></div>`;
  x.below.innerHTML = '<div id="rm-out"></div>';
  x.advAfter = el.querySelector('.row');
  x.adv.innerHTML = `<p>The check says whether deleting the 10.8 folder would lose or break anything; deleting it is done by hand. Tip: rename the folder first (for example <em>Visual Pinball (old)</em>), play for a while, then delete it. Renaming it back undoes it.</p>`;
  el.querySelector('#rm-run').addEventListener('click', () => guard(async () => { await api('/api/guide/removal-check', {}); watchJob(async () => { removalResult = await api('/api/guide/removal-result'); await render(); }); }));
  if (!removalResult) removalResult = await api('/api/guide/removal-result').catch(() => null);
  if (removalResult && removalResult.verdict) drawRemoval(x.below.querySelector('#rm-out'), removalResult);
};
function drawRemoval(el, r) {
  const sec = (title, n, inner, open) => `<details ${open ? 'open' : ''}><summary><strong>${esc(title)}</strong> <span class="muted">(${n})</span></summary>${inner}</details>`;
  const ACT = {'goto-popper': 'Open the PinUP Popper step', 'ini-fix-folders': 'Fix them now'};
  const fixText = t => esc(t).replace(/ (\d)\. /g, '<br>$1. ').replace(/^1\. /, '1. ');
  const finds = (list, why = true) => list.map(f => `<div class="small finding"><code>${esc(f.where)}</code>: ${esc(f.detail)}${f.fix && why ? `<div class="muted">${fixText(f.fix)}</div>` : ''}${f.action && ACT[f.action] && f.action !== 'ini-fix-folders' ? `<div class="row tight"><button type="button" class="btn-green rm-act" data-a="${esc(f.action)}">${ACT[f.action]}</button></div>` : ''}</div>`).join('');
  const minor = r.minor || [];
  const minorHtml = minor.length ? `<p class="small" style="margin-top:4px">VPX's list of recently opened tables (its File menu) still names tables in 10.8. Nothing loads it, so deleting 10.8 breaks nothing; fixing it points each entry at the migrated table and drops the rest.</p>
    <div class="row tight"><button type="button" class="btn-green rm-act" data-a="ini-fix-folders">Fix them now</button><span class="small muted">The same as Fix the folders in the Health Check. A backup of VPinballX.ini is made first. Close VPX first.</span></div>${finds(minor, false)}` : '';
  el.innerHTML = `<h3 class="${r.safe ? 'ok' : 'warn'}">Safe to delete 10.8? ${esc(r.verdict)}</h3>
    <div class="small">Checked: ${r.scope.map(x => `<code>${esc(x)}</code>`).join(' ')}</div>
    <ul><li>Linked (deleting loses nothing): ${r.linked.files} files, ${fmt(r.linked.bytes)}</li><li>Copied: ${r.copied.files} files, ${fmt(r.copied.bytes)}</li><li>Only in 10.8: ${r.only.files} files, ${fmt(r.only.bytes)}</li><li>Space freed: about ${fmt(r.freed_bytes)}</li></ul>
    ${r.safe_to_delete.length ? `<p>Safe to delete (only these): ${r.safe_to_delete.map(x => `<code>${esc(x)}</code>`).join(' ')}</p>` : ''}
    ${sec('Fix before deleting', r.pointers.length, finds(r.pointers) || '<p class="muted">Nothing points into 10.8.</p>', r.pointers.length > 0)}
    ${minor.length ? sec('Breaks nothing, but points into 10.8', minor.length, minorHtml, false) : ''}
    ${sec('Do not delete with 10.8', r.must_keep.length, finds(r.must_keep) || '<p class="muted">None.</p>', r.must_keep.length > 0)}
    ${sec('Tables not migrated', r.unmigrated_tables.length, '<div class="small">' + r.unmigrated_tables.map(esc).join('<br>') + '</div>', r.unmigrated_tables.length > 0)}
    ${sec('Only in 10.8 (deleted with the folder)', r.only_groups.length, `<input type="text" id="rm-filter" placeholder="Filter by folder" style="max-width:300px"><div id="rm-groups">${groupsHtml(r.only_groups, '')}</div>`, r.verdict === 'not yet' ? false : true)}`;
  const f = el.querySelector('#rm-filter');
  if (f) f.addEventListener('input', () => el.querySelector('#rm-groups').innerHTML = groupsHtml(r.only_groups, f.value.toLowerCase()));
  el.querySelectorAll('.rm-act').forEach(b => b.addEventListener('click', () => guard(async () => {
    let res;
    if (b.dataset.a === 'goto-popper') { gotoStep('popper'); return; } else {
      res = await api('/api/guide/ini-fix-folders', {});
      banner((res.message || 'Done.') + ' Run the check again to update this list.', 'ok');
    }
    b.disabled = true;
  })));
}
function groupsHtml(groups, q) {
  return groups.filter(g => !q || g.folder.toLowerCase().includes(q)).map(g => `<div class="small"><code>${esc(g.folder)}</code>: ${g.files} files, ${fmt(g.bytes)} <span class="muted">e.g. ${esc(g.examples.slice(0, 3).join(', '))}</span></div>`).join('') || '<div class="muted small">Nothing matches.</div>';
}

/* ---------- jobs ---------- */
function watchJob(done) {
  const bar = document.getElementById('jobbar'), msg = document.getElementById('jobmsg'), prog = document.getElementById('jobprog');
  bar.style.display = 'flex';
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
document.getElementById('btn-recheck-all').addEventListener('click', () => guard(async () => { await render(); const n = attentionCount(); statusBanner('Re-checked', n, n === 1 ? 'section' : 'sections'); }));
document.getElementById('btn-self-update').addEventListener('click', () => guard(async () => {
  const b = document.getElementById('banner');
  b.className = 'ok'; b.textContent = 'Checking GitHub for a newer VPX Migration Wizard...';
  const r = await api('/api/guide/self-check', {});
  if (r.status === 'error') { banner(r.text, 'err'); return; }
  if (r.status !== 'newer') {
    b.className = r.status === 'current' ? 'ok' : 'warn';
    b.innerHTML = `${esc(r.text)} <a href="${esc(r.release_page || r.page)}" target="_blank" rel="noopener">Releases</a>`;
    return;
  }
  b.className = 'ok';
  const canInstall = !r.install_blocker;
  b.innerHTML = `<strong>Version ${esc(r.latest)} is available</strong> (installed: ${esc(r.current)}). ${esc(r.asset)}, ${fmt(r.size)}.
    ${canInstall ? '<button id="upd-inst" class="primary small-btn" title="Downloads it, checks it, backs up the files it replaces, then the wizard closes, updates itself and starts again">Download, install &amp; restart</button> ' : ''}<button id="upd-dl" class="${canInstall ? 'btn-outline' : 'primary'} small-btn">Download only</button> <a href="${esc(r.release_page)}" target="_blank" rel="noopener">What's new</a>
    ${canInstall ? '' : `<div class="small" style="margin-top:4px">${esc(r.install_blocker)}</div>`}`;
  const start = install => guard(async () => {
    if (install && !confirm(`Install VPX Migration Wizard ${r.latest} now?\n\nThe wizard downloads it, backs up the files it replaces (in _previous), closes, updates itself and starts again. This page reloads by itself. Progress, settings and tables are kept.\n\nWait for any scan or migration to finish first.`)) return;
    await api('/api/guide/self-download', {install});
    watchJob(async j => {
      const res = j.result || {};
      const bb = document.getElementById('banner');
      if (install && res.ready) {
        const ir = await api('/api/guide/self-install', {});
        selfRestartWait(ir.version, res.app_dir);
        return;
      }
      bb.className = 'ok';
      bb.innerHTML = `Downloaded <code>${esc(res.path)}</code> (checked against GitHub). To update: click Stop server, unzip it over this wizard folder <code>${esc(res.app_dir)}</code> (that keeps <code>migrate_vpx109.ini</code>), and start the wizard again. Progress and tables are kept; they are not in the wizard's folder.`;
    });
  });
  const bi = document.getElementById('upd-inst'); if (bi) bi.addEventListener('click', () => start(true));
  document.getElementById('upd-dl').addEventListener('click', () => start(false));
}));
// After Install & restart: wait for this wizard to stop, then for the new one to answer on the same port, then reload
function selfRestartWait(version, appDir) {
  WATCH_OFF = true;
  const bb = document.getElementById('banner');
  bb.className = 'ok';
  bb.innerHTML = `<span class="spin" style="display:inline-block;vertical-align:middle;margin-right:8px"></span><strong>Installing VPX Migration Wizard ${esc(version || '')}.</strong> The wizard closes, updates itself and starts again; this page reloads by itself. Leave it open.`;
  window.scrollTo({top: 0, behavior: 'smooth'});
  document.querySelectorAll('button').forEach(x => { x.disabled = true; });
  const t0 = Date.now();
  let wentDown = false;
  const ping = async () => {
    let up = false;
    try { const res = await fetch('/api/guide/state', {cache: 'no-store'}); up = res.ok; } catch (e) { up = false; }
    if (!up) wentDown = true;
    if (up && (wentDown || Date.now() - t0 > 30000)) { location.reload(); return; }
    if (Date.now() - t0 > 180000) {
      bb.className = 'err';
      bb.innerHTML = `The wizard did not come back within 3 minutes. Start it again with <code>run_wizard.bat</code> in <code>${esc(appDir || '')}</code>; what happened is in <code>vpxwiz-update.log</code> there. The old version is in <code>_previous</code>.`;
      return;
    }
    setTimeout(ping, 1500);
  };
  setTimeout(ping, 1500);
}
document.getElementById('btn-quit').addEventListener('click', async () => {
  if (!confirm("Stop the wizard web server? Progress is saved.")) return;
  WATCH_OFF = true;
  try { await api('/api/shutdown', {}); document.body.innerHTML = '<p style="padding:24px">The wizard has stopped. This tab can be closed.</p>'; } catch (e) { banner(e.message, 'err'); }
});
// The wizard stopped (its window was closed, the PC slept, it crashed): say so, and reload once it answers again
let WATCH_OFF = false, DOWN_N = 0;
setInterval(async () => {
  if (WATCH_OFF) return;
  let up = false;
  try { up = (await fetch('/api/job', {cache: 'no-store'})).ok; } catch (e) { up = false; }
  if (up) { if (DOWN_N >= 2) location.reload(); DOWN_N = 0; return; }
  DOWN_N++;
  if (DOWN_N !== 2) return;
  clearInterval(jobTimer);
  const jb = document.getElementById('jobbar'); if (jb) jb.style.display = 'none';
  const b = document.getElementById('banner');
  if (b) { b.className = 'err'; b.innerHTML = '<strong>The wizard has stopped.</strong> Its program was closed, the PC slept, or it stopped on an error. Start it again with <code>run_wizard.bat</code>: this page reconnects and reloads by itself. Nothing in progress was lost; a scan starts again.'; }
  document.querySelectorAll('#panel button, #wiz-top button').forEach(x => { x.disabled = true; });
  window.scrollTo({top: 0, behavior: 'smooth'});
}, 5000);
guard(render);
</script>
</body>
</html>
"""


# The scan options as the wizard shows them: exceptions (unticked = migrate everything the 10.9 way) and
# extras (off unless wanted).  (original checkbox id, inverted?, label, what it does)
OPTION_GROUPS = {
    "exceptions": [
        ("opt-copy_media", True, "Skip Popper media",
         "Each table's Popper pictures and videos are also put in the table's own medias folder, so both Popper and VPX 10.9's own frontend have them. Popper's files in PinUPSystem\\POPMedia always stay where they are (also with Move). With Hardlink this takes no space; with Copy it is a second copy. Tick to leave them out."),
        ("opt-skip_menu_media", False, "Skip Popper Menu media",
         "Leaves out the pictures for Popper's own menu screen (only Popper's menu uses them)."),
        ("opt-include_tests", True, "Skip tables Popper hides",
         "Popper's emulator setting IgnoreFileScan lists tables Popper does not show (often only for now: being worked on, testing). They are migrated too unless this is ticked."),
        ("opt-split_parents", True, "Skip parent ROM zips",
         "A clone ROM needs its parent ROM zip to run (for example tz_92 for tz_94ch); both are copied. Tick only if all ROMs are merged sets."),
        ("opt-migrate_dmd_positions", True, "Skip DMD positions from 10.8",
         "DMD positions and on/off settings for single tables in DmdDevice.ini are copied into the table's 10.9 settings, so the DMD shows where it did in 10.8. Tick to set them again in VPX 10.9 instead."),
        ("opt-empty_vpreg", False, "Start high scores and table saves fresh",
         "Gives each table a new, empty save file instead of its part of 10.8's shared VPReg.stg."),
    ],
    "extras": [
        ("opt-recursive", False, "Also scan subfolders",
         "Also finds .vpx files in subfolders of the Tables folder. Tick if the 10.8 tables already sit in their own folders; subfolders usually only hold DMD or asset files (the table at the top lists them)."),
        ("opt-verify_all_copies", False, "Check every copied file (slower)",
         "Compares every copied file by SHA-256. Files that change during play are always checked. Worth it when copying to another drive, a USB disk or over the network."),
        ("opt-generate_nix", False, "Make Nixie DMD layouts (.nix)",
         "Builds FullDMD background layouts from Popper's in-game DMD media. Videos need ffmpeg."),
        ("opt-force_dmd_ini", False, "Update DMD settings in tables already in 10.9",
         "When migrating again: also adds the DMD settings to .ini and .nix files that already exist in 10.9, without touching their other settings."),
    ],
}


def render_guide_html(csrf_token: str) -> str:
    import vpx109_autostop

    import vpx109_version

    groups = {g: [[i[4:], inv, label, what] for i, inv, label, what in rows] for g, rows in OPTION_GROUPS.items()}
    page = (PAGE.replace("__CSRF__", json.dumps(csrf_token)[1:-1]).replace("__VERSION__", "v" + vpx109_version.VERSION)
            .replace("__OPTGROUPS__", json.dumps(groups)).replace("__LOGO__", LOGO_PNG_B64))
    return vpx109_autostop.with_heartbeat(page)
