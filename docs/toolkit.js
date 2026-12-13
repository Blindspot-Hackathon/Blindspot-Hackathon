import { ASKS, addDays } from "./engine.js";

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const today = new Date().toLocaleDateString("en-CA", { timeZone: "America/Chicago" });
const n = x => x.toLocaleString("en-US");
const titled = s => s.toLowerCase().replace(/(^|[\s\-\/(])\p{L}/gu, m => m.toUpperCase());
const blank = (v, length = 24) => v.trim() || "_".repeat(length);
const longDate = (iso, lang = "en") => new Date(`${iso}T12:00:00Z`).toLocaleDateString(lang === "es" ? "es-US" : "en-US", { dateStyle: "long", timeZone: "UTC" });

const data = await fetch("toolkit_data.json").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .catch(e => { document.body.insertAdjacentHTML("beforeend", "<p class='warn'>The data could not be loaded. Reload the page.</p>"); throw e; });

function print(section) {
  for (const s of document.querySelectorAll("section")) s.classList.toggle("printing", s.id === section);
  window.print();
}

// Door flyer
function qrSvg(rows) {
  const d = rows.map((row, y) => [...row].map((c, x) => (c === "1" ? `M${x} ${y}h1v1h-1z` : "")).join("")).join("");
  return `<svg viewBox="0 0 ${rows.length} ${rows.length}" role="img" aria-label="QR code" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#fff"/><path d="${d}" fill="#000"/></svg>`;
}
const FLYER = {
  en: {
    head: "Sewage on your street or in your home?", recorded: h => `sewage overflows were recorded in ${h}, ${data.period}.`,
    split: h => `${n(h.private)} began on private property. ${n(h.public)} were in city pipes.`,
    steps: ["Keep children and pets away. Do not touch the water.", "Call 311 or 713-837-0311. Write down the request number.", "Take photos and note the date and time.", "If your property was damaged, the city requires a notarized written notice within 90 days. Payment is not guaranteed."],
    scan: "Scan to see the record near you, write your representatives, and find repair help.",
    foot: "Made by students from public City of Houston records. This is not a city notice.",
  },
  es: {
    head: "¿Aguas residuales en su calle o en su casa?", recorded: h => `desbordamientos de aguas residuales registrados en ${h}, de mayo de 2021 a abril de 2026.`,
    split: h => `${n(h.private)} empezaron en propiedad privada. ${n(h.public)} fueron en tubería de la ciudad.`,
    steps: ["Aleje a los niños y las mascotas. No toque el agua.", "Llame al 311 o al 713-837-0311. Anote el número de solicitud.", "Tome fotos y apunte la fecha y la hora.", "Si hubo daños en su propiedad, la ciudad exige un aviso escrito y notariado dentro de 90 días. El pago no está garantizado."],
    scan: "Escanee para ver el registro cerca de usted, escribir a sus representantes y buscar ayuda para reparaciones.",
    foot: "Hecho por estudiantes con registros públicos de la Ciudad de Houston. No es un aviso de la ciudad.",
  },
};
function flyer() {
  const name = $("hood").value, h = data.hoods[name], lang = $("flyLang").value, t = FLYER[lang];
  $("sheet").lang = lang;
  $("sheet").innerHTML = `<h3>${t.head}</h3><div class="count">${n(h.total)}</div><p><b>${esc(t.recorded(titled(name)))}</b> ${t.split(h)}</p><ol>${t.steps.map(s => `<li>${s}</li>`).join("")}</ol><div class="foot">${qrSvg(lang === "es" ? h.qrEs : h.qr)}<div><p><b>${t.scan}</b></p><p class="note">${t.foot}</p></div></div>`;
}
$("hood").innerHTML = Object.keys(data.hoods).sort().map(h => `<option value="${esc(h)}">${esc(titled(h))} (${n(data.hoods[h].total)})</option>`).join("");
$("hood").onchange = $("flyLang").onchange = flyer;
$("flyPrint").onclick = () => print("s-flyer");
flyer();

// Damage notice
$("claimWarn").innerHTML = `${esc(data.claim.warning)} <a href="${esc(data.claim.url)}" target="_blank" rel="noopener">City claim instructions</a>. This is not legal advice.`;
function letter() {
  const v = id => $(id).value, date = v("cDate");
  if (date) {
    const due = addDays(date, data.claim.days);
    $("deadline").innerHTML = due < today
      ? `<b class="warn">The ${data.claim.days}-day notice period ended on ${longDate(due)}.</b> Ask a lawyer or legal aid group whether anything can still be done.`
      : `Deliver the notarized notice by <b>${longDate(due)}</b>.`;
  } else $("deadline").textContent = "Enter the date of damage to see your deadline.";
  const prior = v("cPrior").trim().toLowerCase() === "same" ? "The same as my current address" : blank(v("cPrior"), 50);
  $("letter").textContent = `${longDate(today)}

${data.claim.mail.replace(/, P\.O\./, "\nP.O.").replace("City of Houston, ", "City of Houston\n")}
Copy: ${data.claim.copy}

NOTICE OF CLAIM

To the City of Houston:

I give written notice of property damage from a sewage overflow or backup.

Name: ${blank(v("cName"))}
Phone: ${blank(v("cPhone"), 16)}
Current address: ${blank(v("cAddr"), 50)}
Addresses in the six months before: ${prior}
Date of damage: ${date ? longDate(date) : blank("")}
Place: ${blank(v("cWhere"), 50)}

How it happened and the extent of the damage:
${v("cHow").trim() || "_".repeat(70) + "\n" + "_".repeat(70) + "\n" + "_".repeat(70)}

Amount of damage: $${blank(v("cAmount").replace(/^\$/, ""), 12)}
Amount I would accept to settle: $${blank(v("cSettle").replace(/^\$/, ""), 12)}
Witnesses: ${blank(v("cWitness"), 50)}

Enclosed: repair estimates (three) and photographs.

Signature: ______________________________

THE STATE OF TEXAS, COUNTY OF ______________
Sworn to and subscribed before me on ______________ by ______________________________.

Notary signature and seal: ______________________________`;
}
for (const id of ["cName", "cPhone", "cAddr", "cPrior", "cDate", "cWhere", "cHow", "cAmount", "cSettle", "cWitness"]) $(id).oninput = letter;
$("cDate").max = today;
$("claimPrint").onclick = () => print("s-claim");
$("claimCopy").onclick = async () => { await navigator.clipboard.writeText($("letter").textContent); $("claimCopy").textContent = "Copied"; };
letter();

// Public comment
const ASK_KEYS = Object.keys(ASKS.council);
function statement() {
  const k = $("cd").value, d = data.districts[k], lang = $("comLang").value, ask = ASKS.council[$("comAsk").value][lang], story = $("comStory").value.trim();
  $("statement").value = lang === "es"
    ? `Buenas tardes, alcalde y miembros del Concejo. Me llamo ______ y vivo en el Distrito ${k}.

Entre mayo de 2021 y abril de 2026, los registros de la ciudad muestran ${n(d.total)} desbordamientos de aguas residuales en el Distrito ${k}. ${n(d.public)} fueron en el sistema de la ciudad y ${n(d.private)} en propiedad privada. ${n(d.water)} llegaron a un drenaje pluvial o al agua.
${story ? `\n${story}\n` : ""}
La ciudad tiene un decreto federal para arreglar su sistema de alcantarillado. Los vecinos necesitan ver qué se prometió, qué se ha hecho y qué falta, sin tener que leer informes de cientos de páginas.

Hoy pido lo siguiente: ${ask}

Gracias.`
    : `Good afternoon, Mayor and Council Members. My name is ______ and I live in District ${k}.

From May 2021 to April 2026, city records show ${n(d.total)} sewage overflows in District ${k}. ${n(d.public)} were in the city system and ${n(d.private)} were on private property. ${n(d.water)} entered a storm drain or reached water.
${story ? `\n${story}\n` : ""}
The city is under a federal consent decree to fix its sewer system. Residents need to see what was promised, what has been done and what is left, without reading reports hundreds of pages long.

Today I am asking for this: ${ask}

Thank you.`;
}
$("cd").innerHTML = Object.keys(data.districts).map(k => `<option value="${k}">District ${k} (${esc(data.districts[k].member)})</option>`).join("");
$("comAsk").innerHTML = ASK_KEYS.map(k => `<option value="${k}">${esc(ASKS.council[k].en.slice(0, 80))}</option>`).join("");
for (const id of ["cd", "comLang", "comAsk", "comStory"]) $(id).oninput = statement;
const s = data.signup;
$("signup").innerHTML = `<b>To speak:</b> public session is Tuesday at 2:00 p.m. (5:00 p.m. on the last Tuesday of the month). Sign up by 3:00 p.m. the Monday before: call <a href="tel:+1${s.phone.replace(/-/g, "")}">${s.phone}</a>, email <a href="mailto:${s.email}">${s.email}</a>, or use the <a href="${s.url}" target="_blank" rel="noopener">city's sign-up page</a>. Give your name, address with ZIP, phone and a subject of up to ten words, such as "Sewage overflows and follow-through". Checked ${longDate(s.checked)}.`;
statement();

// 311 reminder
$("rDate").value = addDays(today, 7); $("rDate").min = today;
$("ics").onclick = () => {
  const num = $("rNum").value.trim(), addr = $("rAddr").value.trim(), date = $("rDate").value;
  if (!date) { $("rNote").textContent = "Choose a date first."; return; }
  const clean = x => x.replace(/\\/g, "\\\\").replace(/([,;])/g, "\\$1").replace(/\r?\n/g, "\\n");
  const day = d => d.replace(/-/g, "");
  const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Houston sewer follow-through//EN", "BEGIN:VEVENT",
    `UID:${day(date)}-${Date.now()}@sewer-follow-through`, `DTSTAMP:${new Date().toISOString().replace(/[-:]|\.\d{3}/g, "")}`,
    `DTSTART;VALUE=DATE:${day(date)}`, `DTEND;VALUE=DATE:${day(addDays(date, 1))}`,
    `SUMMARY:${clean(`Follow up on 311 sewage report${num ? ` ${num}` : ""}`)}`,
    `DESCRIPTION:${clean(`Call 311 or 713-837-0311 and ask for the status${num ? ` of request ${num}` : ""}${addr ? ` at ${addr}` : ""}. Write down the answer.`)}`,
    "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", "DESCRIPTION:Follow up on 311", "END:VALARM", "END:VEVENT", "END:VCALENDAR", ""].join("\r\n");
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
  Object.assign(document.createElement("a"), { href: url, download: "311 follow up.ics" }).click();
  URL.revokeObjectURL(url);
};

