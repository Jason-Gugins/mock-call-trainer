// Shared helpers for every page. No framework; the server renders truth.
async function api(path, opts) {
  const r = await fetch(path, opts);
  let data = {};
  try { data = await r.json(); } catch (e) { /* non-JSON error body */ }
  if (!r.ok) throw new Error(data.error || ("HTTP " + r.status));
  return data;
}
function post(path, body) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {})
  });
}
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g,
    c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function el(id) { return document.getElementById(id); }
function showErr(id, msg) {
  const n = el(id);
  if (n) { n.textContent = msg; n.hidden = false; }
}
function fmtClock(createdTs) {
  const s = Math.max(0, Math.floor(Date.now() / 1000 - createdTs));
  return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
}
function sidDate(sid) {
  return sid ? sid.slice(0, 10) + " " + sid.slice(11, 13) + ":" + sid.slice(13, 15) : "";
}
document.addEventListener("DOMContentLoaded", () => {
  const page = document.body.dataset.page;
  document.querySelectorAll("[data-nav]").forEach(a => {
    if (a.dataset.nav === page) a.classList.add("active");
  });
});
