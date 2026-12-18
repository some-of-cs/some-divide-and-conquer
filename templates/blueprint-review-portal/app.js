/* Zero-AI Static Blueprint Review Portal (SDAC v2.1.0)
 * Consumes deterministically compiled `blueprint-bundle.json`.
 * Supports Guided 6-Stage Review Roadmap, Independent AI Review Gate,
 * Approve & Merge Up, and Reject & Patch Injection.
 */

const state = {
  bundle: null,
  items: [],
  selectedIndex: 0,
  activeTab: "diff",
  orderMode: "bottom-up",
  decisions: [],
  autonomy: { L5: "human", L4: "human", L3: "human", L2: "human", L1: "human" },
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function riskClass(score) {
  if (score >= 70) return "badge-risk-high";
  if (score >= 40) return "badge-risk-med";
  return "badge-risk-low";
}

function getOrderedItems() {
  if (!state.bundle) return [];
  const raw = [...(state.bundle.roadmap || [])];
  if (state.orderMode === "top-down") {
    return raw.sort((a, b) => (a.stage - b.stage) || (a.tier_rank - b.tier_rank) || (b.risk_score - a.risk_score));
  }
  if (state.orderMode === "tests-first") {
    return raw.sort((a, b) => {
      const aTest = a.stage === 4 ? -1 : a.stage;
      const bTest = b.stage === 4 ? -1 : b.stage;
      return (aTest - bTest) || (b.risk_score - a.risk_score);
    });
  }
  return raw;
}

function renderProgress() {
  const total = state.items.length;
  const doneIds = new Set(state.decisions.map((d) => d.node_id));
  const reviewed = state.items.filter((i) => doneIds.has(i.node_id)).length;
  const remMin = state.items
    .filter((i) => !doneIds.has(i.node_id))
    .reduce((acc, i) => acc + (i.estimated_minutes || 0), 0);
  document.getElementById("progress-pill").textContent =
    `Reviewed ${reviewed}/${total} · ~${Math.round(remMin)} min left`;
}

function renderAutonomy() {
  const grid = document.getElementById("autonomy-grid");
  grid.innerHTML = ["L5", "L4", "L3", "L2", "L1"]
    .map(
      (tier) => `
      <div class="autonomy-item">
        <strong>${tier}</strong>
        <select data-tier="${tier}">
          <option value="human" ${state.autonomy[tier] === "human" ? "selected" : ""}>Human-Gated</option>
          <option value="auto" ${state.autonomy[tier] === "auto" ? "selected" : ""}>Auto-Promote (if green)</option>
        </select>
      </div>`
    )
    .join("");
  grid.querySelectorAll("select").forEach((sel) => {
    sel.addEventListener("change", (e) => {
      state.autonomy[e.target.dataset.tier] = e.target.value;
    });
  });
}

function renderRoadmap() {
  const container = document.getElementById("roadmap-list");
  state.items = getOrderedItems();
  const decisionMap = new Map(state.decisions.map((d) => [d.node_id, d.action]));

  let html = "";
  let lastSession = null;
  let lastStage = null;

  state.items.forEach((item, idx) => {
    if (item.session_number && item.session_number !== lastSession) {
      lastSession = item.session_number;
      html += `<div class="session-divider">Session ${item.session_number} (~${item.session_minutes || 50} min target)</div>`;
    }
    if (item.stage_label !== lastStage) {
      lastStage = item.stage_label;
      html += `<div class="stage-header">${esc(item.stage_label)}</div>`;
    }
    const decision = decisionMap.get(item.node_id);
    const statusCls = decision === "approve" ? "status-approved" : decision === "reject" ? "status-rejected" : "";
    const badges = (item.badges || [])
      .map((b) => {
        const cls = b.includes("ROOT") ? "badge-contract" : b.includes("MISSING") || b.includes("CYCLE") || b.includes("BLOCKED") ? "badge-warn" : "";
        return `<span class="badge ${cls}">${esc(b)}</span>`;
      })
      .join("");

    html += `
      <div class="roadmap-item ${idx === state.selectedIndex ? "active" : ""} ${statusCls}" data-idx="${idx}">
        <div class="item-top">
          <span>#${idx + 1} ${esc(item.title)}</span>
          <span class="badge ${riskClass(item.risk_score)}">Risk ${item.risk_score}</span>
        </div>
        <div class="item-meta">
          <span class="badge">${esc(item.tier)} · ${esc(item.language || "polyglot")}</span>
          <span class="badge">${item.estimated_minutes}m</span>
          ${badges}
        </div>
      </div>`;
  });

  container.innerHTML = html || `<p class="muted">No reviewable nodes in bundle.</p>`;
  container.querySelectorAll(".roadmap-item").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedIndex = Number(el.dataset.idx);
      renderAll();
    });
  });
}

