// popup.js - the small window that opens when you click the extension icon.

const API = "http://127.0.0.1:5000";
const resultBox = document.getElementById("result");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Short summary inside the popup (the full details are in the right overlay)
function showResult(result, overlayShown) {
  resultBox.hidden = false;
  resultBox.replaceChildren();
  if (!result.ok) {
    resultBox.appendChild(el("div", "error", result.error));
    return;
  }
  const cls = { "Higher risk": "high", "Needs review": "review" }[result.risk_label] || "low";
  resultBox.appendChild(el("div", "label " + cls, result.risk_label + " (" + result.risk_score + "/100)"));
  resultBox.appendChild(el("div", "", "Host: " + result.host));
  if (result.qr_content) resultBox.appendChild(el("div", "muted", "QR contains: " + result.qr_content));
  resultBox.appendChild(el("div", "muted", overlayShown
    ? "Full details are shown in the panel on the right of the page."
    : "Overlay cannot be shown on this page. Use 'Open web portal' for details."));
}

function showMessage(text) {
  resultBox.hidden = false;
  resultBox.replaceChildren(el("div", "muted", text));
}

// Send a URL to the background script, which calls the API and opens the overlay
function checkThroughBackground(url, source) {
  showMessage("Checking…");
  chrome.runtime.sendMessage({ type: "checkUrl", url: url, source: source }, (response) => {
    showResult(response.result, response.shown);
  });
}

// 1) Check current page
document.getElementById("check-page").addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  checkThroughBackground(tab.url, "popup-page");
});

// 2) Check a typed / pasted link
document.getElementById("check-url").addEventListener("click", () => {
  const url = document.getElementById("url-input").value.trim();
  if (!url) return showMessage("Please paste a link first.");
  checkThroughBackground(url, "popup");
});

// 3) Check a QR code image (uploaded straight to the API)
document.getElementById("check-qr").addEventListener("click", async () => {
  const file = document.getElementById("qr-input").files[0];
  if (!file) return showMessage("Please choose a QR-code image first.");
  showMessage("Reading QR code…");

  const saved = await chrome.storage.local.get(["userName", "userRole"]);
  const form = new FormData();
  form.append("image", file);
  form.append("source", "popup-qr");
  form.append("checked_by", saved.userName || "anonymous");
  form.append("role", saved.userRole || "student");

  let result;
  try {
    result = await (await fetch(API + "/api/check-qr", { method: "POST", body: form })).json();
  } catch (e) {
    result = { ok: false, error: "Cannot reach the CampusShield server." };
  }
  chrome.runtime.sendMessage({ type: "showResult", result: result }, (response) => {
    showResult(result, response.shown);
  });
});

// 4) Settings: name + role (shown in the overlay as "Admin access: ...")
async function loadSettings() {
  const saved = await chrome.storage.local.get(["userName", "userRole"]);
  document.getElementById("user-name").value = saved.userName || "";
  document.getElementById("user-role").value = saved.userRole || "student";
}
document.getElementById("save-settings").addEventListener("click", async () => {
  await chrome.storage.local.set({
    userName: document.getElementById("user-name").value.trim(),
    userRole: document.getElementById("user-role").value,
  });
  document.getElementById("saved").textContent = " Saved ✔";
});
loadSettings();

// 5) Links to the web portal
document.getElementById("open-portal").addEventListener("click", () => chrome.tabs.create({ url: API + "/" }));
document.getElementById("open-logs").addEventListener("click", () => chrome.tabs.create({ url: API + "/logs.html" }));
