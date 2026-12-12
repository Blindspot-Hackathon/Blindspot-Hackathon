// The one place where facts, representatives, drafts and incident guidance are computed.
// Used by the web page and by the tests, so both see the same numbers.
export const RADIUS_MILES = 0.25;
export const PERIOD = "May 2021 through April 2026";

export function miles(a, b, c, d) {
  const r = Math.PI / 180, x = (d - b) * r * Math.cos((a + c) * r / 2), y = (c - a) * r;
  return Math.hypot(x, y) * 3958.8;
}

function inRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [c, d] = ring[j];
    if ((b > y) !== (d > y) && x < (c - a) * (y - b) / (d - b) + a) inside = !inside;
  }
  return inside;
}

function polygons(feature) {
  const g = feature.geometry;
  return g.type === "Polygon" ? [g.coordinates] : g.coordinates;
}

export function featureAt(collection, lat, lon) {
  return collection.features.find(f => polygons(f).some(
    p => inRing(lon, lat, p[0]) && !p.slice(1).some(hole => inRing(lon, lat, hole))));
}

function tally(points, causes) {
  const n = points.length;
  const pub = points.filter(p => p[3]).length;
  const byCause = {}, byYear = {};
  for (const p of points) {
    byCause[causes[p[5]]] = (byCause[causes[p[5]]] || 0) + 1;
    const year = Number(p[2].slice(0, 4)) - (Number(p[2].slice(5)) < 5 ? 1 : 0);
    byYear[year] = (byYear[year] || 0) + 1;
  }
  return {
    total: n, publicSystem: pub, privateSystem: n - pub,
    toDrainOrWater: points.filter(p => p[4] === 1 || p[4] === 2).length,
    lastMonth: points.reduce((m, p) => (p[2] > m ? p[2] : m), ""),
    topCauses: Object.entries(byCause).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 3),
    byYear,
  };
}

export function createEngine(base, act) {
  function validate(lat, lon) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat - 29.76) > 0.8 || Math.abs(lon + 95.37) > 0.9) {
      throw new RangeError("That spot is outside the Houston area.");
    }
  }

  function representatives(lat, lon) {
    validate(lat, lon);
    const seat = featureAt(base.districts, lat, lon)?.properties.DISTRICT ?? null;
    const council = act.council.filter(m => m.seat === seat || m.seat.startsWith("At-Large"));
    const state = chamber => {
      const d = featureAt(act[chamber], lat, lon)?.properties.district ?? null;
      return d ? { district: d, ...(act.members[chamber]?.[d] ?? { name: "", email: "" }) } : null;
    };
    return { councilDistrict: seat, council: seat ? council : [], house: state("house"), senate: state("senate") };
  }

  function report(lat, lon, radius = RADIUS_MILES) {
    validate(lat, lon);
    const near = base.points.filter(p => miles(lat, lon, p[0], p[1]) <= radius);
    const newer = act.recent.filter(p => miles(lat, lon, p[0], p[1]) <= radius);
    const area = featureAt(base.areas, lat, lon);
    const water = base.water.map(s => ({
      miles: miles(lat, lon, s[0], s[1]), name: s[2], date: s[3], value: s[4], samples: s[5], above: s[6],
    })).sort((a, b) => a.miles - b.miles)[0] ?? null;
    return {
      lat, lon, radius, ...tally(near, base.causes),
      newerPublic: newer.map(p => ({ date: p[2], cause: p[3], address: p[4] })),
      inCity: Boolean(featureAt(base.city, lat, lon)),
      area: area ? { name: area.properties.name, status: area.properties.status } : null,
      water,
      station: stationAt(lat, lon),
      schools: act.schools.map(s => ({ name: s[0], miles: miles(lat, lon, s[1], s[2]) }))
        .filter(s => s.miles <= radius).sort((a, b) => a.miles - b.miles),
      dataThrough: { city: act.cityEnd, reports: act.reportsEnd },
    };
  }

  function stationAt(lat, lon) {
    const f = featureAt(act.stations, lat, lon);
    return f ? { name: f.properties.name, projects: f.properties.projects } : null;
  }

  const cache = new Map();
  function districtSummary(kind, district) {
    const key = kind + district;
    if (!cache.has(key)) {
      const collection = kind === "council" ? base.districts : act[kind];
      const prop = kind === "council" ? "DISTRICT" : "district";
      const only = { features: collection.features.filter(f => f.properties[prop] === district) };
      if (!only.features.length) throw new RangeError(`No ${kind} district ${district}.`);
      cache.set(key, tally(base.points.filter(p => featureAt(only, p[0], p[1])), base.causes));
    }
    return cache.get(key);
  }

  return { report, representatives, districtSummary };
}