function renderDiffHtml(diffText) {
  const lines = (diffText || "No diff text attached.").split("\n");
  return `<pre class="diff-block">${lines
    .map((ln) => {
      if (ln.startsWith("+") && !ln.startsWith("+++")) return `<span class="diff-add">${esc(ln)}</span>`;
      if (ln.startsWith("-") && !ln.startsWith("---")) return `<span class="diff-del">${esc(ln)}</span>`;
      if (ln.startsWith("@@")) return `<span class="diff-hunk">${esc(ln)}</span>`;
      return `<span>${esc(ln)}</span>\n`;
    })
    .join("")}</pre>`;
}

function renderInspector() {
  const item = state.items[state.selectedIndex];
  if (!item) return;

  document.getElementById("lineage-bar").textContent =
    `${item.lineage_breadcrumb}  |  HEAD ${item.head_sha || "uncommitted"}  |  Epoch #e${item.epoch || 1}`;

  const ops = (item.behavior?.operations || []).map((o) => `<li>${esc(o)}</li>`).join("");
  document.getElementById("micro-brief").innerHTML = `
    <strong>What This Does:</strong> ${esc(item.behavior?.responsibility || item.summary || "")}
    ${ops ? `<ul style="margin:6px 0 0 18px;">${ops}</ul>` : ""}`;

  const tabContent = document.getElementById("tab-content");
  if (state.activeTab === "diff") {
    tabContent.innerHTML = renderDiffHtml(item.diff);
  } else if (state.activeTab === "contract") {
    tabContent.innerHTML = `
      <p><strong>Construct Kind:</strong> <code>${esc(item.construct_kind || "fn")}</code> (${esc(item.dmn_construct_rule || "DMN-C01")})</p>
      <p><strong>File:</strong> <code>${esc(item.file_path || "N/A")}</code></p>
      <p><strong>Signature:</strong> <code>${esc(item.signature || "N/A")}</code></p>
      <p><strong>Implements:</strong> <code>${esc((item.traceability?.implements || []).join(", ") || "N/A")}</code></p>
      <p><strong>Depends On:</strong> <code>${esc((item.depends_on || []).join(", ") || "None")}</code></p>
      <p><strong>Unblocks:</strong> <code>${esc((item.unblocks || []).join(", ") || "Parent tier")}</code></p>`;
  } else if (state.activeTab === "gates") {
    const gates = item.gates || {};
    const rows = Object.entries(gates)
      .map(
        ([k, v]) => `<tr><td><code>${esc(k)}</code></td><td>${v.passed ? "PASS" : "FAIL"}</td><td>${esc(v.summary || "")}</td></tr>`
      )
      .join("");
    tabContent.innerHTML = rows
      ? `<table class="scorecard"><thead><tr><th>Gate</th><th>Status</th><th>Details</th></tr></thead><tbody>${rows}</tbody></table>`
      : `<p class="muted">No gate scorecard attached.</p>`;
  } else if (state.activeTab === "pr") {
    tabContent.innerHTML = `
      <p><strong>Canonical PR Title:</strong></p>
      <pre class="diff-block">${esc(item.pr_title || "")}</pre>
      <p style="margin-top:10px;"><strong>Auto-Labels:</strong> ${(item.pr_labels || []).map((l) => `<span class="badge">${esc(l)}</span>`).join(" ")}</p>`;
  }

  document.getElementById("promotion-target").innerHTML =
    `Merge <strong>${esc(item.branch)}</strong> &rarr; <strong>${esc(item.parent_branch)}</strong>`;

  const alerts = [];
  const gatesPassing = item.gates_passed !== false;
  const aiReviewPassed = item.ai_review_passed === true;
  const selfReviewViolation = item.self_review_violation === true;
  const aiRev = item.ai_review || {};
  const unmergedChildren = item.unmerged_children || [];
  if (!gatesPassing) {
    alerts.push(`<div class="alert alert-err">Blocked: Deterministic gates failed. Fix before approving.</div>`);
  }
  if (selfReviewViolation) {
    alerts.push(`<div class="alert alert-err">Blocked: Self-review violation (implementer ${esc(aiRev.implementer_agent_id)} cannot judge its own code). Spawn an independent reviewer subagent.</div>`);
  } else if (!aiReviewPassed) {
    alerts.push(`<div class="alert alert-err">Blocked: Awaiting independent AI Reviewer approval (current verdict: ${esc(aiRev.verdict || "PENDING")}). Implement -> Review -> Patch loop must finish first.</div>`);
  }
  if (unmergedChildren.length > 0) {
    alerts.push(`<div class="alert alert-err">Waiting on ${unmergedChildren.length} unmerged child branch(es): ${esc(unmergedChildren.join(", "))}</div>`);
  }
  if (gatesPassing && aiReviewPassed && !selfReviewViolation && unmergedChildren.length === 0) {
    alerts.push(`<div class="alert alert-ok">Independent AI Reviewer (${esc(aiRev.reviewer_agent_id)}) APPROVED after ${aiRev.cycles_completed || 1} cycle(s) · Gates green · Ready for your final merge-up click (${esc((item.head_sha || "").slice(0, 8))})</div>`);
  }
  document.getElementById("guardrail-alerts").innerHTML = alerts.join("");

  const approveBtn = document.getElementById("btn-approve");
  approveBtn.disabled = !gatesPassing || !aiReviewPassed || selfReviewViolation || unmergedChildren.length > 0;
}

