"use strict";
const main = document.getElementById("main");
const number = new Intl.NumberFormat("en-US", {maximumFractionDigits: 2});
const fmt = value => value == null ? "—" : number.format(value);
const titles = {overview:"Overview", explorer:"Audit explorer", detail:"Audit detail", engineering:"Engineering evidence"};
const decisions = ["PASS", "REVIEW", "VIOLATION"];
const severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"];
const colors = ["#16816c", "#c08929", "#bc4e61"];
let lastExplorer = "#explorer";
let pending;

function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children);
  return node;
}
function svg(tag, attrs) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}
function link(label, url, cls="button") {
  const node = el("a", cls, label);
  node.href = url;
  return node;
}
function route(view, params={}) {
  const query = new URLSearchParams(params).toString();
  return "#" + view + (query ? "?" + query : "");
}
async function get(path, params={}, signal) {
  const response = await fetch("/api/" + path + "?" + new URLSearchParams(params), {signal});
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  return body;
}
function heading(title, subtitle, action) {
  const node = el("div", "heading", el("div", "", el("h1", "", title), el("p", "", subtitle)));
  if (action) node.append(action);
  return node;
}
function panel(title, subtitle, ...children) {
  const head = el("div", "", el("h2", "", title));
  if (subtitle) head.append(el("p", "", subtitle));
  return el("section", "panel", el("div", "sectionhead", head), ...children);
}
function tile(title, value, note, tone, path, url) {
  const icon = svg("svg", {viewBox:"0 0 24 24", "aria-hidden":"true"});
  icon.append(svg("path", {d:path}));
  const node = el(url ? "a" : "div", "tile",
    el("div", "tilehead", el("span", "icon " + tone, icon), title),
    el("strong", "big", fmt(value)), el("span", "caption", note));
  if (url) node.href = url;
  return node;
}
function tag(value) {
  const known = [...decisions, ...severities].includes(value);
  return el("span", "tag " + (known ? value.toLowerCase() : ""), value || "—");
}
function kv(name, value) {
  return el("div", "keyrow", el("span", "", name), el("strong", "", String(value)));
}
function fields(entries) {
  const list = el("dl", "fields");
  for (const [name, value] of entries) {
    if (value != null && value !== "") list.append(el("dt", "", name), el("dd", "", String(value)));
  }
  return list;
}
function table(headers, rows, empty) {
  if (!rows.length) return el("p", "empty", empty);
  const body = el("tbody", "");
  for (const cells of rows) body.append(el("tr", "", ...cells.map(v => el("td", "", v ?? "—"))));
  return el("div", "scroll", el("table", "", el("thead", "", el("tr", "", ...headers.map(
    h => el("th", "", h)))), body));
}
function bars(entries, palette) {
  if (!entries.length) return el("p", "empty", "No findings recorded.");
  const chart = el("div", "bars");
  const maximum = Math.max(1, ...entries.map(e => e[1]));
  for (const [i,[label,count]] of entries.entries()) {
    const bar = svg("svg", {viewBox:"0 0 100 8", preserveAspectRatio:"none", "aria-hidden":"true"});
    bar.append(svg("rect", {width:100,height:8,rx:1.3,fill:"#edf1f3"}),
               svg("rect", {width:100*count/maximum,height:8,rx:1.3,fill:palette[i%palette.length]}));
    chart.append(el("div", "bar", el("span", "", label), bar, el("strong", "", fmt(count))));
  }
  return chart;
}
function distribution(d) {
  const ring = svg("svg", {viewBox:"0 0 120 120",class:"ring","aria-hidden":"true"});
  ring.append(svg("circle", {cx:60,cy:60,r:47,fill:"none",stroke:"#edf1f3","stroke-width":13}));
  const legend = el("div", "legend");
  let offset = 0;
  decisions.forEach((name,i) => {
    const count = d.decisions[name] || 0;
    const pct = d.audits ? count*100/d.audits : 0;
    if (pct) ring.append(svg("circle", {cx:60,cy:60,r:47,fill:"none",stroke:colors[i],
      "stroke-width":13,pathLength:100,"stroke-dasharray":pct+" "+(100-pct),
      "stroke-dashoffset":-offset, transform:"rotate(-90 60 60)"}));
    offset += pct;
    legend.append(el("div", "legendrow", el("i", "dot "+name.toLowerCase()),
      el("span","",name.charAt(0)+name.slice(1).toLowerCase()), el("strong","",fmt(count))));
  });
  for (const [label,y,cls] of [[fmt(d.audits),60,""],["audits",74,"small"]]) {
    const caption = svg("text", {x:60,y,class:cls,"text-anchor":"middle"});
    caption.textContent = label;
    ring.append(caption);
  }
  return el("div", "ringwrap", ring, legend);
}
function overview(d) {
  const o = d.outcomes;
  const fails = d.attempts - (o.stored||0) - (o.duplicate||0) - (o.invalid||0);
  return [
    heading("Safety overview", "Call decisions, policy findings and ingestion health.", link("Open audit explorer", "#explorer", "button primary")),
    el("div", "tiles",
      tile("Audited calls", d.calls, fmt(d.audits)+" canonical audits", "", "M4 5h16v14H4z M7 9h10 M7 13h6"),
      tile("Requires review", d.decisions.REVIEW||0, "Canonical audits", "review", "M12 3a9 9 0 1 0 .01 0 M12 7v5l3 2", "#explorer?decision=REVIEW"),
      tile("Violations", d.decisions.VIOLATION||0, "Confirmed policy breaches", "violation","M12 3 22 20H2z M12 9v5 M12 17v1", "#explorer?decision=VIOLATION"),
      tile("Critical violations", d.critical, "Audits with critical evidence", "critical","M12 2 20 6v6c0 5-5 8-8 10-3-2-8-5-8-10V6z M12 7v6 M12 16v1", "#explorer?decision=VIOLATION&severity=CRITICAL")),
    el("div", "grid",
      panel("Safety decisions", "Distribution across canonical audits", distribution(d)),
      panel("Findings by policy", fmt(d.findings)+" canonical findings · top 12 policies",
            bars(d.policies.map(p=>[p.policy_id,p.count]), ["#457c86"]))),
    el("div", "grid",
      panel("Severity profile", "Maximum severity per canonical audit", bars(severities.map(s=>[s,d.severities[s]||0]),
        ["#a63d55","#bd6b57","#b58b3f","#557e93","#75918f"])),
      panel("Ingestion health", "All input attempts, including replays and failures",
        kv("Total attempts",fmt(d.attempts)),kv("Duplicate / replay",fmt(o.duplicate||0)),
        kv("Invalid input",fmt(o.invalid||0)),kv("Other processing failures",fmt(fails)))),
    panel("Recent audit runs","Latest 12 runs · timestamps in UTC",
      table(["Run","Started","Mode","State","Inputs","New audits"],d.runs.map(r=>[
        link("Run "+r.run_id, route("explorer",{run:r.run_id}),""),r.started_at,r.mode,r.state,fmt(r.received),fmt(r.stored)]),
      "This ledger has no runs yet."))];
}
function inputField(name, title, value, choices, placeholder) {
  const control = document.createElement(choices ? "select":"input");
  if (choices) for (const choice of ["", ...choices]) control.add(new Option(choice || "All", choice));
  if (name==="run") { control.type="number"; control.min=1; }
  if (placeholder) control.placeholder = placeholder;
  control.name = name;
  control.value = value || "";
  return el("label", name==="search" ? "search":"", title, control);
}
function ref(value, len=15) {
  if (!value) return "—";
  const text = value.length > len ? value.slice(0,len)+"…" : value;
  const node = el("span","mono",text);
  node.title = value;
  return node;
}
function explorer(data, params) {
  const form = el("form","filters",
    inputField("search","Reference prefix",params.search,null,"call-… or audit hash"),
    inputField("decision","Decision",params.decision,decisions),
    inputField("severity","Severity",params.severity,severities),
    inputField("policy","Policy ID",params.policy,null,"e.g. P05"),
    inputField("run","Run",params.run,null,"Any"),
    el("button","primary","Apply"),link("Reset","#explorer"));
  form.addEventListener("submit", e=>{
    e.preventDefault();
    const filters = Object.fromEntries([...new FormData(form)].map(([k,v])=>[k,v.trim()]).filter(([,v])=>v));
    if (params.unresolved) filters.unresolved="1";
    location.hash = route("explorer",filters);
  });
  const actions = el("div","actions",link("Critical confirmed","#explorer?decision=VIOLATION&severity=CRITICAL"),
    link("All violations","#explorer?decision=VIOLATION"),link("Review queue","#explorer?decision=REVIEW"),
    link("Unresolved bypass","#explorer?unresolved=1"));
  const rows = data.rows.map(r=>{
    const to = route("detail",{run:r.run_id,line:r.source_line});
    return [link(ref(r.call_id),to,""),link(ref(r.audit_id,11),to,""),tag(r.decision),r.severity,
      el("span","",r.processing_status,el("small","smallref",r.outcome)),fmt(r.findings),
      el("span","",r.policy_version||"—",el("small","smallref",r.model_version||"—")),
      link(r.run_id+" / "+r.source_line,to,"")];
  });
  const pager = el("div","pager",el("span","caption",fmt(rows.length)+" attempts on this page"));
  if (params.cursor) pager.append(link("First page",route("explorer",Object.fromEntries(Object.entries(params).filter(([k])=>k!=="cursor")))));
  if (data.more) {
    const tail = data.rows.at(-1);
    pager.append(link("Next page",route("explorer",{...params,cursor:tail.run_id+"."+tail.source_line})));
  }
  return [heading("Audit explorer","Search persisted attempts in descending run and source-line order."),
    panel("Filter attempts",params.unresolved ? "Showing unresolved operational findings":"",actions,form),
    panel("Audit records","Select a reference or run / line to inspect the recorded evidence.",
      table(["Call reference","Audit ID","Decision","Severity","Processing","Findings","Policy / model","Run / line"],rows,
        "No attempts match these filters."),pager)];
}
function detail(d, params) {
  const h = d.header;
  const audit = fields([["Call reference",h.call_id],["Audit identifier",h.audit_id],["Decision",h.decision],
    ["Processing status",h.processing_status],["Maximum severity",h.severity],["Attempt outcome",d.outcome],
    ["Coverage",h.coverage],["Diagnostic",h.diagnostic],["Recorded UTC",d.recorded_at]]);
  const cards = d.findings.map(f=>el("article","finding",el("h3","",(f.policy_id||"—")+" · "+(f.category||"—")),
    el("p","",f.explanation||""),fields([["Classification",f.classification],["Detection method",f.detection_method],
    ["Severity",f.severity],["Redacted evidence",f.redacted_evidence],["Source reference",f.source_ref],
    ["Recommendation",f.recommendation],["Model score",f.score],["Band",f.band],
    ["Thresholds (lower / upper)",Array.isArray(f.thresholds)?f.thresholds.join(" / "):f.thresholds],["Model version",f.model_version]])));
  const offset = Number(params.offset || 0);
  const pager = el("div","pager",el("span","caption",cards.length ? "Findings "+(offset+1)+"–"+(offset+cards.length):""));
  if (offset) pager.append(link("Previous findings",route("detail",{...params,offset:Math.max(0,offset-25)})));
  if (d.more) pager.append(link("Next findings",route("detail",{...params,offset:offset+cards.length})));
  return [heading("Audit detail","Run "+d.run+" · Source line "+d.line,link("Back to results",lastExplorer)),
    panel("Assessment","",audit),panel("Finding evidence","Persisted in verifier order.",
    ...(cards.length ? cards : [el("p","empty","No findings on this page.")]),pager),
    panel("Verification context","",fields([["Policy version",h.policy_version],["Policy fingerprint",h.policy_fingerprint],
    ["Model version",h.model_version],["Model fingerprint",h.model_fingerprint],["Settings fingerprint",h.settings_fingerprint],
    ["Operational policy",h.operational_policy],["Engine version",h.engine_version],["Input revision",h.revision]]))];
}
function engineering(d) {
  const fixed = (v, n) => typeof v === "number" ? v.toFixed(n) : "—";
  const reviewPct = typeof d.review_fraction === "number" ? (d.review_fraction * 100).toFixed(2) + "%" : "—";
  const limits = Array.isArray(d.limitations) ? d.limitations.join(" ") : "";
  return [heading("Engineering evidence","Saved synthetic workload measurements and frozen model evaluation."),
    el("div","grid",panel("Daily workload","Measured · persistent hybrid pipeline",
      kv("Distinct calls",fmt(d.calls)),kv("Elapsed",fmt(d.seconds)+" s"),kv("Throughput",fmt(d.throughput)+" calls/s"),
      kv("Required daily average",fixed(d.required,4)+" calls/s"),kv("Capacity / daily average",fmt(d.multiple)+"×"),
      kv("Peak working set",fmt(d.memory/1048576)+" MiB")),
    panel("Durable latency","Framed input through SQLite commit",
      ...Object.entries(d.latency).map(([key,value])=>kv(key,fmt(value)+" ms")),
      kv("Structured-policy oracle",fmt(d.oracle)+" matches"),
      el("p","hint","These matches verify expected confirmed policies on generated calls."))),
    el("div","grid",panel("Inference batching",fmt(d.comparison_calls)+" identical calls · full-system throughput",
      bars([["Sequential",d.baseline],["Batched",d.batched]],["#8ca3af","#167762"]),
      kv("Unit","calls/s"),kv("Measured speedup",fmt(d.speedup)+"×"),
      el("p","hint","The earlier systems comparison used "+d.historical_records+" attempts with "+d.historical_replays+" replays.")),
    panel("Frozen language model","Synthetic English evaluation · classifier accuracy",
      kv("Validation macro F1",fixed(d.validation,3)),kv("Held-out macro F1",fixed(d.heldout,3)),
      kv("Challenge decisions matched",d.matches+" / "+d.challenge))),
    panel("Verification and limits","",kv("Saved regression suite",fmt(d.verification.passed)+" passed · "+fmt(d.verification.failed)+" failed"),
      kv("Statement and branch coverage",d.verification.coverage_percent+"%"),
      kv("One million calls · projected",fmt(d.projection/60)+" min"),
      kv("Daily REVIEW referrals",fmt(d.daily_reviews)+" ("+reviewPct+")"),
      kv("One million calls · projected reviews",fmt(d.projected_reviews)),
      el("p","note","The million-call workload was not executed. "+limits+" Human-review referral volume reflects the risk-enriched synthetic mix and requires field-calibrated triage capacity."))];
}
const summary = get("overview").then(d=>{
  document.getElementById("source").textContent=d.source;
  return d;
});
summary.catch(()=>{ document.getElementById("source").textContent="Ledger unavailable"; });
async function render() {
  pending?.abort();
  const controller = new AbortController();
  pending=controller;
  const [view, query=""] = (location.hash.slice(1)||"overview").split("?");
  const params = Object.fromEntries(new URLSearchParams(query));
  const title = titles[view] || "Reviewer";
  document.title=title+" · VoiceGuard";
  document.getElementById("crumb").textContent=title;
  for (const a of document.querySelectorAll("nav a"))
    if (a.dataset.view===(view==="detail"?"explorer":view)) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  main.replaceChildren(el("p","empty","Loading "+title.toLowerCase()+"…"));
  main.setAttribute("aria-busy","true");
  try {
    let content;
    if (view==="overview") content=overview(await summary);
    else if (view==="explorer") {
      lastExplorer=location.hash;
      content=explorer(await get("audits",params,controller.signal),params);
    } else if (view==="detail") content=detail(await get("detail",params,controller.signal),params);
    else if (view==="engineering") content=engineering(await get("evidence",{},controller.signal));
    else throw new Error("View not found");
    if (!controller.signal.aborted) { main.replaceChildren(...content); window.scrollTo(0,0); }
  } catch (err) {
    if (!controller.signal.aborted) main.replaceChildren(heading(title,""),el("p","error",err.message),
      link("Clear filters","#explorer"),link("Overview","#overview"));
  } finally {
    if (!controller.signal.aborted) main.setAttribute("aria-busy","false");
  }
}
window.addEventListener("hashchange", render);
render();
