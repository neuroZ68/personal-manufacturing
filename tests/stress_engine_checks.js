/* The stress test of a "try it" page against beams that can be worked out on paper.

   node tests/stress_engine_checks.js          one JSON line per check: {what, got, want, allowed, unit, ok}

   test_try_it.py runs this, and compares a real part with CalculiX besides. */
"use strict";
const path = require("path"), A = path.join(__dirname, "../skills/personal-manufacturing/assets/");
const S = require(A+"stress-engine.js"), E = require(A+"try-engine.js");
const box = (x, y, z) => { const s = E.shapeMesh({kind: "box", half: [x/2, y/2, z/2]}); return {V: s.V, I: s.I}; };
const check = (what, got, want, share, unit = "", least = 0) => { const allowed = Math.max(least, Math.abs(want)*share); console.log(JSON.stringify({what, got, want, allowed, unit, ok: Math.abs(got-want) <= allowed})); };
const end = (axis, at) => ({plane: {point: axis.map(v => v*at), normal: axis, within: 0.01}});
const L = 100, b = 10, h = 8, F = 10, X = [1, 0, 0], material = {E: 2000, poisson: 0.35, strength: 40, print_up: {flat: [0, 0, 1], standing: X}};
const solve = (loads, hold = {name: "wall", where: end(X, -50)}, budget = 40000) => S.run(S.examine(box(L, b, h), {material, holds: [hold], loads, away_mm: 10}, null, budget));
{
  const r = solve([{name: "tip", where: end(X, 50), force: [0, 0, -F]}]).result, I = b*h**3/12, G = material.E/2.7, s = F*90*h/2/I;
  check("a beam held at one end sinks at the tip", r.along[0], F*L**3/(3*material.E*I)+F*L/(5/6*G*b*h), 0.015, "mm");
  check("its bending stress 10 mm from the wall", r.von_mises.value, s, 0.03, "MPa"); check("its safety factor", r.factor, 40/s, 0.03);
  check("the pull between layers when printed standing", r.layers[1].pull.value, s, 0.03, "MPa"); check("the wall pushes back", r.reactions[0].force[2], F, 0.001, "N");
}
{ // turning and scaling a load afterwards gives what solving afresh gives
  const load = {name: "tip", where: end(X, 50), force: [0, 0, -F]}, g = S.examine(box(L, b, h), {material, holds: [{name: "wall", where: end(X, -50)}], loads: [load], away_mm: 10}, null, 12000), one = S.run(g).study;
  const F2 = [[3, 14, -6]], p = one.prepare(F2); while (!p.next().done); const quick = one.judge(F2, one.mix(F2)), fresh = S.run(S.examine(box(L, b, h), {material, holds: [{name: "wall", where: end(X, -50)}], loads: [{...load, force: F2[0]}], away_mm: 10}, null, 12000)).result;
  check("a turned load, answered at once: largest stress", quick.von_mises.value, fresh.von_mises.value, 0.001, "MPa"); check("and movement", quick.moves.value, fresh.moves.value, 0.001, "mm");
}
{
  const r = solve([{name: "pull", where: end(X, 50), force: [400, 0, 0]}]).result; check("a bar pulled lengthways carries force over area", r.von_mises.value, 400/(b*h), 0.02, "MPa"); check("and grows longer by", r.along[0], 400*L/(material.E*b*h), 0.02, "mm");
}
for (const [name, squeeze, all, more, apart] of [["a clamp that pulls the same way", 800, 40/15, 6, (40/3-10)/5], ["a clamp that presses against it", -800, 40/5, 10, (40/3+10)/5]]) {   // 10 MPa always there, 5 MPa on top
  const r = solve([{name: "clamp", where: end(X, 50), force: [squeeze, 0, 0], steady: true}, {name: "pull", where: end(X, 50), force: [400, 0, 0]}], undefined, 12000).result;
  check(name+": everything together", r.factor, all, 0.03); check(name+": how often the pull fits on top", r.takes.times, more, 0.03); check(name+": printed standing", r.layers[1].takes.times, apart, 0.04); check(name+": the clamp by itself", r.steady.factor, 4, 0.03);
  check(name+": the least of them counts", r.layers[1].least.factor, Math.min(all, more, 4, apart, (40/3)/Math.max(1e-9, squeeze/80+5)), 0.04);
}
