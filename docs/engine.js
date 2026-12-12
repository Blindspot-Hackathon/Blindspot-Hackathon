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

const plural = (n, word) => `${n.toLocaleString("en-US")} ${word}${n === 1 ? "" : "s"}`;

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
      schools: act.schools.map(s => ({ name: s[0], miles: miles(lat, lon, s[1], s[2]) }))
        .filter(s => s.miles <= radius).sort((a, b) => a.miles - b.miles),
      dataThrough: { city: act.cityEnd, reports: act.reportsEnd },
    };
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
    schedule: "Tell me what work is scheduled for these overflows, with dates.",
    lateral: "Support a repair assistance fund for residents whose private sewer lines are failing.",
    publish: "Ask Houston Public Works to publish private-property overflows alongside its monthly reports.",
    ledger: "Ask for a public, project-by-project list of consent decree deadlines and their status.",
  },
  state: {
    lateral: "Support state funding that helps homeowners repair failing private sewer lines.",
    publish: "Support a requirement that cities report private-property sewage overflows along with public ones.",
    oversight: "Ask TCEQ how it checks Houston's progress under the 2021 consent decree.",
    meet: "Meet with residents in our district about repeated sewage overflows.",
  },
};

export const LEVELS = {
  council: "City Council Member",
  house: "State Representative",
  senate: "State Senator",
};

export function draftEmail({ level, member, district, report, summary, asks, place, name, story, atLarge }) {
  const bank = ASKS[level === "council" ? "council" : "state"];
  const chosen = asks.map(a => bank[a]).filter(Boolean);
  if (!chosen.length) throw new RangeError("Choose at least one request.");
  const title = LEVELS[level];
  const greeting = member ? `Dear ${title} ${member},` : `Dear ${title},`;
  const where = place || "my home";
  const local = report.total
    ? `City records show ${plural(report.total, "sewage overflow")} within a quarter mile of ${where} from ${PERIOD} (${report.publicSystem} on the public system, ${report.privateSystem} on private property).`
    : `City records show no sewage overflow within a quarter mile of ${where} from ${PERIOD}, but the problem reaches our wider district.`;
  const wide = summary
    ? ` In ${level === "council" ? "Council District" : level === "house" ? "House District" : "Senate District"} ${district}, city records show ${plural(summary.total, "overflow")}, of which ${summary.toDrainOrWater.toLocaleString("en-US")} entered a storm drain or reached water.`
    : "";
  const newer = report.newerPublic?.length
    ? ` The city's monthly reports list ${plural(report.newerPublic.length, "more public overflow")} there since then.`
    : "";
  const body = [
    greeting,
    atLarge ? "I am a Houston resident and I am writing about sewage overflows." : "I live in your district and I am writing about sewage overflows.",
    local + newer + wide,
    story ? story.trim() : "",
    "I ask you to:",
    chosen.map((c, i) => `${i + 1}. ${c}`).join("\n"),
    "Please reply with your position and next step.",
    `Thank you,\n${name || "[Your name]"}\n[Your address]`,
  ].filter(Boolean).join("\n\n");
  const subject = `Sewage overflows near ${place || "my home"}: request for action`;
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
  if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate) || Number.isNaN(d.getTime())) throw new RangeError("Enter the date as YYYY-MM-DD.");
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

export function incidentPlan({ where, tenure, date, today }, help) {
  const deadline = addDays(date, help.claim.days);
  if (date > today) throw new RangeError("The date cannot be in the future.");
  const daysLeft = Math.round((Date.parse(deadline) - Date.parse(today)) / 864e5);
  const now = [`Report it: ${help.report.city}. Write down the request number.`];
  if (where === "home") now.unshift("Stop using water, toilets and drains until the backup is cleared.");
  if (where === "water") now.push(`Also report it to the ${help.report.state}.`);
  else now.push(`If it is not dealt with, you can also call the ${help.report.state}.`);
  const who = where === "street" || where === "water"
    ? "Pipes in the public right-of-way are the responsibility of Houston Public Works."
    : "If the blockage is in the pipe on private property, the owner is generally responsible. If it is in the public main, Houston Public Works is. Ask the 311 crew which it was and write down the answer.";
  const next = [who];
  if (tenure === "rent") next.push("Tell your landlord in writing today, and keep a copy with the date.");
  next.push("Photograph the damage before and after cleanup. Keep receipts and get repair estimates.");
  return {
    now, safety: help.safety.steps, next, deadline, daysLeft,
    claimStatus: daysLeft < 0 ? "The 90-day notice period for this date has passed. Ask a lawyer or legal aid whether anything can still be done."
      : `If the city may be at fault, written notice is due by ${deadline} (${daysLeft} days left).`,
    claimWarning: help.claim.warning,
  };
}

export function matchPrograms(answers, programs) {
  return programs.map(p => {
    const r = p.rules, misses = [];
    if (r.inCity === true && !answers.inCity) misses.push("for City of Houston addresses");
    if (r.inCity === false && answers.inCity) misses.push("for addresses outside the city");
    if (r.owner && !answers.owner) misses.push("for owners who live in the home");
    if (r.maxAmi && !(answers.ami <= r.maxAmi)) misses.push(`income at or below ${r.maxAmi}% of area median`);
    if (r.veteran && !answers.veteran) misses.push("for veterans");
    if (r.zips && !r.zips.includes(answers.zip)) misses.push(`ZIP codes ${r.zips.join(", ")}`);
    if (r.stormDamage && !answers.stormDamage) misses.push("homes damaged by the 2024 storms");
    return { ...p, mayQualify: misses.length === 0, misses };
  }).sort((a, b) => (b.mayQualify && b.open) - (a.mayQualify && a.open) || b.mayQualify - a.mayQualify);
}

export function followUp({ request, date, place, outcome }) {
  return {
    subject: `Follow-up on 311 request ${request || "[number]"}`,
    body: `Hello,\n\nOn ${date} I reported sewage at ${place || "[address]"} (311 request ${request || "[number]"}). ${outcome || "The problem has not been resolved."}\n\nPlease tell me: was the cause in the public or private pipe, what was done, and what happens next?\n\nThank you,\n[Your name]`,
  };
}
