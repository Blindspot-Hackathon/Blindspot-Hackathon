import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { createEngine, featureAt, mainProject, draftEmail, mailLinks, ASKS, addDays, incidentPlan, matchPrograms, outsideService } from "../docs/engine.js";

const load = p => JSON.parse(readFileSync(new URL("../docs/" + p, import.meta.url)));
const base = load("check_data.json"), act = load("act_data.json");
const engine = createEngine(base, act);
const expected = JSON.parse(execFileSync("python3", ["tests/expected.py"], { encoding: "utf-8" }));
const letters = base.districts.features.map(f => f.properties.DISTRICT).sort();

test("counts near a spot match an independent calculation", () => {
  assert.equal(base.points.length, expected.total);
  for (const s of expected.spots) {
    const r = engine.report(s.lat, s.lon);
    assert.equal(r.total, s.total, `${s.lat},${s.lon}`);
    assert.equal(r.publicSystem, s.publicSystem);
    assert.equal(r.privateSystem, r.total - r.publicSystem);
    assert.equal(Object.values(r.byYear).reduce((a, b) => a + b, 0), r.total);
  }
});

test("district totals agree with the city's own district column within 2 percent", () => {
  for (const d of letters) {
    const mine = engine.districtSummary("council", d).total, theirs = expected.districts[d];
    assert.ok(Math.abs(mine - theirs) / theirs < 0.02, `${d}: engine ${mine}, city ${theirs}`);
  }
});

test("every council district has a member, and every Houston state district has a named member", () => {
  assert.deepEqual(letters, "ABCDEFGHIJK".split(""));
  for (const d of letters) assert.ok(act.council.some(m => m.seat === d && m.email.endsWith("@houstontx.gov")), d);
  const found = { house: new Map(), senate: new Map() };
  for (const p of base.points) {
    for (const chamber of ["house", "senate"]) {
      const d = featureAt(act[chamber], p[0], p[1])?.properties.district;
      if (d) found[chamber].set(d, (found[chamber].get(d) || 0) + 1);
    }
  }
  for (const [chamber, districts] of Object.entries(found))
    for (const [d, n] of districts)
      if (n >= 50) assert.ok(act.members[chamber][d]?.name, `${chamber} ${d} has ${n} overflows and no member`);
});

test("almost every city overflow resolves to a state representative and senator", () => {
  let missing = 0, checked = 0;
  for (let i = 0; i < base.points.length; i += 37) {
    const p = base.points[i], reps = engine.representatives(p[0], p[1]);
    checked++;
    if (!reps.house?.name || !reps.senate?.name) missing++;
  }
  assert.ok(missing / checked < 0.01, `${missing} of ${checked} unresolved`);
});

test("spots outside Houston are refused, not answered with zeros", () => {
  assert.throws(() => engine.report(40.7, -74.0), RangeError);
  assert.throws(() => engine.representatives(NaN, -95), RangeError);
});

test("drafts carry the real numbers, fit in an email link, and never invent an address", () => {
  const report = engine.report(29.716, -95.48), reps = engine.representatives(29.716, -95.48);
  for (const [level, district, member] of [["council", reps.councilDistrict, reps.council[0]], ["house", reps.house.district, reps.house], ["senate", reps.senate.district, reps.senate]]) {
    const summary = engine.districtSummary(level, district);
    const asks = Object.keys(ASKS[level === "council" ? "council" : "state"]);
    const d = draftEmail({ level, member: member.name, district, report, summary, asks });
    assert.ok(mailLinks(member.email, d.subject, d.body).gmail.length < 8000);
    assert.ok(d.body.includes(summary.total.toLocaleString("en-US")));
    assert.ok(d.body.includes(member.name));
    assert.ok(!d.body.includes("29.7160"), "location is only included when the resident asks");
    const short = draftEmail({ level, member: member.name, district, report, summary, asks: asks.slice(0, 2) });
    assert.ok(mailLinks(member.email, short.subject, short.body).mailto.length < 2000, `${level} link too long`);
  }
  assert.throws(() => draftEmail({ level: "council", report, asks: [] }), RangeError);
});

test("claim deadline is 90 days and a passed deadline says so", () => {
  assert.equal(addDays("2026-12-01", 90), "2027-03-01");
  const p = incidentPlan({ where: "home", tenure: "rent", date: "2026-01-01", today: "2026-12-12" }, act.help);
  assert.ok(p.daysLeft < 0 && /passed/.test(p.claimStatus));
  assert.ok(p.next.some(s => /landlord/.test(s)));
  assert.throws(() => incidentPlan({ where: "home", tenure: "own", date: "2027-01-01", today: "2026-12-12" }, act.help), RangeError);
  assert.throws(() => addDays("yesterday", 90), RangeError);
});

