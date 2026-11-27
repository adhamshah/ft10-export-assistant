"""
FT-10 Export Assistant - Vercel app (Flask).

Serves the frontend (Option C design: landing, overview, and the three modules)
and forwards module requests to the Hugging Face ZeroGPU Space.

Environment variables (set in Vercel > Project > Settings > Environment Variables):
  SPACE_URL  optional, defaults to https://adham-shah-ft10-export-assistant.hf.space
  HF_TOKEN   optional, only needed if the Space is private
"""
import json
import os
import re

import requests
from flask import Flask, Response, jsonify, request

app = Flask(__name__)

SPACE_URL = os.environ.get("SPACE_URL", "https://adham-shah-ft10-export-assistant.hf.space").rstrip("/")
HF_TOKEN = os.environ.get("HF_TOKEN")
ALLOWED = {"match_descriptions": 2, "audit_bundle": 1, "lookup_rule": 1}  # endpoint -> number of inputs
MAX_LEN = 2000


def call_space(name, data):
    """Call a named Gradio endpoint on the Space and return its output list."""
    headers = {"Content-Type": "application/json"}
    if HF_TOKEN:
        headers["Authorization"] = f"Bearer {HF_TOKEN}"
    last_error = "Could not reach the FT-10 backend."
    for prefix in ("/gradio_api", ""):  # Gradio 5 uses /gradio_api, Gradio 4 uses the root
        post = requests.post(f"{SPACE_URL}{prefix}/call/{name}", json={"data": data}, headers=headers, timeout=30)
        if post.status_code == 404:
            continue
        if not post.ok:
            last_error = f"Backend returned {post.status_code}. The Space may be starting up; try again in a minute."
            continue
        event_id = post.json()["event_id"]
        result = requests.get(f"{SPACE_URL}{prefix}/call/{name}/{event_id}", headers=headers, timeout=55)
        events = re.findall(r"event: (\w+)\s*\ndata: (.*)", result.text)
        if not events:
            last_error = "Empty response from the backend."
            continue
        kind, payload = events[-1]
        if kind == "error":
            detail = ""
            try:
                parsed = json.loads(payload)
                detail = parsed if isinstance(parsed, str) else json.dumps(parsed)
            except Exception:  # noqa: BLE001
                detail = payload
            detail = "" if detail in ("", "null", "None") else f" Details: {detail[:300]}"
            raise RuntimeError(
                "The Space returned an error (check the Space logs, and that the GPU quota is not used up)." + detail
            )
        return json.loads(payload)
    raise RuntimeError(last_error)


@app.post("/api/<name>")
def api(name):
    if name not in ALLOWED:
        return jsonify({"error": "Unknown endpoint."}), 404
    body = request.get_json(silent=True) or {}
    data = body.get("data")
    if (
        not isinstance(data, list)
        or len(data) != ALLOWED[name]
        or not all(isinstance(x, str) and 0 < len(x) <= MAX_LEN for x in data)
    ):
        return jsonify({"error": "Invalid input."}), 400
    try:
        return jsonify({"data": call_space(name, data)})
    except requests.Timeout:
        return jsonify({"error": "The backend took too long to respond. Please try again."}), 504
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 502


