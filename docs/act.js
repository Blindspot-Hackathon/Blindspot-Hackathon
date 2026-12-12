import { createEngine, draftEmail, mailLinks, ASKS, LEVELS, incidentPlan, matchPrograms, followUp, PERIOD } from "./engine.js";

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Chicago" });
let engine, base, act, map, layer, current;

function show(lat, lon, label) {
  let r, reps;
  try { r = engine.report(lat, lon); reps = engine.representatives(lat, lon); }
  catch (e) { $("facts").textContent = e.message; $("composer").hidden = true; return; }
  current = { r, reps, label };
  map.setView([lat, lon], 15); layer.clearLayers();
  L.circle([lat, lon], { radius: 402, fill: false }).addTo(layer);
  let h = `<p><b>${r.total}</b> overflow${r.total === 1 ? "" : "s"} within ¼ mile, ${PERIOD}: ${r.publicSystem} public, ${r.privateSystem} private property; ${r.toDrainOrWater} entered a storm drain or reached water.</p>`;
  if (r.newerPublic.length) h += `<p><b>${r.newerPublic.length}</b> more public overflows in monthly reports through ${r.dataThrough.reports}.</p>`;
  if (r.schools.length) h += `<p>Public schools within ¼ mile: ${r.schools.map(s => esc(s.name)).join(", ")}.</p>`;
  if (!r.inCity) {
    const o = act.outsideCity, report = act.help.report;
    const tel = c => `<a href="tel:+1${c.phone.replace(/\D/g, "")}">${esc(c.phone)}</a>`;
    h += `<div class="warn" id="outside"><p><b>Outside Houston city limits: not a Houston 311 or City Council matter.</b> ${esc(o.note)}</p><p>Report sewage here to:</p><ul>`
      + o.contacts.map(c => `<li>${c.url ? `<a href="${esc(c.url)}">${esc(c.name)}</a>` : esc(c.name)}: ${tel(c)}</li>`).join("")
      + (report?.state ? `<li><a href="${esc(report.state_url)}">${esc(report.state)}</a></li>` : "")
      + `</ul><p>Your state representative and senator are listed below. County and utility district boards are not in this tool yet.</p></div>`;
  }
  $("facts").innerHTML = h;
  const to = [];
  // Council members only for spots inside full-service city limits, where the city runs the sewers.
  for (const m of r.inCity ? reps.council : []) to.push({ level: "council", district: reps.councilDistrict, ...m, tag: m.seat.startsWith("At") ? m.seat : `District ${m.seat}` });
  for (const level of ["house", "senate"]) {
    const m = reps[level];
    if (!m || !m.name) continue;
    to.push({ level, district: m.district, name: m.name, email: m.email, tag: `District ${m.district}` });
    if (m.sitting) to.push({ level, district: m.district, name: m.sitting, email: m.sittingEmail, tag: `District ${m.district}, until January 12` });
  }
  current.to = to;
  $("to").innerHTML = to.map((m, i) => `<option value="${i}">${LEVELS[m.level]} ${esc(m.name)} (${esc(m.tag)})${m.email ? "" : ": no email published yet"}</option>`).join("");
  $("composer").hidden = !to.length;
  if (to.length) asks();
  $("inCity").checked = r.inCity; programs();
  history.replaceState(null, "", `#${lat.toFixed(4)},${lon.toFixed(4)}`);
}

function asks() {
  const m = current.to[$("to").value];
  const bank = ASKS[m.level === "council" ? "council" : "state"];
  $("asks").innerHTML = Object.entries(bank).map(([k, v], i) => `<label class="ask"><input type="checkbox" value="${k}" ${i < 2 ? "checked" : ""}> ${esc(v)}</label>`).join("");
  draft();
}

function draft() {
  const m = current.to[$("to").value];
  const picked = [...$("asks").querySelectorAll("input:checked")].map(x => x.value);
  if (!picked.length) { $("body").value = ""; $("send").textContent = "Choose at least one request."; return; }
  const atLarge = m.level === "council" && m.seat.startsWith("At");
  const summary = atLarge ? null : engine.districtSummary(m.level, m.district);
  const d = draftEmail({ level: m.level, member: m.name, district: m.district, report: current.r, summary, asks: picked,
    place: $("exact").checked ? current.label : "", name: $("name").value, story: $("story").value, atLarge });
  $("subject").value = d.subject; $("body").value = d.body;
  links();
}

function links() {
  const m = current.to[$("to").value];
  const l = mailLinks(m.email, $("subject").value, $("body").value);
  const email = m.email ? `<a class="btn" href="${esc(l.mailto)}">Open in my mail app</a><a class="btn" target="_blank" rel="noopener" href="${esc(l.gmail)}">Gmail</a><a class="btn" target="_blank" rel="noopener" href="${esc(l.outlook)}">Outlook</a>`
    : `<span>No office email is published yet. Copy the message and send it after January 12.</span>`;
  $("send").innerHTML = email + `<button id="copy">Copy message</button>`;
  $("copy").onclick = () => navigator.clipboard.writeText(`${$("subject").value}\n\n${$("body").value}`).then(() => ($("copy").textContent = "Copied"), () => ($("copy").textContent = "Copy failed"));
}