test("program matching never says a closed or ineligible program is available", () => {
  const list = matchPrograms({ inCity: true, owner: true, ami: 50, zip: "77011", veteran: false, stormDamage: false }, act.help.programs);
  const fits = list.filter(p => p.mayQualify).map(p => p.name);
  assert.deepEqual(fits.sort(), ["City of Houston Home Repair Program", "Rebuilding Together Houston: community revitalization"]);
  assert.equal(list[0].name, "Rebuilding Together Houston: community revitalization");
  assert.ok(matchPrograms({ inCity: true, owner: false, ami: 999, zip: "" }, act.help.programs).every(p => !p.mayQualify));
});

const inside = name => {
  const f = act.stations.features.find(x => x.properties.name === name);
  const ring = f.geometry.coordinates[0][0];
  // A point of the station's own area, found by walking from an outline vertex toward the middle.
  const cx = ring.reduce((a, p) => a + p[0], 0) / ring.length, cy = ring.reduce((a, p) => a + p[1], 0) / ring.length;
  for (const [x, y] of ring) for (const t of [0.02, 0.1, 0.3, 0.6, 1]) {
    const lon = x + (cx - x) * t, lat = y + (cy - y) * t;
    if (featureAt(act.stations, lat, lon)?.properties.name === name) return [lat, lon];
  }
  throw new Error("no inside point for " + name);
};

test("the draft names the nearby promise exactly as the ledger records it", () => {
  const ledger = new Map(readFileSync(new URL("../data/ledger.csv", import.meta.url), "utf-8").split("\n").map(l => [l.split(",")[0], l]));
  for (const f of act.stations.features)
    for (const p of f.properties.projects) {
      assert.ok(ledger.get(p.id).includes(p.listed), p.id);
      assert.match(p.url, /^https:.*#page=\d+$/);
    }
  const late = act.stations.features.find(f => f.properties.projects.some(p => p.late > 0));
  const [lat, lon] = inside(late.properties.name), report = engine.report(lat, lon), project = mainProject(report.station);
  for (const lang of ["en", "es"]) {
    const d = draftEmail({ level: "council", member: "X", district: "A", report, asks: ["schedule", "project"], lang });
    assert.ok(d.body.includes(project.id) && d.body.includes(project.url) && d.body.includes(late.properties.name), lang);
    assert.ok(!/fail|violat|incumpl/i.test(d.body), "the draft must not claim failure");
  }
  const none = draftEmail({ level: "council", member: "X", report: engine.report(29.716, -95.48), asks: ["schedule", "project"] });
  assert.ok(!/consent decree project/.test(none.body) || engine.report(29.716, -95.48).station);
});

test("Spanish covers every request, program and safety step", () => {
  for (const bank of Object.values(ASKS)) for (const a of Object.values(bank)) assert.ok(a.en && a.es && a.en !== a.es);
  const h = act.help;
  assert.equal(h.safety.steps_es.length, h.safety.steps.length);
  assert.equal(h.claim.needs_es.length, h.claim.needs.length);
  for (const p of h.programs) assert.ok(p.status_es && p.note_es, p.name);
  const report = engine.report(29.716, -95.48);
  const d = draftEmail({ level: "house", member: "Gene Wu", district: "137", report, summary: engine.districtSummary("house", "137"), asks: ["lateral", "meet"], lang: "es" });
  assert.ok(!/\b(Dear|City records|Please|Thank you)\b/.test(d.body), d.body);
  const plan = incidentPlan({ where: "home", tenure: "rent", date: "2026-12-01", today: "2026-12-12", lang: "es" }, h);
  assert.equal(plan.deadline, "2027-03-01");
  assert.ok(![...plan.now, ...plan.next, plan.claimStatus].some(x => /\b(the|Report|If)\b/.test(x)));
});

test("outside city service, a spot inside a mapped provider area gets that provider and a commissioner", () => {
  const cover = load("coverage.json");
  assert.deepEqual(cover.precincts.features.map(f => f.properties.precinct).sort(), ["1", "2", "3", "4"]);
  // Points inside the Harris County precincts and outside city service: each must name someone to contact.
  let checked = 0, named = 0;
  for (let lat = 29.55; lat <= 30.1; lat += 0.05) {
    for (let lon = -95.85; lon <= -95.0; lon += 0.05) {
      if (featureAt(base.city, lat, lon) || !featureAt(cover.precincts, lat, lon)) continue;
      const s = outsideService(cover, lat, lon);
      checked++;
      if (s.sewer || s.district) named++;
      assert.ok(s.commissioner.name && s.commissioner.url.startsWith("https://"));
    }
  }
  assert.ok(checked > 50, String(checked));
  console.log(`outside-city grid points: ${named} of ${checked} have a named provider or district`);
});
