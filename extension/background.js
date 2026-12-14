// background.js - the extension's service worker (PHASE 3 - Muhammad Ahmad)
//
// Jobs:
//  1. Add right-click menu items: "Check this link" and "Check this page".
//  2. Send URLs to the Flask backend and get the risk result.
//  3. Show the result in the right-side overlay on the current tab.
//
// Privacy: we only use "activeTab", so we can touch a page ONLY after the user
// clicks our popup or our right-click menu. Nothing runs in the background on its own.

const API = "http://127.0.0.1:5000";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "cs-check-link",
    title: "Check this link with CampusShield",
    contexts: ["link"],
  });
  chrome.contextMenus.create({
    id: "cs-check-page",
    title: "Check this page with CampusShield",
    contexts: ["page"],
  });
});

// Who is using the extension (set in the popup settings)
async function getUser() {
  const saved = await chrome.storage.local.get(["userName", "userRole"]);
  return { name: saved.userName || "anonymous", role: saved.userRole || "student" };
}

// Ask the backend about one URL
async function checkUrl(url, source) {
  const user = await getUser();
  try {
    const response = await fetch(API + "/api/check-url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: url, source: source, checked_by: user.name, role: user.role }),
    });
    return await response.json();
  } catch (error) {
    return { ok: false, error: "Cannot reach the CampusShield server. Start it with: python backend/app.py" };
  }
}

// Inject the overlay into the tab and give it the result to display
async function showOverlay(tabId, result) {
  const user = await getUser();
  try {
    await chrome.scripting.insertCSS({ target: { tabId }, files: ["overlay.css"] });
    await chrome.scripting.executeScript({ target: { tabId }, files: ["overlay.js"] });
    await chrome.scripting.executeScript({
      target: { tabId },
      func: (r, u, api) => window.campusShieldShowOverlay(r, u, api),
      args: [result, user, API],
    });
    return true;
  } catch (error) {
    // Chrome blocks extensions on chrome:// pages, the Web Store, etc.
    console.warn("CampusShield: cannot show overlay on this page.", error);
    return false;
  }
}

// Right-click menu
chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const url = info.menuItemId === "cs-check-link" ? info.linkUrl : tab.url;
  const result = await checkUrl(url, "context-menu");
  await showOverlay(tab.id, result);
});

// Messages from the popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (message.type === "checkUrl") {
      const result = await checkUrl(message.url, message.source || "popup");
      const shown = tab ? await showOverlay(tab.id, result) : false;
      sendResponse({ result, shown });
    } else if (message.type === "showResult") {
      const shown = tab ? await showOverlay(tab.id, message.result) : false;
      sendResponse({ shown });
    }
  })();
  return true; // tells Chrome we will call sendResponse later (async)
});