export const ASKS = {
  council: {
    schedule: { en: "Tell me what work is scheduled for these overflows, with dates.", es: "Dígame qué obras están programadas para estos desbordamientos, con fechas." },
    lateral: { en: "Support a repair assistance fund for residents whose private sewer lines are failing.", es: "Apoye un fondo de ayuda para residentes cuyas líneas privadas de alcantarillado están fallando." },
    publish: { en: "Ask Houston Public Works to publish private-property overflows alongside its monthly reports.", es: "Pida a Obras Públicas de Houston que publique los desbordamientos en propiedad privada junto con sus informes mensuales." },
    ledger: { en: "Ask for a public, project-by-project list of consent decree deadlines and their status.", es: "Pida una lista pública, proyecto por proyecto, de los plazos del decreto por consentimiento y su estado." },
  },
  state: {
    lateral: { en: "Support state funding that helps homeowners repair failing private sewer lines.", es: "Apoye fondos estatales que ayuden a los propietarios a reparar líneas privadas de alcantarillado que fallan." },
    publish: { en: "Support a requirement that cities report private-property sewage overflows along with public ones.", es: "Apoye que las ciudades deban reportar los desbordamientos en propiedad privada junto con los públicos." },
    oversight: { en: "Ask TCEQ how it checks Houston's progress under the 2021 consent decree.", es: "Pregunte a la TCEQ cómo verifica el avance de Houston bajo el decreto por consentimiento de 2021." },
    meet: { en: "Meet with residents in our district about repeated sewage overflows.", es: "Reúnase con los residentes de nuestro distrito sobre los desbordamientos repetidos." },
  },
};

export const PROJECT_ASK = {
  en: id => `Tell me what project ${id} changed here and how the city is checking that it worked.`,
  es: id => `Dígame qué cambió aquí el proyecto ${id} y cómo comprueba la ciudad que funcionó.`,
};

export const LEVELS = {
  council: { en: "City Council Member", es: "Concejal de la Ciudad" },
  house: { en: "State Representative", es: "Representante Estatal" },
  senate: { en: "State Senator", es: "Senador Estatal" },
};

const AREA = { council: { en: "Council District", es: "el Distrito Municipal" }, house: { en: "House District", es: "el Distrito de la Cámara" }, senate: { en: "Senate District", es: "el Distrito del Senado" } };

const count = (n, one, many) => `${n.toLocaleString("en-US")} ${n === 1 ? one : many}`;

// What the city's annual report says about one project. It does not say whether the work succeeded.
export function promiseText(station, project, lang = "en") {
  const { id, status, listed, late, page, url } = project;
  const done = status === "Complete";
  if (lang === "es") {
    const state = done
      ? `como terminado${late > 0 ? `, ${count(late, "mes", "meses")} después del primer plazo publicado (contando las prórrogas que encontramos)` : ""}`
      : `${status === "In Progress" ? "como en curso" : `como "${status}"`}, con la fecha ${listed}`;
    return `Este lugar está en el área de servicio de la estación de bombeo ${station}. El informe anual de la ciudad presenta el proyecto ${id} del decreto por consentimiento ${state}. Fuente (página ${page}): ${url}`;
  }
  const state = done
    ? `as complete${late > 0 ? `, ${count(late, "month", "months")} after the first deadline shown for it (allowing for extensions we found)` : ""}`
    : `${status === "In Progress" ? "as in progress" : `as "${status}"`}, with the date ${listed}`;
  return `This location is in the service area of the city's ${station} lift station. The city's annual report lists consent decree project ${id} ${state}. Source (page ${page}): ${url}`;
}

// The project most worth asking about: unfinished or late ones first.
export function mainProject(station) {
  if (!station?.projects.length) return null;
  const weight = p => (p.status !== "Complete" ? 1000 : 0) + p.late;
  return [...station.projects].sort((a, b) => weight(b) - weight(a) || a.id.localeCompare(b.id))[0];
}

