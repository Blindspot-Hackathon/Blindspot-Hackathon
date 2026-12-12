import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { createEngine, featureAt, draftEmail, mailLinks, ASKS, addDays, incidentPlan, matchPrograms } from "../docs/engine.js";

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
    assert.ok(d.body.includes(summary.total.toLocaleString("en-US")));
    assert.ok(d.body.includes(member.name));
    assert.ok(!d.body.includes("29.7160"), "location is only included when the resident asks");
    assert.ok(mailLinks(member.email, d.subject, d.body).mailto.length < 2000, `${level} link too long`);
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
