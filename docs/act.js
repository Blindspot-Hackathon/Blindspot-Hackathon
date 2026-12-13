import { createEngine, draftEmail, mailLinks, ASKS, LEVELS, incidentPlan, matchPrograms, followUp, outsideService, PROJECT_ASK, promiseText, mainProject } from "./engine.js";

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const lang = new URLSearchParams(location.search).get("lang") === "es" ? "es" : "en";
const T = (en, es) => (lang === "es" ? es : en);
const ES = {"title": "Actúe", "home": "Inicio", "check": "Revisar mi cuadra (en inglés)", "ledger": "Registro de promesas (en inglés)", "private": "Líneas privadas (en inglés)", "navWrite": "Escriba a sus representantes", "navNow": "Hay aguas residuales en mi casa", "navFollow": "Siga nuevos desbordamientos", "h1": "1. Escriba a sus representantes", "tap": "Toque su ubicación en el mapa o escriba una dirección.", "qPh": "Dirección en Houston", "find": "Buscar", "me": "Usar mi ubicación", "osm": "La dirección que escriba se envía a OpenStreetMap para ubicarla.", "to": "Enviar a", "mailLang": "Idioma del correo", "namePh": "Su nombre", "exact": "Incluir el texto de mi dirección", "storyPh": "Opcional: lo que ha visto o vivido, con sus palabras", "esCopy": "Copia en español para que sepa lo que dice el correo. No se envía.", "yours": "Usted lo envía desde su propio correo. Léalo antes. Este sitio no envía nada.", "h2": "2. Hay aguas residuales en mi casa", "inside": "Regresan dentro de la casa", "yard": "En el patio", "street": "En la calle", "ditch": "En una zanja o bayou", "own": "Soy propietario", "rent": "Alquilo", "seen": "Fecha en que lo vio", "show": "Ver qué hacer", "logH": "Registro de pruebas", "logNote": "Se guarda solo en este navegador. Descargue una copia.", "logPh": "Qué pasó, a quién llamó, número de solicitud", "add": "Agregar", "dl": "Descargar", "fuH": "Mensaje de seguimiento", "reqPh": "Número de solicitud 311", "addrPh": "Dirección", "fuBtn": "Escribir seguimiento", "helpH": "Ayuda para reparaciones", "inCity": "Vivo dentro de la ciudad de Houston", "owner": "Soy dueño y vivo en la casa", "income": "Ingreso del hogar", "ami50": "50% de la mediana del área o menos", "ami80": "51 a 80%", "amiHi": "más de 80%, o no sé", "vet": "Veterano", "storm": "Dañada por el derecho o Beryl en 2024", "h3": "3. Siga nuevos desbordamientos", "feedP": "Elija un distrito municipal y agregue su fuente a un lector de noticias (en inglés). Muestra registros recién publicados, no condiciones en vivo.", "feed": "Abrir fuente", "pfeed": "Fuente de promesas"};
if (lang === "es") {
  document.documentElement.lang = "es";
  for (const e of document.querySelectorAll("[data-i]")) e.textContent = ES[e.dataset.i];
  for (const e of document.querySelectorAll("[data-ip]")) e.placeholder = ES[e.dataset.ip];
}
$("lang").textContent = T("Español", "English");
$("lang").onclick = () => { location.href = `${location.pathname}${lang === "es" ? "" : "?lang=es"}${location.hash}`; };
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Chicago" });
let engine, base, act, map, layer, current, cover;
async function outside(lat, lon) {
  try { cover ??= await fetch("coverage.json").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  catch { $("who").textContent = T("The provider maps could not be loaded. Reload the page.", "No se pudieron cargar los mapas de proveedores. Vuelva a cargar la página."); return; }
  if (current?.r.lat !== lat || current.r.lon !== lon) return;
  const s = outsideService(cover, lat, lon), items = [];
  if (s.sewer) items.push(`${T("Certified sewer provider on the public map", "Proveedor de alcantarillado certificado en el mapa público")}: <b>${esc(s.sewer)}</b>`);
  if (s.district) items.push(`${T("Water or utility district", "Distrito de agua o servicios")}: <b>${esc(s.district)}</b>`);
  if (s.operator) items.push(`${T("Operator", "Operador")}: ${esc(s.operator.name)}, <a href="tel:+1${s.operator.phone.replace(/\D/g, "")}">${esc(s.operator.phone)}</a>`);
  if (s.commissioner) items.push(`${T("County commissioner", "Comisionado del condado")} (${T("precinct", "precinto")} ${s.commissioner.precinct}): <a href="${esc(s.commissioner.url)}" target="_blank" rel="noopener">${esc(s.commissioner.name)}</a>`);
  $("who").innerHTML = items.length ? `<ul>${items.map(i => `<li>${i}</li>`).join("")}</ul><p class="note">${T("From public map layers. Confirm on your water bill who runs your sewer.", "Según mapas públicos. Confirme en su recibo de agua quién maneja su alcantarillado.")}</p>`
    : `<p>${T("The public maps name no sewer provider or utility district here. You may be on a septic system: ask Harris County or TCEQ.", "Los mapas públicos no muestran proveedor ni distrito aquí. Puede que use una fosa séptica: consulte al condado o a TCEQ.")}</p>`;
}

function show(lat, lon, label) {
  let r, reps;
  try { r = engine.report(lat, lon); reps = engine.representatives(lat, lon); }
  catch (e) { $("facts").textContent = e.message; $("composer").hidden = true; return; }
  current = { r, reps, label };
  map.setView([lat, lon], 15); layer.clearLayers();
  L.circle([lat, lon], { radius: 402, fill: false }).addTo(layer);
  let h = `<p><b>${r.total}</b> ${T(`overflow${r.total === 1 ? "" : "s"} within ¼ mile, May 2021 through April 2026: ${r.publicSystem} public, ${r.privateSystem} private property; ${r.toDrainOrWater} entered a storm drain or reached water.`, `desbordamientos a menos de ¼ de milla, de mayo de 2021 a abril de 2026: ${r.publicSystem} públicos, ${r.privateSystem} en propiedad privada; ${r.toDrainOrWater} llegaron a un drenaje pluvial o al agua.`)}</p>`;
  if (r.newerPublic.length) h += `<p><b>${r.newerPublic.length}</b> ${r.newerPublic.length === 1 ? T("more public overflow in monthly reports through", "desbordamiento público más en informes mensuales hasta el") : T("more public overflows in monthly reports through", "desbordamientos públicos más en informes mensuales hasta el")} ${r.dataThrough.reports}.</p>`;
  if (r.station) h += `<p><b>${T("Promised work here", "Obras prometidas aquí")}</b> (${esc(r.station.name)}):</p><ul>${r.station.projects.map(p => `<li>${esc(promiseText(r.station.name, p, lang).split(/(?<=\.) (?=The|El informe)/)[1].replace(/ (Source|Fuente) \(.*$/, ""))} <a href="${esc(p.url)}" target="_blank" rel="noopener">${T("report page", "página del informe")} ${p.page}</a></li>`).join("")}</ul>`;
  else h += `<p>${T("No numbered consent decree project names a lift station area containing this spot.", "Ningún proyecto numerado del decreto nombra un área de estación de bombeo que incluya este lugar.")}</p>`;
  if (r.schools.length) h += `<p>${T("Public schools within ¼ mile", "Escuelas públicas a menos de ¼ de milla")}: ${r.schools.map(s => esc(s.name)).join(", ")}.</p>`;
  if (!r.inCity) {
    const o = act.outsideCity, report = act.help.report;
    const tel = c => `<a href="tel:+1${c.phone.replace(/\D/g, "")}">${esc(c.phone)}</a>`;
    h += `<div class="warn" id="outside"><p><b>${T("Outside Houston city limits: not a Houston 311 or City Council matter.", "Fuera de los límites de Houston: no le corresponde al 311 ni al Concejo de Houston.")}</b> ${esc(T(o.note, o.note_es))}</p><p>${T("Report sewage here to:", "Reporte aquí las aguas residuales:")}</p><ul>`
      + o.contacts.map(c => `<li>${c.url ? `<a href="${esc(c.url)}">${esc(c.name)}</a>` : esc(c.name)}: ${tel(c)}</li>`).join("")
      + (report?.state ? `<li><a href="${esc(report.state_url)}">${esc(report.state)}</a></li>` : "")
      + `</ul><p>${T("Your state representative and senator are listed below.", "Abajo aparecen su representante y senador estatales.")}</p><div id="who"></div></div>`;
  }
  $("facts").innerHTML = h;
  if (!r.inCity) outside(lat, lon);
  const to = [];
  // Council members only for spots inside full-service city limits, where the city runs the sewers.
  for (const m of r.inCity ? reps.council : []) to.push({ level: "council", district: reps.councilDistrict, ...m, tag: m.seat.startsWith("At") ? m.seat : `${T("District", "Distrito")} ${m.seat}` });
  for (const level of ["house", "senate"]) {
    const m = reps[level];
    if (!m || !m.name) continue;
    to.push({ level, district: m.district, name: m.name, email: m.email, tag: `${T("District", "Distrito")} ${m.district}` });
    if (m.sitting) to.push({ level, district: m.district, name: m.sitting, email: m.sittingEmail, tag: `${T("District", "Distrito")} ${m.district}, ${T("until January 12", "hasta el 12 de enero")}` });
  }
  current.to = to;
  $("to").innerHTML = to.map((m, i) => `<option value="${i}">${LEVELS[m.level][lang]} ${esc(m.name)} (${esc(m.tag)})${m.email ? "" : T(": no email published yet", ": sin correo publicado")}</option>`).join("");
  $("composer").hidden = !to.length;
  if (to.length) asks();
  $("inCity").checked = r.inCity; programs();
  history.replaceState(null, "", `#${lat.toFixed(4)},${lon.toFixed(4)}`);
}

function asks() {
  const m = current.to[$("to").value];
  const bank = ASKS[m.level === "council" ? "council" : "state"];
  const items = Object.entries(bank).map(([k, v]) => [k, v[lang]]);
  const promise = mainProject(current.r.station);
  if (promise) items.unshift(["project", PROJECT_ASK[lang](promise.id)]);
  $("asks").innerHTML = items.map(([k, v], i) => `<label class="ask"><input type="checkbox" value="${k}" ${i < 2 ? "checked" : ""}> ${esc(v)}</label>`).join("");
  draft();
}

function draft() {
  const m = current.to[$("to").value];
  const picked = [...$("asks").querySelectorAll("input:checked")].map(x => x.value);
  if (!picked.length) { $("body").value = ""; $("copyEs").hidden = true; $("send").textContent = T("Choose at least one request.", "Elija al menos una petición."); return; }
  const atLarge = m.level === "council" && m.seat.startsWith("At");
  const summary = atLarge ? null : engine.districtSummary(m.level, m.district);
  const options = { level: m.level, member: m.name, district: m.district, report: current.r, summary, asks: picked,
    place: $("exact").checked ? current.label : "", name: $("name").value, story: $("story").value, atLarge };
  const d = draftEmail({ ...options, lang: $("mailLang").value });
  $("subject").value = d.subject; $("body").value = d.body;
  $("copyEs").hidden = !(lang === "es" && $("mailLang").value === "en");
  $("bodyEs").value = draftEmail({ ...options, lang: "es" }).body;
  links();
}

function links() {
  const m = current.to[$("to").value];
  const l = mailLinks(m.email, $("subject").value, $("body").value);
  const email = m.email ? `${l.mailto.length < 2000 ? `<a class="btn" href="${esc(l.mailto)}">${T("Open in my mail app", "Abrir en mi correo")}</a>` : ""}<a class="btn" target="_blank" rel="noopener" href="${esc(l.gmail)}">Gmail</a><a class="btn" target="_blank" rel="noopener" href="${esc(l.outlook)}">Outlook</a>`
    : `<span>${T("No office email is published yet. Copy the message and send it after January 12.", "Todavía no hay un correo publicado. Copie el mensaje y envíelo después del 12 de enero.")}</span>`;
  $("send").innerHTML = email + `<button id="copy">${T("Copy message", "Copiar mensaje")}</button>`;
  $("copy").onclick = () => navigator.clipboard.writeText(`${$("subject").value}\n\n${$("body").value}`).then(() => ($("copy").textContent = T("Copied", "Copiado")), () => ($("copy").textContent = T("Copy failed", "No se pudo copiar")));
}

function steps() {
  let p;
  try { p = incidentPlan({ where: $("where").value, tenure: $("tenure").value, date: $("date").value, today: today(), lang }, act.help); }
  catch (e) { $("steps").textContent = e.message; return; }
  const ul = a => `<ul>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ul>`;
  $("steps").innerHTML = `<h3>${T("Now", "Ahora")}</h3>${ul(p.now)}<h3>${T("Stay safe", "Protéjase")} (<a href="${act.help.safety.url}">CDC</a>)</h3>${ul(p.safety)}<h3>${T("Next", "Después")}</h3>${ul(p.next)}
  <h3>${T("Claim deadline", "Plazo para reclamar")}</h3><p>${esc(p.claimStatus)}</p><p class="warn">${esc(p.claimWarning)}</p>
  <p>${T("A notice needs:", "El aviso necesita:")}</p>${ul(p.needs)}<p>${T("Mail to", "Enviar por correo a")}: ${esc(act.help.claim.mail)}. ${T("Copy to", "Copia a")}: ${esc(act.help.claim.copy)}. <a href="${act.help.claim.url}">${T("City claim page", "Página de reclamos de la ciudad (en inglés)")}</a></p>`;
}

function programs() {
  const list = matchPrograms({ inCity: $("inCity").checked, owner: $("owner").checked, ami: Number($("ami").value), zip: $("zip").value.trim(), veteran: $("vet").checked, stormDamage: $("storm").checked }, act.help.programs, lang);
  $("programs").innerHTML = `<p>${esc(T(act.help.programsFinding, act.help.programsFinding_es))}</p>` + list.map(p => `<p><b>${p.mayQualify ? (p.open ? T("May qualify", "Puede calificar") : T("Fits, but not open", "Cumple, pero no está abierto")) : T("Does not appear to fit", "No parece cumplir")}</b>: <a href="${p.url}">${esc(p.name)}</a>, ${esc(p.phone)}. ${esc(p.status)}. ${esc(p.note)}${p.misses.length ? ` ${T("Requires", "Requiere")}: ${esc(p.misses.join("; "))}.` : ""}</p>`).join("");
}

const store = {
  get() { try { return JSON.parse(localStorage.getItem("sewerLog")) || []; } catch { return this.memory; } },
  set(v) { this.memory = v; try { localStorage.setItem("sewerLog", JSON.stringify(v)); } catch { /* kept in memory only */ } },
  memory: [],
};
const drawLog = () => { $("log").innerHTML = store.get().map(e => `<li>${esc(e.at)}: ${esc(e.text)}</li>`).join(""); };

const [b, a, promises] = await Promise.all(["check_data.json", "act_data.json", "feeds/promises.json"].map(u => fetch(u).then(r => { if (!r.ok) throw new Error(u); return r.json(); })))
  .catch(e => { $("facts").textContent = T("The data could not be loaded. Reload the page.", "No se pudieron cargar los datos. Vuelva a cargar la página."); throw e; });
base = b; act = a; engine = createEngine(base, act);
map = L.map("map").setView([29.76, -95.37], 10);
L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", { maxZoom: 16, attribution: "Tiles &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors" }).addTo(map);
layer = L.layerGroup().addTo(map);
window.htx3d?.(map, { title: "Take action in 3D", caption: "The spot you picked and the overflows around it." });
map.on("click", e => show(e.latlng.lat, e.latlng.lng, `${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`));
const search = () => {
  const q = $("q").value.trim();
  if (!q) return;
  fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&viewbox=-95.9,30.2,-94.9,29.4&bounded=1&q=" + encodeURIComponent(q))
    .then(r => r.json()).then(x => x.length ? show(+x[0].lat, +x[0].lon, q) : ($("facts").textContent = T("Address not found. Tap the map instead.", "No se encontró la dirección. Toque el mapa.")))
    .catch(() => ($("facts").textContent = T("Search failed. Tap the map instead.", "La búsqueda falló. Toque el mapa.")));
};
$("go").onclick = search;
$("q").onkeydown = e => { if (e.key === "Enter") search(); };
$("me").onclick = () => navigator.geolocation.getCurrentPosition(p => show(p.coords.latitude, p.coords.longitude, T("my location", "mi ubicación")), () => ($("facts").textContent = T("Location was not available. Tap the map instead.", "No se obtuvo la ubicación. Toque el mapa.")));
$("to").onchange = asks;
for (const id of ["asks", "name", "story", "exact", "mailLang"]) $(id).addEventListener("change", draft);
for (const id of ["subject", "body"]) $(id).addEventListener("input", links);
$("date").value = today(); $("date").max = today();
$("plan").onclick = steps;
for (const id of ["inCity", "owner", "ami", "zip", "vet", "storm"]) $(id).addEventListener("change", programs);
programs(); drawLog();
$("logAdd").onclick = () => { const text = $("logText").value.trim(); if (!text) return; store.set([...store.get(), { at: new Date().toLocaleString(T("en-US", "es-US")), text }]); $("logText").value = ""; drawLog(); };
$("logGet").onclick = () => { const u = URL.createObjectURL(new Blob([store.get().map(e => `${e.at}: ${e.text}`).join("\n")], { type: "text/plain" })); const x = Object.assign(document.createElement("a"), { href: u, download: "sewage evidence log.txt" }); x.click(); URL.revokeObjectURL(u); };
$("fu").onclick = () => { const f = followUp({ request: $("req").value, date: $("date").value, place: $("reqPlace").value, lang }); $("fuText").hidden = false; $("fuText").value = `${f.subject}\n\n${f.body}`; };
$("feed").innerHTML = base.districts.features.map(f => f.properties.DISTRICT).sort().map(d => `<option value="${d}">${T("District", "Distrito")} ${d}</option>`).join("");
const feed = () => ($("feedLink").href = `feeds/district-${$("feed").value}.xml`);
$("feed").onchange = feed; feed();
$("promises").innerHTML = `<p>${promises.items.length} ${T("consent decree projects need a follow-up question, reports through", "proyectos del decreto ameritan una pregunta de seguimiento (lista en inglés), informes hasta el")} ${esc(promises.asOf)}:</p><ul>${promises.items.map(i => `<li>${esc(i.title)}</li>`).join("")}</ul>`;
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