function steps() {
  let p;
  try { p = incidentPlan({ where: $("where").value, tenure: $("tenure").value, date: $("date").value, today: today() }, act.help); }
  catch (e) { $("steps").textContent = e.message; return; }
  const ul = a => `<ul>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ul>`;
  $("steps").innerHTML = `<h3>Now</h3>${ul(p.now)}<h3>Stay safe (<a href="${act.help.safety.url}">CDC</a>)</h3>${ul(p.safety)}<h3>Next</h3>${ul(p.next)}
  <h3>Claim deadline</h3><p>${esc(p.claimStatus)}</p><p class="warn">${esc(p.claimWarning)}</p>
  <p>A notice needs:</p>${ul(act.help.claim.needs)}<p>Mail to: ${esc(act.help.claim.mail)}. Copy to: ${esc(act.help.claim.copy)}. <a href="${act.help.claim.url}">City claim page</a></p>`;
}

function programs() {
  const list = matchPrograms({ inCity: $("inCity").checked, owner: $("owner").checked, ami: Number($("ami").value), zip: $("zip").value.trim(), veteran: $("vet").checked, stormDamage: $("storm").checked }, act.help.programs);
  $("programs").innerHTML = `<p>${esc(act.help.programsFinding)}</p>` + list.map(p => `<p><b>${p.mayQualify ? (p.open ? "May qualify" : "Fits, but not open") : "Does not appear to fit"}</b>: <a href="${p.url}">${esc(p.name)}</a>, ${esc(p.phone)}. ${esc(p.status)}. ${esc(p.note)}${p.misses.length ? ` Requires: ${esc(p.misses.join("; "))}.` : ""}</p>`).join("");
}

const store = {
  get() { try { return JSON.parse(localStorage.getItem("sewerLog")) || []; } catch { return this.memory; } },
  set(v) { this.memory = v; try { localStorage.setItem("sewerLog", JSON.stringify(v)); } catch { /* kept in memory only */ } },
  memory: [],
};
const drawLog = () => { $("log").innerHTML = store.get().map(e => `<li>${esc(e.at)}: ${esc(e.text)}</li>`).join(""); };

const [b, a, promises] = await Promise.all(["check_data.json", "act_data.json", "feeds/promises.json"].map(u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); })))
  .catch(e => { $("facts").textContent = "The data could not be loaded. Reload the page."; throw e; });
base = b; act = a; engine = createEngine(base, act);
map = L.map("map").setView([29.76, -95.37], 10);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
layer = L.layerGroup().addTo(map);
map.on("click", e => show(e.latlng.lat, e.latlng.lng, `${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`));
const search = () => {
  const q = $("q").value.trim();
  if (!q) return;
  fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&viewbox=-95.9,30.2,-94.9,29.4&bounded=1&q=" + encodeURIComponent(q))
    .then(r => r.json()).then(x => x.length ? show(+x[0].lat, +x[0].lon, q) : ($("facts").textContent = "Address not found. Tap the map instead."))
    .catch(() => ($("facts").textContent = "Search failed. Tap the map instead."));
};
$("go").onclick = search;
$("q").onkeydown = e => { if (e.key === "Enter") search(); };
$("me").onclick = () => navigator.geolocation.getCurrentPosition(p => show(p.coords.latitude, p.coords.longitude, "my location"), () => ($("facts").textContent = "Location was not available. Tap the map instead."));
$("to").onchange = asks;
for (const id of ["asks", "name", "story", "exact"]) $(id).addEventListener("change", draft);
for (const id of ["subject", "body"]) $(id).addEventListener("input", links);
$("date").value = today(); $("date").max = today();
$("plan").onclick = steps;
for (const id of ["inCity", "owner", "ami", "zip", "vet", "storm"]) $(id).addEventListener("change", programs);
programs(); drawLog();
$("logAdd").onclick = () => { const text = $("logText").value.trim(); if (!text) return; store.set([...store.get(), { at: new Date().toLocaleString("en-US"), text }]); $("logText").value = ""; drawLog(); };
$("logGet").onclick = () => { const u = URL.createObjectURL(new Blob([store.get().map(e => `${e.at}: ${e.text}`).join("\n")], { type: "text/plain" })); const x = Object.assign(document.createElement("a"), { href: u, download: "sewage evidence log.txt" }); x.click(); URL.revokeObjectURL(u); };
$("fu").onclick = () => { const f = followUp({ request: $("req").value, date: $("date").value, place: $("reqPlace").value }); $("fuText").hidden = false; $("fuText").value = `${f.subject}\n\n${f.body}`; };
$("feed").innerHTML = base.districts.features.map(f => f.properties.DISTRICT).sort().map(d => `<option value="${d}">District ${d}</option>`).join("");
const feed = () => ($("feedLink").href = `feeds/district-${$("feed").value}.xml`);
$("feed").onchange = feed; feed();
$("promises").innerHTML = `<p>${promises.items.length} consent decree projects need a follow-up question (reports through ${esc(promises.asOf)}):</p><ul>${promises.items.map(i => `<li>${esc(i.title)}</li>`).join("")}</ul>`;
// A location passed in the address, as #29.7604,-95.3698 (from Check my block) or the older #at=29.7604,-95.3698.
const fromHash = () => {
  const m = location.hash.match(/^#(?:at=)?(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)$/);
  if (!m) return;
  const [y, x] = [Number(m[1]), Number(m[2])];
  show(y, x, `${y.toFixed(4)}, ${x.toFixed(4)}`);
  document.getElementById("write").scrollIntoView();
};
fromHash();
addEventListener("hashchange", fromHash);