@app.get("/")
def index():
    return Response(HTML, mimetype="text/html")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FT-10 Export Assistant</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{--teal:#134E4A;--sand:#F6F3EC;--sand2:#E7E2D6;--slate:#475569;--bg:#F4F6F9;--em:#047857;--emBg:#D1FAE5;--emT:#065F46;--cr:#B91C1C;--crBg:#FEE2E2;--crT:#991B1B;--amBg:#FEF3C7;--amT:#92400E;color-scheme:light}
*{box-sizing:border-box}
body{margin:0;background:var(--sand);color:#1C2B2A;font-family:Inter,system-ui,sans-serif}
a{color:inherit;text-decoration:none}
h1,h2,h3{margin:0;font-family:'Space Grotesk',Inter,sans-serif;color:var(--teal)}
button{font:inherit;cursor:pointer}
.wrap{max-width:1160px;margin:0 auto;padding:24px}
.row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
.seg{display:flex;gap:4px;background:var(--sand2);border-radius:999px;padding:4px;flex-wrap:wrap}
.seg a{padding:11px 18px;border-radius:999px;font-size:14px;font-weight:600;color:var(--slate)}
.seg a.on{background:var(--teal);color:#fff}
.page{display:none}.page.on{display:block}
.page>h1{font-size:34px;margin:36px 0 24px}
.card{background:#fff;border-radius:16px;padding:24px}
.btn{min-height:48px;padding:0 24px;border-radius:10px;border:0;background:var(--teal);color:#fff;font-weight:600;font-size:15px;display:inline-flex;align-items:center}
.btn:disabled{opacity:.6;cursor:wait}
.btn.ghost{background:transparent;color:var(--teal);border:1px solid var(--teal)}
.chip{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid #D6D0C2;background:#fff;color:var(--teal);font-weight:500;font-size:14px}
.pill{display:inline-block;font-weight:700;font-size:13px;padding:6px 14px;border-radius:999px}
.ok{background:var(--emBg);color:var(--emT)}.bad{background:var(--crBg);color:var(--crT)}.warn{background:var(--amBg);color:var(--amT)}
.tag{background:var(--cr);color:#fff;font-size:13px;font-weight:600;padding:6px 12px;border-radius:999px}
label.l{font-weight:600;font-size:14px}
textarea,input[type=text],select{width:100%;font:inherit;font-size:15px;border:1px solid #D6D0C2;border-radius:10px;padding:12px;background:#fff;color:#1C2B2A}
select,input[type=text]{min-height:48px;padding:0 12px}
textarea{height:130px;margin-top:10px;resize:vertical;font-size:14px}
.status{font-size:14px;color:var(--slate)}
.err{background:var(--crBg);color:var(--crT);border-radius:10px;padding:12px 14px;font-size:14px}
.bar{height:10px;border-radius:999px;background:var(--sand2)}.bar i{display:block;height:10px;border-radius:999px}
.cols{display:flex;gap:24px;flex-wrap:wrap;align-items:flex-start}
.ck{display:flex;align-items:center;gap:12px;padding:12px 0;border-top:1px solid var(--sand2);font-size:15px}
.ck .s{margin-left:auto;font-size:13px}
.doc{font-size:14px;padding:10px 12px;background:var(--bg);border-radius:8px;margin-top:8px}
.grid{display:grid;gap:20px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.hero h1{font-size:48px;line-height:1.1}
.n{color:var(--em);font-weight:700;font-size:13px}
.tr{display:grid;grid-template-columns:80px 1.3fr 130px 1.4fr;gap:12px;padding:14px 0;border-top:1px solid var(--sand2);font-size:14px;align-items:center;min-width:560px}
</style>
</head>
<body>
<div class="wrap">
<div class="row" style="justify-content:space-between;gap:16px"><a href="#home"><b style="font-family:'Space Grotesk',Inter,sans-serif;font-size:24px;color:var(--teal)">FT-10</b></a>
<nav class="seg" id="seg"><a href="#home">Home</a><a href="#overview">Overview</a><a href="#matcher">Matcher</a><a href="#auditor">Auditor</a><a href="#lookup">Lookup</a></nav></div>

<!-- LANDING -->
<section class="page hero" id="home">
<div class="row" style="gap:40px;margin:48px 0;align-items:center">
<div style="flex:1 1 480px"><div style="color:var(--em);font-size:14px;font-weight:600;margin-bottom:16px">For seafood and date exporters in Gwadar and Balochistan</div>
<h1>Catch document errors before the border does</h1>
<p style="color:var(--slate);font-size:17px;line-height:1.55;margin:20px 0 28px">FT-10 audits your export paperwork and checks the rules for Pakistan, UAE, Saudi Arabia, China and the UK.</p>
<div class="row"><a href="#auditor" class="btn">Try the auditor</a><a href="#matcher" class="btn ghost">Compare descriptions</a></div></div>
<div class="card" style="flex:1 1 340px"><div class="row" style="margin-bottom:8px"><span class="pill ok" style="background:var(--em);color:#fff;font-size:16px;padding:8px 18px">ACCEPTED</span><span style="font-size:13px;color:var(--slate)">Illustration</span></div>
<div class="ck"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#047857" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg><span>Quantity</span><span class="s" style="color:var(--slate)">Passed</span></div>
<div class="ck"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#047857" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg><span>HS code</span><span class="s" style="color:var(--slate)">Passed</span></div>
<div class="ck"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#047857" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg><span>Consignee</span><span class="s" style="color:var(--slate)">Passed</span></div></div>
</div>
<h2 style="font-size:24px;margin-bottom:20px">Three checks, one workspace</h2>
<div class="grid">
<div class="card"><div class="n">MODULE 1</div><h3 style="margin:8px 0;font-size:20px">Description Matcher</h3><p style="margin:0 0 16px;font-size:14px;line-height:1.5;color:var(--slate)">Compare Invoice and Bill of Lading wording and get a Match or Mismatch verdict with confidence.</p><a href="#matcher" style="color:var(--teal);font-weight:600;font-size:14px">Open module</a></div>
<div class="card"><div class="n">MODULE 2</div><h3 style="margin:8px 0;font-size:20px">Shipment Auditor</h3><p style="margin:0 0 16px;font-size:14px;line-height:1.5;color:var(--slate)">Cross-check Invoice, Bill of Lading and Health Certificate. See ACCEPTED or REJECTED with itemized flags.</p><a href="#auditor" style="color:var(--teal);font-weight:600;font-size:14px">Open module</a></div>
<div class="card"><div class="n">MODULE 3</div><h3 style="margin:8px 0;font-size:20px">Regulatory Lookup</h3><p style="margin:0 0 16px;font-size:14px;line-height:1.5;color:var(--slate)">Ask a compliance question and get a cited rule, or a clear NOT_IN_SOURCES warning.</p><a href="#lookup" style="color:var(--teal);font-weight:600;font-size:14px">Open module</a></div>
</div>
<div class="row" style="gap:10px;margin-top:28px"><span style="font-size:14px;color:var(--slate);margin-right:8px">Rules covered:</span><span class="pill" style="background:var(--sand2);color:#1C2B2A;font-weight:500">Pakistan</span><span class="pill" style="background:var(--sand2);color:#1C2B2A;font-weight:500">UAE</span><span class="pill" style="background:var(--sand2);color:#1C2B2A;font-weight:500">Saudi Arabia</span><span class="pill" style="background:var(--sand2);color:#1C2B2A;font-weight:500">China</span><span class="pill" style="background:var(--sand2);color:#1C2B2A;font-weight:500">UK</span></div>
</section>

<!-- OVERVIEW -->
<section class="page" id="overview"><h1>Overview</h1>
<div class="grid" style="margin-bottom:24px"><div class="card"><div style="font-size:13px;color:var(--slate)">Audited</div><div id="sA" style="font-size:34px;font-weight:700;color:var(--teal)">0</div></div><div class="card"><div style="font-size:13px;color:var(--slate)">Cleared</div><div id="sC" style="font-size:34px;font-weight:700;color:var(--em)">0</div></div><div class="card"><div style="font-size:13px;color:var(--slate)">Flagged</div><div id="sF" style="font-size:34px;font-weight:700;color:var(--cr)">0</div></div></div>
<div class="card" style="overflow-x:auto"><div class="row" style="justify-content:space-between"><b>Recent shipments</b><a href="#auditor" class="btn" style="min-height:44px">New audit</a></div><div id="hist" style="margin-top:10px"></div><div style="font-size:12px;color:var(--slate);margin-top:10px">Audits you ran on this device.</div></div>
</section>

<!-- MATCHER -->
<section class="page" id="matcher"><h1>Match product descriptions</h1>
<div class="row" style="margin-bottom:16px"><span style="font-size:13px;color:var(--slate)">Quick fill:</span><button class="chip" data-m="0">Matching pair</button><button class="chip" data-m="1">Mismatch pair</button><button class="chip" data-m="2">Dates sample</button></div>
<div class="grid"><div class="card"><label class="l" for="da">Commercial Invoice description</label><textarea id="da"></textarea></div><div class="card"><label class="l" for="db">Bill of Lading description</label><textarea id="db"></textarea></div></div>
<div class="row" style="margin:20px 0"><button class="btn" id="bm">Compare</button><span class="status" id="sm" aria-live="polite"></span></div><div id="rm"></div>
</section>

<!-- AUDITOR -->
<section class="page" id="auditor"><h1>Audit a shipment</h1>
<div class="cols"><div class="card" style="flex:1 1 320px;display:flex;flex-direction:column;gap:16px"><label class="l" for="sid">Shipment bundle</label><select id="sid"></select>
<div style="font-size:14px;line-height:1.7"><b>Documents checked</b><div>Commercial Invoice</div><div>Bill of Lading</div><div>Health Certificate</div></div>
<button class="btn" id="ba" style="justify-content:center">Run audit</button><button class="chip" id="bs">Load sample</button><span class="status" id="sa" aria-live="polite"></span></div>
<div class="card" style="flex:2 1 460px" id="ra"><span style="color:var(--slate);font-size:14px">Choose a bundle and run the audit to see the result.</span></div></div>
</section>

<!-- LOOKUP -->
<section class="page" id="lookup"><h1>Look up a regulation</h1>
<div class="card" style="display:flex;flex-direction:column;gap:14px"><label class="l" for="q">Ask a compliance question</label>
<div class="row"><input type="text" id="q" style="flex:1;min-width:260px;width:auto" value="Is a health certificate required for exporting seafood?"><button class="btn" id="bl">Search rules</button></div>
<div class="row"><span style="font-size:13px;color:var(--slate)">Try:</span><button class="chip" data-q="What documents are required to export fish from Pakistan?">Fish export documents</button><button class="chip" data-q="What are the labelling requirements for dates imported into Saudi Arabia?">Dates to Saudi Arabia</button><button class="chip" data-q="What are the import rules for chilled seafood in the UAE?">Seafood to the UAE</button></div><span class="status" id="sl" aria-live="polite"></span></div>
<div id="rl" style="margin-top:20px"></div>
</section>
</div>

<script>
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const WAKE = "Running on the GPU. The first request can take up to a minute…";
const errBox = e => `<div class="err" role="alert">${esc(e.message || e)}</div>`;

async function callApi(name, data) {
  const res = await fetch("/api/" + name, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({data})});
  let j = {}; try { j = await res.json(); } catch {}
  if (!res.ok) throw new Error(j.error || ("Request failed (" + res.status + ")."));
  return j.data;
}
function findObj(out, test) {
  for (const item of out || []) {
    let v = item;
    if (typeof v === "string") { try { v = JSON.parse(v); } catch { continue; } }
    if (v && typeof v === "object" && test(v)) return v;
  }
  return null;
}
async function run(btn, statusEl, fn) {
  btn.disabled = true; statusEl.textContent = WAKE;
  try { await fn(); return null; } catch (e) { return e; }
  finally { btn.disabled = false; statusEl.textContent = ""; }
}

/* Matcher */
const PRESETS = [
 ["Frozen pomfret fillets, 10 kg cartons, grade A, product of Pakistan","Frozen fish, pomfret, packed in cartons, Pakistan origin"],
 ["Frozen pomfret fillets, 10 kg cartons","Frozen tuna loins, 20 kg cartons"],
 ["Medjool dates, 5 kg carton, grade A","Medjool dates packed in 5 kg cartons"]];
document.querySelectorAll("[data-m]").forEach(b => b.onclick = () => { const p = PRESETS[b.dataset.m]; $("da").value = p[0]; $("db").value = p[1]; });
$("da").value = PRESETS[0][0]; $("db").value = PRESETS[0][1];
$("bm").onclick = async () => {
  const a = $("da").value.trim(), b = $("db").value.trim();
  if (!a || !b) { $("rm").innerHTML = errBox("Enter both descriptions."); return; }
  const e = await run($("bm"), $("sm"), async () => {
    const r = findObj(await callApi("match_descriptions", [a, b]), o => "match_probability" in o || "verdict" in o);
    if (!r) throw new Error("Unexpected response format from the backend.");
    const p = Number(r.match_probability), ok = /^MATCH/i.test(r.verdict || "") || p >= 0.5, pc = Math.round(p * 1000) / 10;
    $("rm").innerHTML = `<div class="card"><div class="row" style="gap:16px;margin-bottom:16px"><span class="pill ${ok?"ok":"bad"}" style="font-size:16px">${ok?"MATCH":"MISMATCH"}</span><span style="font-size:14px;color:var(--slate)">${esc(r.verdict)}</span></div>
    <div class="row" style="justify-content:space-between;font-size:14px;font-weight:600;margin-bottom:8px"><span>Match probability</span><span style="color:${ok?"var(--em)":"var(--cr)"}">${pc}%</span></div>
    <div class="bar" role="img" aria-label="Match probability ${pc} percent"><i style="width:${Math.max(0,Math.min(100,pc))}%;background:${ok?"var(--em)":"var(--cr)"}"></i></div>
    <div style="font-size:13px;color:var(--slate);margin-top:14px">roberta-base cross-encoder</div></div>`;
  });
  if (e) $("rm").innerHTML = errBox(e);
};

/* Auditor */
for (let i = 1; i <= 120; i++) { const o = document.createElement("option"); o.textContent = "S" + String(i).padStart(3, "0"); $("sid").appendChild(o); }
$("bs").onclick = () => { $("sid").selectedIndex = Math.floor(Math.random() * 120); };
const CHECKS = [["Product description","description_mismatch"],["Quantity","quantity_mismatch"],["Price math","value_mismatch"],["HS code","hs_code_mismatch"],["Dates","date_inconsistency"],["Consignee","consignee_mismatch"]];
const FLAGTXT = {quantity_mismatch:"Quantity mismatch",value_mismatch:"Price math mismatch",hs_code_mismatch:"HS code mismatch",date_inconsistency:"Date inconsistency",consignee_mismatch:"Consignee mismatch",description_mismatch:"Product description mismatch"};
const ico = (c, d) => `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
const tick = ico("#047857", "M5 12l5 5 9-10"), cross = ico("#B91C1C", "M6 6l12 12M18 6L6 18");
$("ba").onclick = async () => {
  const id = $("sid").value;
  const e = await run($("ba"), $("sa"), async () => {
    const r = findObj(await callApi("audit_bundle", [id]), o => "decision" in o || "error" in o);
    if (!r) throw new Error("Unexpected response format from the backend.");
    if (r.error) throw new Error(r.error);
    const flags = (r.flagged_discrepancies || []).filter(f => f !== "None");
    const accepted = /^ACCEPTED/i.test(r.decision || "") && !flags.length;
    saveHist({id, accepted, flags, desc: r.invoice_desc || ""});
    const pc = r.min_description_match_prob == null ? null : Math.round(Number(r.min_description_match_prob) * 1000) / 10;
    $("ra").innerHTML = `<div class="row" style="gap:14px;margin-bottom:12px"><span class="pill ${accepted?"":"bad"}" style="${accepted?"background:var(--em);color:#fff;":""}font-size:18px;padding:8px 20px">${accepted?"ACCEPTED":"REJECTED"}</span><span style="color:var(--slate);font-size:14px">${esc(r.decision)} · ${esc(r.shipment_id || id)}</span>${pc==null?"":`<span style="margin-left:auto;font-size:14px">Min. description match <b style="color:${pc>=50?"var(--em)":"var(--cr)"}">${pc}%</b></span>`}</div>
    ${flags.length?`<div class="row" style="gap:8px;margin-bottom:8px">${flags.map(f=>`<span class="tag">${esc(FLAGTXT[f]||f)}</span>`).join("")}</div>`:""}
    ${CHECKS.map(([n,k])=>{const bad=flags.includes(k);return `<div class="ck">${bad?cross:tick}<span>${n}</span><span class="s" style="color:${bad?"var(--crT)":"var(--slate)"}">${bad?"Flagged":"Passed"}</span></div>`}).join("")}
    <div style="margin-top:16px;font-size:13px;color:var(--slate)">Descriptions compared</div>
    <div class="doc"><b>Invoice:</b> ${esc(r.invoice_desc)}</div><div class="doc"><b>Bill of Lading:</b> ${esc(r.bill_of_lading_desc)}</div><div class="doc"><b>Health Certificate:</b> ${esc(r.health_cert_desc)}</div>`;
  });
  if (e) $("ra").innerHTML = errBox(e);
};

/* Lookup */
document.querySelectorAll("[data-q]").forEach(b => b.onclick = () => { $("q").value = b.dataset.q; });
$("q").addEventListener("keydown", ev => { if (ev.key === "Enter") $("bl").click(); });
$("bl").onclick = async () => {
  const q = $("q").value.trim();
  if (!q) { $("rl").innerHTML = errBox("Enter a question."); return; }
  const e = await run($("bl"), $("sl"), async () => {
    const r = findObj(await callApi("lookup_rule", [q]), o => "status" in o);
    if (!r) throw new Error("Unexpected response format from the backend.");
    const c = r.confidence == null ? null : Math.round(Math.max(0, Math.min(1, Number(r.confidence))) * 1000) / 10;
    const conf = c == null ? "" : `<div style="font-size:13px;color:var(--slate)">Retrieval confidence: <b>${c}%</b></div>`;
    $("rl").innerHTML = r.status === "ANSWERED"
      ? `<div class="card" style="display:flex;flex-direction:column;gap:14px"><span class="pill ok" style="align-self:flex-start">VERIFIED RULE</span><p style="margin:0;font-size:15px;line-height:1.55">${esc(r.rule_text)}</p><div style="background:var(--bg);border-radius:10px;padding:14px;font-size:14px;display:flex;flex-direction:column;gap:6px"><div><span style="color:var(--slate)">Rule ID</span> <b style="color:var(--teal)">${esc(r.rule_id)}</b></div><div><span style="color:var(--slate)">Clause</span> ${esc(r.clause_ref)}</div></div>${conf}</div>`
      : `<div class="card" style="display:flex;flex-direction:column;gap:14px"><span class="pill warn" style="align-self:flex-start">NOT_IN_SOURCES</span><p style="margin:0;font-size:15px;line-height:1.55">${esc(r.citation || "No verified rule in FT-10 covers this query.")}</p><div class="warn" style="border-radius:10px;padding:14px;font-size:14px">FT-10 will not guess. Rephrase the question or confirm with the relevant authority before shipping.</div>${conf}</div>`;
  });
  if (e) $("rl").innerHTML = errBox(e);
};

/* Overview history (this device only) */
function loadHist() { try { return JSON.parse(localStorage.getItem("ft10_hist") || "[]"); } catch { return []; } }
function saveHist(item) { try { localStorage.setItem("ft10_hist", JSON.stringify([item, ...loadHist().filter(h => h.id !== item.id)].slice(0, 30))); } catch {} }
function renderOverview() {
  const h = loadHist();
  $("sA").textContent = h.length; $("sC").textContent = h.filter(x => x.accepted).length; $("sF").textContent = h.filter(x => !x.accepted).length;
  $("hist").innerHTML = h.length
    ? `<div class="tr" style="font-size:12px;color:var(--slate);border:0;padding:6px 0"><span>Bundle</span><span>Invoice description</span><span>Status</span><span>Issues</span></div>` + h.slice(0, 8).map(x => `<div class="tr"><b>${esc(x.id)}</b><span>${esc(x.desc)}</span><span class="pill ${x.accepted?"ok":"bad"}" style="justify-self:start;font-size:12px;padding:4px 10px">${x.accepted?"CLEARED":"REJECTED"}</span><span style="color:var(--slate)">${x.flags.length ? esc(x.flags.map(f => FLAGTXT[f] || f).join(", ")) : "None"}</span></div>`).join("")
    : `<div style="font-size:14px;color:var(--slate);padding:14px 0">No audits yet. Run one from the Shipment Auditor.</div>`;
}

/* Router */
const PAGES = ["home", "overview", "matcher", "auditor", "lookup"];
function route() {
  let h = (location.hash || "#home").slice(1); if (!PAGES.includes(h)) h = "home";
  PAGES.forEach(p => $(p).classList.toggle("on", p === h));
  document.querySelectorAll("#seg a").forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + h));
  if (h === "overview") renderOverview();
  window.scrollTo(0, 0);
}
addEventListener("hashchange", route); route();
</script>
</body>
</html>"""


if __name__ == "__main__":
    app.run(debug=True)