export function draftEmail({ level, member, district, report, summary, asks, place, name, story, atLarge, lang = "en", project = true }) {
  const es = lang === "es";
  const bank = ASKS[level === "council" ? "council" : "state"];
  const promise = project ? mainProject(report.station) : null;
  const chosen = asks.map(a => (a === "project" ? promise && PROJECT_ASK[lang](promise.id) : bank[a]?.[lang])).filter(Boolean);
  if (!chosen.length) throw new RangeError(es ? "Elija al menos una petición." : "Choose at least one request.");
  const title = LEVELS[level][lang];
  const hello = es ? "Estimado/a" : "Dear";
  const greeting = member ? `${hello} ${title} ${member}:` : `${hello} ${title}:`;
  const where = place || (es ? "mi casa" : "my home");
  const n = report.total;
  const local = es
    ? (n ? `Los registros de la ciudad muestran ${count(n, "desbordamiento", "desbordamientos")} de aguas residuales a menos de un cuarto de milla de ${where}, de mayo de 2021 a abril de 2026 (${report.publicSystem} en el sistema público, ${report.privateSystem} en propiedad privada).`
         : `Los registros de la ciudad no muestran desbordamientos a menos de un cuarto de milla de ${where} de mayo de 2021 a abril de 2026, pero el problema llega a todo nuestro distrito.`)
    : (n ? `City records show ${count(n, "sewage overflow", "sewage overflows")} within a quarter mile of ${where} from ${PERIOD} (${report.publicSystem} on the public system, ${report.privateSystem} on private property).`
         : `City records show no sewage overflow within a quarter mile of ${where} from ${PERIOD}, but the problem reaches our wider district.`);
  const wide = !summary ? ""
    : es ? ` En ${AREA[level].es} ${district}, los registros muestran ${count(summary.total, "desbordamiento", "desbordamientos")}; ${summary.toDrainOrWater.toLocaleString("en-US")} llegaron a un drenaje pluvial o al agua.`
    : ` In ${AREA[level].en} ${district}, city records show ${count(summary.total, "overflow", "overflows")}, of which ${summary.toDrainOrWater.toLocaleString("en-US")} entered a storm drain or reached water.`;
  const m = report.newerPublic?.length || 0;
  const newer = !m ? ""
    : es ? ` Los informes mensuales de la ciudad registran después ${count(m, "desbordamiento público más", "desbordamientos públicos más")} en esa zona.`
    : ` The city's monthly reports list ${count(m, "more public overflow", "more public overflows")} there since then.`;
  const resident = es
    ? (atLarge ? "Soy residente de Houston y le escribo sobre los desbordamientos de aguas residuales." : "Vivo en su distrito y le escribo sobre los desbordamientos de aguas residuales.")
    : (atLarge ? "I am a Houston resident and I am writing about sewage overflows." : "I live in your district and I am writing about sewage overflows.");
  const body = [
    greeting, resident,
    local + newer + wide,
    promise ? promiseText(report.station.name, promise, lang) : "",
    story ? story.trim() : "",
    es ? "Le pido lo siguiente:" : "I ask you to:",
    chosen.map((c, i) => `${i + 1}. ${c}`).join("\n"),
    es ? "Por favor responda con su postura y el próximo paso." : "Please reply with your position and next step.",
    es ? `Gracias,\n${name || "[Su nombre]"}\n[Su dirección]` : `Thank you,\n${name || "[Your name]"}\n[Your address]`,
  ].filter(Boolean).join("\n\n");
  const subject = es ? `Desbordamientos de aguas residuales cerca de ${where}: solicitud de acción` : `Sewage overflows near ${where}: request for action`;
  return { subject, body };
}

// The resident sends from their own account. Nothing is sent by this site.
export function mailLinks(to, subject, body) {
  const s = encodeURIComponent(subject), b = encodeURIComponent(body), t = encodeURIComponent(to);
  return {
    mailto: `mailto:${to}?subject=${s}&body=${b}`,
    gmail: `https://mail.google.com/mail/?view=cm&fs=1&to=${t}&su=${s}&body=${b}`,
    outlook: `https://outlook.office.com/mail/deeplink/compose?to=${t}&subject=${s}&body=${b}`,
  };
}

export function addDays(isoDate, days) {
  const d = new Date(isoDate + "T00:00:00Z");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate) || Number.isNaN(d.getTime())) throw new RangeError("YYYY-MM-DD");
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