function recordDecision(action, extra = {}) {
  const item = state.items[state.selectedIndex];
  if (!item) return;
  const payload = {
    timestamp: new Date().toISOString(),
    node_id: item.node_id,
    task_id: item.review_task_id || `${item.node_id}::review`,
    tier: item.tier,
    branch: item.branch,
    parent_branch: item.parent_branch,
    head_sha: item.head_sha || "",
    epoch: item.epoch || 1,
    ai_review: item.ai_review || {},
    action,
    ...extra,
  };
  state.decisions = state.decisions.filter((d) => d.node_id !== item.node_id);
  state.decisions.push(payload);

  if (window.location.protocol.startsWith("http") && state.bundle?.bridge_endpoint) {
    fetch(state.bundle.bridge_endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).catch(() => {});
  }

  renderDecisionLog();
  renderProgress();
  renderRoadmap();
}

function renderDecisionLog() {
  document.getElementById("queue-count").textContent = String(state.decisions.length);
  document.getElementById("decision-log").innerHTML = state.decisions
    .map(
      (d) =>
        `<li><strong>${esc(d.action.toUpperCase())}</strong> · <code>${esc(d.node_id)}</code> &rarr; <code>${esc(d.parent_branch)}</code>${d.reason ? `<div class="muted">${esc(d.reason)}</div>` : ""}</li>`
    )
    .join("");
}

function exportDecisionsJsonl() {
  const jsonl = state.decisions.map((d) => JSON.stringify(d)).join("\n") + (state.decisions.length ? "\n" : "");
  const blob = new Blob([jsonl], { type: "application/x-ndjson" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "decisions-queue.jsonl";
  a.click();
  URL.revokeObjectURL(url);
}

function renderAll() {
  renderRoadmap();
  renderInspector();
  renderProgress();
  renderDecisionLog();
}

async function init() {
  try {
    const resp = await fetch("./blueprint-bundle.json");
    state.bundle = await resp.json();
  } catch (err) {
    document.getElementById("project-title").textContent = "Failed to load blueprint-bundle.json";
    return;
  }
  document.getElementById("project-title").textContent = state.bundle.project || "Blueprint Portal";
  document.getElementById("slice-badge").textContent = state.bundle.slice_id || "S1";
  renderAutonomy();
  renderAll();

  document.getElementById("order-mode").addEventListener("change", (e) => {
    state.orderMode = e.target.value;
    state.selectedIndex = 0;
    renderAll();
  });
  document.getElementById("btn-autonomy").addEventListener("click", () => {
    document.getElementById("autonomy-panel").classList.toggle("hidden");
  });
  document.getElementById("btn-export-decisions").addEventListener("click", exportDecisionsJsonl);

  document.querySelectorAll(".tab").forEach((t) => {
    t.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
      t.classList.add("active");
      state.activeTab = t.dataset.tab;
      renderInspector();
    });
  });

  document.getElementById("btn-approve").addEventListener("click", () => {
    recordDecision("approve");
    document.getElementById("reject-drawer").classList.add("hidden");
  });
  document.getElementById("btn-reject-open").addEventListener("click", () => {
    document.getElementById("reject-drawer").classList.remove("hidden");
    document.getElementById("reject-reason").focus();
  });
  document.getElementById("btn-reject-cancel").addEventListener("click", () => {
    document.getElementById("reject-drawer").classList.add("hidden");
  });
  document.getElementById("btn-reject-submit").addEventListener("click", () => {
    const reason = document.getElementById("reject-reason").value.trim();
    if (!reason) return alert("Please enter a rejection reason.");
    recordDecision("reject", {
      mode: document.getElementById("reject-mode").value,
      pin: document.getElementById("reject-pin").value.trim(),
      reason,
    });
    document.getElementById("reject-reason").value = "";
    document.getElementById("reject-drawer").classList.add("hidden");
  });

  document.addEventListener("keydown", (e) => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
    if (e.key === "j" && state.selectedIndex < state.items.length - 1) {
      state.selectedIndex += 1;
      renderAll();
    } else if (e.key === "k" && state.selectedIndex > 0) {
      state.selectedIndex -= 1;
      renderAll();
    } else if (e.key === "a" && !document.getElementById("btn-approve").disabled) {
      recordDecision("approve");
    } else if (e.key === "r") {
      document.getElementById("reject-drawer").classList.remove("hidden");
      document.getElementById("reject-reason").focus();
    } else if (e.key === "Escape") {
      document.getElementById("reject-drawer").classList.add("hidden");
    }
  });
}

init();