// Heavy rain
const r = data.rain;
$("rainText").innerHTML = `<p>On days when more than ${r.inches} inches of rain fell over that day and the day before, the city system averaged <b>${r.all.heavy}</b> overflows citywide (${r.all.heavyDays} days). On days after two dry days it averaged <b>${r.all.dry}</b> (${r.all.dryDays} days), ${data.period}.</p><p class="note">The pattern holds in both halves of the period (${r.first.heavy} against ${r.first.dry}, then ${r.second.heavy} against ${r.second.dry}). The heavy-day samples are small. This does not predict where an overflow will happen, and private-property overflows did not rise the same way.</p>`;
async function forecast() {
  const point = await fetch("https://api.weather.gov/points/29.7604,-95.3698").then(x => x.json());
  const grid = await fetch(point.properties.forecastGridData).then(x => x.json());
  const from = Date.now(), to = from + 48 * 3600e3;
  let mm = 0, covered = 0;
  for (const v of grid.properties.quantitativePrecipitation.values) {
    const [start, duration] = v.validTime.split("/"), m = duration.match(/^P(?:(\d+)D)?(?:T(?:(\d+)H)?)?/);
    const a = Date.parse(start), b = a + ((+m[1] || 0) * 24 + (+m[2] || 0)) * 3600e3, overlap = Math.min(b, to) - Math.max(a, from);
    if (overlap > 0 && v.value != null) { mm += v.value * overlap / (b - a); covered += overlap; }
  }
  if (!covered) throw new Error("no forecast");
  const inches = mm / 25.4;
  $("forecast").innerHTML = `<b>National Weather Service forecast for central Houston, next 48 hours: ${inches.toFixed(1)} inches.</b> ` + (inches > r.inches
    ? "That is in the range where city-system overflows have run higher. Check low spots and known repeat addresses, and report overflows to 311."
    : `That is below the ${r.inches}-inch level above.`);
}
forecast().catch(() => { $("forecast").innerHTML = 'The forecast could not be loaded. See <a href="https://www.weather.gov/hgx/" target="_blank" rel="noopener">the National Weather Service Houston page</a>.'; });

$("cases").innerHTML = Object.keys(data.districts).map(k => `<a href="case-${k}.html">District ${k}</a>`).join(" · ");
if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)).replace(/\s/g, ""))?.scrollIntoView();
