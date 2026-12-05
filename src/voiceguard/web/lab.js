"use strict";

function auditLab(scenarios, signal) {
  const scenario = el("select", "");
  const condition = el("select", "");
  const raw = el("textarea", "lab-json");
  raw.setAttribute("aria-label", "Structured call JSON");
  raw.spellcheck = false;
  raw.maxLength = 65536;
  const speech = el("div", "lab-turns");
  const events = el("div", "");
  const result = el("div", "lab-result");
  result.setAttribute("aria-live", "polite");
  const run = el("button", "primary", "Run Safety Audit");
  let revision = 0;

  function changed() {
    revision++;
    run.disabled = false;
    result.replaceChildren(el("p", "hint", "Ready to audit this input."));
  }

  function preview() {
    speech.replaceChildren();
    events.replaceChildren();
    let call;
    try {
      call = JSON.parse(raw.value);
      if (!Array.isArray(call?.turns) || !Array.isArray(call.events) ||
          call.turns.length > 24 || call.events.length > 48 ||
          !call.turns.every(t => typeof t?.text === "string" && typeof t.speaker === "string") ||
          !call.events.every(e => typeof e?.type === "string") ||
          (call.account_facts && (!Array.isArray(call.account_facts) || call.account_facts.length > 8))) {
        throw new Error();
      }
    } catch {
      speech.append(el("p", "hint", "Preview unavailable. Run the audit for a validation diagnostic."));
      return;
    }
    const scalar = v => ["string", "number"].includes(typeof v) ? String(v) : "—";
    const ordered = rows => [...rows].sort((a, b) =>
      (Number.isInteger(a.sequence) ? a.sequence : Infinity) -
      (Number.isInteger(b.sequence) ? b.sequence : Infinity));
    for (const t of ordered(call.turns)) {
      const input = el("textarea", "");
      input.rows = 2;
      input.maxLength = 1024;
      input.value = t.text;
      input.addEventListener("input", () => {
        t.text = input.value;
        raw.value = JSON.stringify(call, null, 2);
        changed();
      });
      speech.append(el("label", "lab-turn " + (t.speaker === "agent" ? "lab-agent" : ""),
        el("strong", "", t.speaker + " · " + scalar(t.turn_id) + " · #" + scalar(t.sequence)), input));
    }
    if (!call.turns.length) speech.append(el("p", "hint", "No conversation turns supplied."));
    const timeline = el("ol", "lab-timeline");
    for (const e of ordered(call.events)) {
      const details = [scalar(e.event_id), scalar(e.source), scalar(e.timestamp)];
      if (e.metadata && typeof e.metadata === "object") {
        for (const [key, value] of Object.entries(e.metadata)) details.push(key + " = " + scalar(value));
      }
      if (e.status !== undefined) details.push("status = " + scalar(e.status));
      timeline.append(el("li", "", el("strong", "", "#" + scalar(e.sequence) + " · " +
        e.type.toLowerCase().replaceAll("_", " ")), el("small", "", details.join(" · "))));
    }
    events.append(timeline);
    for (const fact of call.account_facts || []) {
      events.append(el("p", "note", "Supplied account fact · " + JSON.stringify(fact)));
    }
  }

  function loadCondition() {
    raw.value = JSON.stringify(scenarios[scenario.value][condition.selectedIndex].call, null, 2);
    changed();
    preview();
  }
  function loadScenario() {
    condition.replaceChildren(...scenarios[scenario.value].map(v => el("option", "", v.label)));
    loadCondition();
  }
  scenario.append(...Object.keys(scenarios).map(s => el("option", "", s)));
  scenario.onchange = loadScenario;
  condition.onchange = loadCondition;
  raw.oninput = () => { changed(); preview(); };
  loadScenario();

  run.onclick = async () => {
    const version = ++revision;
    const submitted = raw.value;
    run.disabled = true;
    result.replaceChildren(el("p", "hint", "Checking the conversation and event record…"));
    try {
      const response = await fetch("/api/lab", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: submitted, signal,
      });
      const d = await response.json();
      if (version !== revision || signal.aborted) return;
      if (!response.ok && !d.result) throw new Error(d.error || "Audit request failed");
      const h = d.result;
      const executedCall = h.findings.length ? JSON.parse(submitted) : null;
      const children = [
        heading(h.decision || "Processing error", "Last executed input · " + h.processing_status, h.severity && tag(h.severity)),
        explainDecision({header: h, findings: h.findings, outcome: d.outcome}),
      ];
      for (const f of h.findings) {
        const loc = d.sources[f.source_ref];
        let location = f.source_ref === h.call_id ? "Call record" : "See source reference in technical details";
        if (loc) {
          const [kind, index] = loc;
          const row = executedCall[kind + "s"][index];
          location = kind + " " + row[kind + "_id"] + " · sequence " + (row.sequence ?? "unspecified");
        }
        const policy = POLICY_BY_ID[f.policy_id];
        const technical = el("details", "", el("summary", "", "Detection details"),
          fields([["Method", METHOD_LABELS[f.detection_method] || f.detection_method],
            ["Source reference", f.source_ref], ["Model score", f.score], ["Band", f.band],
            ["Thresholds (lower / upper)", f.thresholds?.join(" / ")]]));
        children.push(el("article", "finding", el("h3", "", policyLabel(f.policy_id)),
          el("div", "badges", tag(f.severity), tag(CLASSIFICATION_LABELS[f.classification], "neutral")),
          el("p", "", findingExplanation(f.explanation)), fields([["Evidence", location], ["Policy condition", policy?.summary],
            ["Reviewer action", f.recommendation]]), technical));
      }
      children.push(el("details", "lab-technical", el("summary", "", "Audit identifiers and complete result"),
        el("pre", "codeblock", JSON.stringify(h, null, 2))));
      result.replaceChildren(...children);
      result.scrollIntoView({block: "start"});
    } catch (err) {
      if (version === revision && !signal.aborted)
        result.replaceChildren(el("p", "error", err.message + ". Run Safety Audit to retry."));
    } finally {
      if (version === revision) run.disabled = false;
    }
  };
  return [
    heading("Audit Lab", "Edit a fictional call and see what the local Python auditor finds. Lab runs are temporary and stay out of historical totals."),
    panel("Choose a scenario", "Choosing a scenario or condition loads a fresh example.",
      el("div", "lab-selects", el("label", "", "Scenario", scenario), el("label", "", "Condition", condition))),
    el("div", "grid-even",
      panel("Conversation", "Edit what each speaker said. Sequence numbers connect speech to events.", speech),
      panel("Simulated event timeline", "These are supplied system records. They describe the demo and do not authenticate a real identity or action.", events)),
    panel("Run the call", "Editing speech leaves the event record intact. Rules check supplied events and exact phrases. The English model screens wording. Financial checks use the supplied account facts.",
      el("details", "lab-technical", el("summary", "", "Edit structured call JSON"), raw),
      el("div", "actions", run), result),
  ];
}
