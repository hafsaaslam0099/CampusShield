// app.js - shared helpers for all portal pages.
// SECURITY NOTE: URLs come from untrusted sources, so we NEVER put them into
// innerHTML. We always use textContent, which cannot run any HTML/JS.

const API = "";   // same server as the portal (http://127.0.0.1:5000)

// Create an element with optional class and text
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function riskClass(label) {
  if (label === "Higher risk") return "risk-high";
  if (label === "Needs review") return "risk-review";
  return "risk-low";
}

function riskColor(label) {
  if (label === "Higher risk") return "#dc2626";
  if (label === "Needs review") return "#d97706";
  return "#16a34a";
}

async function checkUrl(url, source) {
  const response = await fetch(API + "/api/check-url", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: url, source: source || "portal", checked_by: "portal user" }),
  });
  return response.json();
}

async function checkQr(file) {
  const form = new FormData();
  form.append("image", file);
  form.append("source", "portal-qr");
  form.append("checked_by", "portal user");
  const response = await fetch(API + "/api/check-qr", { method: "POST", body: form });
  return response.json();
}

function showError(container, message) {
  container.replaceChildren(el("p", "error", message));
}

// Draws a result card. detailed=true also shows features + model numbers.
function renderResult(container, r, detailed) {
  container.replaceChildren();
  if (!r.ok) { showError(container, r.error || "Something went wrong."); return; }

  container.appendChild(el("span", "badge " + riskClass(r.risk_label), r.risk_label));

  const bar = el("div", "score-bar");
  const fill = el("div", "score-fill");
  fill.style.width = r.risk_score + "%";
  fill.style.background = riskColor(r.risk_label);
  bar.appendChild(fill);
  container.appendChild(bar);
  container.appendChild(el("div", "hint", "Risk score: " + r.risk_score + " / 100"));

  const grid = el("div", "result-grid");
  function addRow(label, value) {
    grid.appendChild(el("div", "label", label));
    grid.appendChild(el("div", "value", value));
  }
  if (r.qr_content) addRow("QR code contains", r.qr_content);
  addRow("Checked URL", r.input_url);
  if (r.shortener.is_shortener) {
    addRow("Shortener chain", r.shortener.chain.join("  →  "));
    if (r.shortener.error) addRow("Shortener note", r.shortener.error);
  }
  addRow("Destination host", r.host);
  addRow("Registered domain", r.registered_domain);
  addRow("Verified university", r.is_verified_domain ? "Yes" : "No");
  if (detailed) {
    addRow("ML probability", (r.model_probability * 100).toFixed(1) + "% phishing");
    addRow("Rule points", String(r.rule_points));
    addRow("Checked at (UTC)", r.checked_at);
  }
  container.appendChild(grid);

  container.appendChild(el("strong", "", "Why?"));
  const list = el("ul", "reasons");
  if (r.reasons.length === 0) list.appendChild(el("li", "", "No warning signs found by the rules."));
  r.reasons.forEach(function (reason) {
    const li = el("li");
    const sign = reason.points > 0 ? "+" : "";
    li.appendChild(el("span", "points", "[" + sign + reason.points + "]"));
    li.appendChild(document.createTextNode(reason.text));
    list.appendChild(li);
  });
  container.appendChild(list);

  container.appendChild(el("div", "next-step", "Recommended next step: " + r.next_step));

  if (detailed) {
    container.appendChild(el("h3", "", "Extracted URL features (what the ML model sees)"));
    const table = el("table");
    const head = el("tr");
    head.appendChild(el("th", "", "Feature"));
    head.appendChild(el("th", "", "Value"));
    table.appendChild(head);
    Object.entries(r.features).forEach(function ([name, value]) {
      const tr = el("tr");
      tr.appendChild(el("td", "", name));
      tr.appendChild(el("td", "", String(value)));
      table.appendChild(tr);
    });
    container.appendChild(table);
  } else {
    const link = el("a", "", "Open full report →");
    link.href = "report.html?url=" + encodeURIComponent(r.input_url);
    const p = el("p");
    p.appendChild(link);
    container.appendChild(p);
  }
}
