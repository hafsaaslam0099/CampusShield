// overlay.js - the RIGHT-SIDE OVERLAY panel injected into the web page (PHASE 3).
//
// It shows: who is accessing it (admin / student), the risk label, score,
// destination host, reasons and the recommended next step, plus a button
// that opens the full report in the web portal.
//
// SECURITY: all text is added with textContent (never innerHTML) so a
// malicious URL cannot inject HTML or JavaScript into the page.

if (!window.campusShieldShowOverlay) {
  window.campusShieldShowOverlay = function (result, user, apiBase) {
    // Remove an old panel if one is already open
    const old = document.getElementById("campusshield-overlay");
    if (old) old.remove();

    function el(tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    }

    const panel = el("div");
    panel.id = "campusshield-overlay";

    // ---------- header ----------
    const header = el("div", "cs-header");
    header.appendChild(el("div", "cs-title", "🛡️ CampusShield"));
    const closeBtn = el("button", "cs-close", "✕");
    closeBtn.title = "Close";
    closeBtn.onclick = () => panel.remove();
    header.appendChild(closeBtn);
    panel.appendChild(header);

    // ---------- who is accessing ----------
    const isAdmin = user.role === "admin";
    const who = el("div", "cs-user " + (isAdmin ? "cs-admin" : ""),
      (isAdmin ? "👤 Admin access: " : "Accessed by: ") + user.name);
    panel.appendChild(who);

    const body = el("div", "cs-body");
    panel.appendChild(body);

    // ---------- error ----------
    if (!result.ok) {
      body.appendChild(el("div", "cs-error", result.error || "Something went wrong."));
      document.documentElement.appendChild(panel);
      return;
    }

    // ---------- risk label + score ----------
    const levels = { "Higher risk": "high", "Needs review": "review", "Lower observed risk": "low" };
    const level = levels[result.risk_label] || "review";

    body.appendChild(el("div", "cs-badge cs-" + level, result.risk_label));
    const bar = el("div", "cs-bar");
    const fill = el("div", "cs-fill cs-fill-" + level);
    fill.style.width = result.risk_score + "%";
    bar.appendChild(fill);
    body.appendChild(bar);
    body.appendChild(el("div", "cs-muted", "Risk score " + result.risk_score + " / 100"));

    // ---------- details ----------
    function row(label, value) {
      const r = el("div", "cs-row");
      r.appendChild(el("div", "cs-label", label));
      r.appendChild(el("div", "cs-value", value));
      body.appendChild(r);
    }
    if (result.qr_content) row("QR code contains", result.qr_content);
    row("Destination host", result.host);
    if (result.shortener.is_shortener) {
      row("Shortened link", result.shortener.chain.join("  →  "));
    }
    row("Verified university domain", result.is_verified_domain ? "Yes ✔" : "No");

    // ---------- reasons ----------
    body.appendChild(el("div", "cs-section", "Why?"));
    const list = el("ul", "cs-reasons");
    if (result.reasons.length === 0) list.appendChild(el("li", "", "No warning signs found by the rules."));
    result.reasons.slice(0, 6).forEach((reason) => {
      list.appendChild(el("li", reason.points > 0 ? "cs-bad" : "cs-good", reason.text));
    });
    body.appendChild(list);

    // ---------- next step ----------
    body.appendChild(el("div", "cs-next", "➡ " + result.next_step));

    // ---------- portal button ----------
    const reportBtn = el("button", "cs-portal", "Open full report in portal");
    reportBtn.onclick = () => {
      window.open(apiBase + "/report.html?url=" + encodeURIComponent(result.input_url), "_blank", "noopener");
    };
    body.appendChild(reportBtn);

    document.documentElement.appendChild(panel);
  };
}