export function incidentPlan({ where, tenure, date, today, lang = "en" }, help) {
  const es = lang === "es", L = (a, b) => (es ? b : a);
  const deadline = addDays(date, help.claim.days);
  if (date > today) throw new RangeError(L("The date cannot be in the future.", "La fecha no puede ser futura."));
  const daysLeft = Math.round((Date.parse(deadline) - Date.parse(today)) / 864e5);
  const state = L(help.report.state, "línea de quejas ambientales de la TCEQ, 888-777-3186");
  const city = L(help.report.city, "311 o 713-837-0311");
  const now = [L(`Report it: ${city}. Write down the request number.`, `Repórtelo: ${city}. Anote el número de solicitud.`)];
  if (where === "home") now.unshift(L("Stop using water, toilets and drains until the backup is cleared.", "No use agua, inodoros ni desagües hasta que se destape."));
  if (where === "water") now.push(L(`Also report it to the ${state}.`, `Repórtelo también a la ${state}.`));
  else now.push(L(`If it is not dealt with, you can also call the ${state}.`, `Si no lo atienden, también puede llamar a la ${state}.`));
  const who = where === "street" || where === "water"
    ? L("Pipes in the public right-of-way are the responsibility of Houston Public Works.", "Las tuberías en la vía pública son responsabilidad de Obras Públicas de Houston.")
    : L("If the blockage is in the pipe on private property, the owner is generally responsible. If it is in the public main, Houston Public Works is. Ask the 311 crew which it was and write down the answer.",
        "Si la obstrucción está en la tubería dentro de la propiedad privada, por lo general responde el propietario. Si está en la tubería principal pública, responde Obras Públicas de Houston. Pregunte a la cuadrilla del 311 cuál fue y anote la respuesta.");
  const next = [who];
  if (tenure === "rent") next.push(L("Tell your landlord in writing today, and keep a copy with the date.", "Avise hoy por escrito a su arrendador y guarde una copia con la fecha."));
  next.push(L("Photograph the damage before and after cleanup. Keep receipts and get repair estimates.", "Tome fotos del daño antes y después de limpiar. Guarde recibos y pida presupuestos de reparación."));
  return {
    now, safety: es ? help.safety.steps_es : help.safety.steps, next, deadline, daysLeft,
    claimStatus: daysLeft < 0
      ? L("The 90-day notice period for this date has passed. Ask a lawyer or legal aid whether anything can still be done.", "El plazo de 90 días para esta fecha ya venció. Pregunte a un abogado o a ayuda legal si todavía se puede hacer algo.")
      : L(`If the city may be at fault, written notice is due by ${deadline} (${daysLeft} days left).`, `Si la ciudad pudiera ser responsable, el aviso por escrito vence el ${deadline} (quedan ${daysLeft} días).`),
    claimWarning: es ? help.claim.warning_es : help.claim.warning,
    needs: es ? help.claim.needs_es : help.claim.needs,
  };
}

export function matchPrograms(answers, programs, lang = "en") {
  const es = lang === "es", L = (a, b) => (es ? b : a);
  return programs.map(p => {
    const r = p.rules, misses = [];
    if (r.inCity === true && !answers.inCity) misses.push(L("for City of Houston addresses", "direcciones dentro de la Ciudad de Houston"));
    if (r.inCity === false && answers.inCity) misses.push(L("for addresses outside the city", "direcciones fuera de la ciudad"));
    if (r.owner && !answers.owner) misses.push(L("for owners who live in the home", "propietarios que viven en la casa"));
    if (r.maxAmi && !(answers.ami <= r.maxAmi)) misses.push(L(`income at or below ${r.maxAmi}% of area median`, `ingreso de hasta ${r.maxAmi}% de la mediana del área`));
    if (r.veteran && !answers.veteran) misses.push(L("for veterans", "veteranos"));
    if (r.zips && !r.zips.includes(answers.zip)) misses.push(L(`ZIP codes ${r.zips.join(", ")}`, `códigos postales ${r.zips.join(", ")}`));
    if (r.stormDamage && !answers.stormDamage) misses.push(L("homes damaged by the 2024 storms", "casas dañadas por las tormentas de 2024"));
    return { ...p, status: es ? p.status_es : p.status, note: es ? p.note_es : p.note, mayQualify: misses.length === 0, misses };
  }).sort((a, b) => (b.mayQualify && b.open) - (a.mayQualify && a.open) || b.mayQualify - a.mayQualify);
}

export function followUp({ request, date, place, outcome, lang = "en" }) {
  if (lang === "es") {
    return {
      subject: `Seguimiento a la solicitud 311 ${request || "[número]"}`,
      body: `Hola:\n\nEl ${date} reporté aguas residuales en ${place || "[dirección]"} (solicitud 311 ${request || "[número]"}). ${outcome || "El problema no se ha resuelto."}\n\nPor favor dígame: ¿la causa estaba en la tubería pública o en la privada, qué se hizo y qué sigue?\n\nGracias,\n[Su nombre]`,
    };
  }
  return {
    subject: `Follow-up on 311 request ${request || "[number]"}`,
    body: `Hello,\n\nOn ${date} I reported sewage at ${place || "[address]"} (311 request ${request || "[number]"}). ${outcome || "The problem has not been resolved."}\n\nPlease tell me: was the cause in the public or private pipe, what was done, and what happens next?\n\nThank you,\n[Your name]`,
  };
}

// Outside city service: who the public maps show as the sewer provider, the utility district and the county commissioner.
export function outsideService(cover, lat, lon) {
  const sewer = featureAt(cover.sewer, lat, lon)?.properties.name ?? null;
  const district = featureAt(cover.districts, lat, lon)?.properties.name ?? null;
  const precinct = featureAt(cover.precincts, lat, lon)?.properties.precinct ?? null;
  const known = [sewer, district].map(n => n && cover.operators[n.toUpperCase()]).find(Boolean) ?? null;
  return {
    sewer, district,
    operator: known ? { name: known[0], phone: known[1] } : null,
    commissioner: precinct ? { precinct, name: cover.commissioners[precinct][0], url: cover.commissioners[precinct][1] } : null,
  };
}
