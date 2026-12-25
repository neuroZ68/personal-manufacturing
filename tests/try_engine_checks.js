/* The physics of a "try it" page against answers known beforehand.

   node tests/try_engine_checks.js          one JSON line per check: {what, got, want, allowed, unit, ok}

   test_try_it.py runs this and reports each line as a test of its own. */
"use strict";
const path = require("path"), E = require(path.join(__dirname, "../skills/personal-manufacturing/assets/try-engine.js"));
const g = 9.81, shape = s => ({pos: [0, 0, 0], euler: null, axis: null, friction: 0.4, collide: true, visible: true, color: "#888888", ...s});
const body = (name, shapes, o = {}) => ({name, group: name, pos: [0, 0, 0], euler: null, parent: null, fixed: false, joint: null, mass: null, density: 1.24, ...o, shapes: shapes.map(shape)});
const joint = o => ({type: "hinge", axis: [0, 0, 1], at: [0, 0, 0], range: null, start: 0, start_speed: 0, spring: 0, spring_rest: 0, damping: 0, friction: 0, velocity: null, spin: null, axle: null, ...o});
const free = o => joint({type: "free", ...o});
const make = o => new E.World({gravity: [0, 0, -g], floor: null, floor_friction: 0.4, meshes: [], cloth: [], ...o}, t => t);
const run = (w, s, f) => { for (let k = Math.round(s/w.dt); k > 0; k--) { w.step(); if (f) f(w); } return w; };
const check = (what, got, want, allowed, unit = "") => console.log(JSON.stringify({what, got, want, allowed, unit, ok: Math.abs(got-want) <= allowed}));
const down = deg => { const t = deg*Math.PI/180; return [g*Math.sin(t), 0, -g*Math.cos(t)]; };
const period = (w, s, was) => { const c = []; run(w, s, () => { const v = w.joints[0].value; if (was > 0 && v <= 0) c.push(w.time-w.dt*(0-v)/(was-v)); was = v; }); return (c[c.length-1]-c[0])/(c.length-1); };

{ // falling, resting
  check("free fall for 0.4 s", 1000-run(make({bodies: [body("a", [{shape: "sphere", radius: 5}], {joint: free(), pos: [0, 0, 1000]})]}), 0.4).byName.a.p[2]*1000, 784.8, 8, "mm");
  const w = run(make({floor: 0, bodies: [body("a", [{shape: "sphere", radius: 5}], {joint: free(), pos: [0, 0, 60]})]}), 1), W = w.byName.a.m*g;
  check("a dropped ball comes to rest on the floor", w.byName.a.p[2]*1000, 5, 0.12, "mm"); check("the floor carries its weight", w.forceBetween("a", "floor"), W, 0.002*W, "N");
}
for (const [deg, mu] of [[15, 0.4], [30, 0.4], [20, 0.2]]) {
  const w = run(make({gravity: down(deg), floor: 0, floor_friction: mu, bodies: [body("a", [{shape: "box", size: [30, 30, 10], friction: mu}], {joint: free(), pos: [0, 0, 5]})]}), 0.5);
  const x = Math.max(0, down(deg)[0]+mu*down(deg)[2])*125; check(`a block on a ${deg} degree slope with friction ${mu} slides in 0.5 s`, w.travel("a")[0]*1000, x, Math.max(0.1, 0.01*x), "mm");
}
for (const [name, s, k] of [["ball", {shape: "sphere", radius: 8}, 5/7], ["solid wheel", {shape: "cylinder", radius: 8, length: 8, axis: [0, 1, 0]}, 2/3]]) {
  const w = run(make({gravity: down(10), floor: 0, bodies: [body("a", [s], {joint: free(), pos: [0, 0, 8]})]}), 0.5); check(`a ${name} rolls down 10 degrees in 0.5 s`, w.travel("a")[0]*1000, k*down(10)[0]*125, 1.6, "mm");
}
{ // swinging, springing
  const w = make({bodies: [body("bob", [{shape: "box", size: [10, 4, 200], pos: [0, 0, -100]}], {joint: joint({axis: [0, 1, 0], start: 5})})]}), I = (0.04+0.0001)/12+0.01;
  check("a swinging bar's period", period(w, 3, w.joints[0].value), 2*Math.PI*Math.sqrt(I/(g*0.1)), 0.005, "s");
  const low = -w.byName.bob.m*g*0.1; check("share of its energy lost in 3 s", 1-(w.energy()-low)/(w.energy0-low), 0, 0.03);
  const box = [{shape: "box", size: [20, 20, 20]}];
  check("100 g on a spring of 0.1 N/mm sinks", run(make({bodies: [body("m", box, {mass: 100, joint: joint({type: "slide", spring: 0.1, damping: 0.002})})]}), 3).joints[0].value*1000, -9.81, 0.05, "mm");
  check("and swings with a period of", period(make({gravity: [0, 0, 0], bodies: [body("m", box, {mass: 100, joint: joint({type: "slide", axis: [1, 0, 0], spring: 0.1, start: 5})})]}), 1, 5), 2*Math.PI*Math.sqrt(0.001), 0.003, "s");
}
for (const f of [0.9, 1.1]) {
  const w = make({floor: 0, floor_friction: 1, bodies: [body("a", [{shape: "box", size: [40, 40, 120], friction: 1}], {mass: 200, joint: free(), pos: [0, 0, 60]})]});
  w.pushes.push({body: w.byName.a, local: [0, 0, 0.04], force: [0.2*g*0.02/0.1*f, 0, 0], start: 0.2, end: 0.8}); run(w, 1.5); check(`a box pushed with ${f} of the force that tips it lies over`, w.tilt("a") > 45 ? 90 : w.tilt("a"), f > 1 ? 90 : 0, 0.5, "deg");
}
{ // a button's push eases in and out and still gives force times time; things in a box that rides along are counted
  const cube = [{shape: "box", size: [20, 20, 20]}], two = [body("cart", cube, {mass: 100, joint: free()}), body("ball", cube, {mass: 10, joint: free(), pos: [0, 0, 40]})];
  for (const t of [0.02, 0.15, 0.4]) { const w = make({gravity: [0, 0, 0], bodies: two}); E.act(w, {on: "cart", force: [2, 0, 0], for: t}); run(w, t+0.2); check(`2 N for ${t} s on 100 g gives a speed of`, w.speed("cart")*1000, 2*t/0.1*1000, 0.5, "mm/s"); }
  const w = make({gravity: [0, 0, 0], bodies: two}), r = {what: "inside", of: ["ball"], box: [[-10, -10, 30], [10, 10, 50]]}, on = {...r, on: "cart"};
  check("a ball drawn in the box is counted", E.measure(w, r), 1, 0); for (const n of ["cart", "ball"]) w.byName[n].v = [1, 0, 0]; run(w, 0.5);
  check("gone from the box that stays", E.measure(w, r), 0, 0); check("still in the box that rides along", E.measure(w, on), 1, 0);
}
{ // a stack, a bounce
  const w = run(make({floor: 0, bodies: [0, 1, 2, 3, 4, 5].map(k => body("b"+k, [{shape: "box", size: [20, 20, 20]}], {joint: free(), pos: [0, 0, 10+20*k]}))}), 5);
  check("a stack of six stands after 5 s, top at", w.byName.b5.p[2]*1000, 110, 0.5, "mm"); check("and has wandered", Math.hypot(...w.travel("b5").slice(0, 2))*1000, 0, 0.05, "mm"); check("the lowest carries all six", w.forceBetween("b0", "floor"), 6*w.byName.b0.m*g, 0.004, "N");
  for (const e of [0.5, 0.8]) { let top = 0, hit = false; run(make({floor: 0, bodies: [body("a", [{shape: "sphere", radius: 5, bounce: e}], {joint: free(), pos: [0, 0, 105]})]}), 0.6, v => { const b = v.byName.a; hit = hit || b.v[2] > 0; if (hit) top = Math.max(top, b.p[2]*1000-5); }); check(`dropped from 100 mm with a bounce of ${e} it rises`, top, 100*e*e, 3, "mm"); }
}
{ // a cart on dry bearings coasts until friction has used up its energy
  const wheel = (n, x, y) => body(n, [{shape: "cylinder", radius: 15, length: 8, axis: [0, 1, 0], friction: 0.6}], {parent: "car", pos: [x, y, 0], mass: 3, joint: joint({axis: [0, 1, 0], axle: {radius: 2, friction: 0.25}})});
  const w = make({floor: 0, floor_friction: 0.6, bodies: [body("car", [{shape: "box", size: [80, 40, 20], pos: [0, 0, 12]}], {mass: 88, pos: [0, 0, 15], joint: free({velocity: [500, 0, 0]})}), wheel("a", 25, 28), wheel("b", 25, -28), wheel("c", -25, 28), wheel("d", -25, -28)]});
  for (const n of "abcd") { w.byName[n].v = [0.5, 0, 0]; w.byName[n].w = [0, 0.5/0.015, 0]; } run(w, 12);
  const far = (0.0125+2*0.5*0.003*0.25)/(0.25*0.088*g*2/15)*1000; check("a cart at 500 mm/s coasts on dry axles for", w.travel("car")[0]*1000, far, 0.06*far, "mm"); check("and then stands", w.speed("car")*1000, 0, 1, "mm/s");
}
{ // hinges
  const arm = f => run(make({bodies: [body("arm", [{shape: "box", size: [100, 10, 10], pos: [50, 0, 0]}], {mass: 50, joint: joint({axis: [0, 1, 0], friction: f})})]}), 1).joints[0].value*180/Math.PI;
  check("an arm needing 24.5 N mm is held by a hinge of 30", arm(30), 0, 0.1, "deg"); check("and falls with one of 20", Math.abs(arm(20)) > 20 ? 1 : 0, 1, 0);
  check("a lid falls shut onto its stop", run(make({bodies: [body("lid", [{shape: "box", size: [40, 40, 3], pos: [20, 0, 0]}], {joint: joint({axis: [0, -1, 0], range: [0, 110], start: 80})})]}), 2).joints[0].value*180/Math.PI, 0, 0.05, "deg");
  const w = make({gravity: [0, 0, 0], bodies: [body("a", [{shape: "box", size: [60, 30, 10]}], {joint: free({spin: [20, 720, 10]})})]}), b = w.byName.a, L = () => E.mul3(b.R, E.mul3(b.J, E.tmul3(b.R, b.w))), l = L(); run(w, 4);
  check("a tumbling block keeps its spin, share changed", E.norm(E.sub(L(), l))/E.norm(l), 0, 1e-6); check("and its energy", w.energy()/w.energy0-1, 0, 0.03);
}

// a clamp on a table: a jaw on a spring squeezed to 100 N, however light its parts and wherever its jaw is drawn
for (const [what, mf, mw, k, off] of [["a light clamp", 85, 17, 100, 0], ["a heavy clamp", 300, 300, 100, 0], ["a soft clamp", 85, 17, 1, 0], ["a jaw drawn off its line", 85, 17, 100, 25]]) {
  const jaw = {shape: "cylinder", radius: 12, length: 6, friction: 0.3, pos: [-off, 0, off ? -3 : 0]}, f3 = s => ({friction: 0.3, shape: "box", ...s});
  const w = make({bodies: [body("table", [f3({size: [200, 200, 25], pos: [-100, 0, 12.5]})], {fixed: true}), body("frame", [f3({size: [50, 30, 8], pos: [-25, 0, 29]}), f3({size: [8, 30, 60], pos: [9, 0, 3]}), f3({size: [50, 30, 8], pos: [-25, 0, -26]})], {mass: mf, joint: free()}),
    body("jaw", [jaw], {parent: "frame", pos: off ? [0, 0, 0] : [-25, 0, -3], mass: mw, joint: joint({type: "slide", spring: k, spring_rest: 100/k})})]});
  run(w, 1); check(what+" presses with 100 N", w.forceBetween("jaw", "table"), 100, 10, "N"); check(what+" stands straight", w.tilt("jaw"), 0, 0.1, "deg");
  const b = w.byName.frame, x0 = b.p[0], push = {body: b, local: [0, 0, 0], force: [0, 0, 0], start: 0, end: 1e9}; w.pushes.push(push); let F = 0; while (F < 130 && b.p[0]-x0 < 1e-3) { push.force = [F += 0.25, 0, 0]; w.step(); }
  check(what+" slips when both faces give way", F, 2*0.3*100, 7, "N");
}
{ // a hand told how strong it is pulls that hard at the end of its reach, on a light part too
  const w = make({bodies: [body("knob", [{shape: "box", size: [20, 20, 20]}], {mass: 5, joint: joint({type: "slide", axis: [1, 0, 0], spring: 1000})})]}), h = w.grab("knob", [0, 0, 0], 40, 0.1); h.target = [0.05, 0, 0]; run(w, 1); check("a hand of 40 N, half way to its reach", h.force, 20, 0.6, "N"); h.target = [0.3, 0, 0]; run(w, 1); check("and beyond it", h.force, 40, 0.4, "N");
}

// parts as drawn: a ring has a hole, a hook can hold it
const boxMesh = (x, y, z) => { const s = E.shapeMesh({kind: "box", half: [x/2, y/2, z/2]}); return {v: Array.from(s.V), i: Array.from(s.I), name: "box"}; };
const torus = (R, r, n = 72, m = 24) => { const v = [], i = [];
  for (let a = 0; a < n; a++) for (let b = 0; b < m; b++) { const p = 2*Math.PI*a/n, q = 2*Math.PI*b/m; v.push((R+r*Math.cos(q))*Math.cos(p), (R+r*Math.cos(q))*Math.sin(p), r*Math.sin(q)); }
  for (let a = 0; a < n; a++) for (let b = 0; b < m; b++) { const p = a*m+b, q = ((a+1)%n)*m+b, s = ((a+1)%n)*m+(b+1)%m, t = a*m+(b+1)%m; i.push(p, q, s, p, s, t); } return {v, i, name: "ring"}; };
{
  const w = make({meshes: [torus(30, 4)], bodies: []}), M = w.meshes[0], V = 2*Math.PI**2*30*16; check("volume of a ring", E.massOfMesh(M.V, M.I).volume*1e9, V, 0.02*V, "mm3");
  const s = {kind: "mesh", grid: E.distanceGrid(M.V, M.I, 700000)}; let worst = 0; for (let k = 0; k < 4000; k++) { const a = k*2.39996, b = k*1.17, d = (k%31)/10-1.5, q = (4+d)/1000; worst = Math.max(worst, Math.abs(E.distanceTo(s, (0.03+q*Math.cos(b))*Math.cos(a), (0.03+q*Math.cos(b))*Math.sin(a), q*Math.sin(b))*1000-d)); }
  check("worst error of the distance to its surface", worst, 0, 0.15, "mm");
}
for (const deg of [15, 30]) { const w = run(make({gravity: down(deg), floor: 0, meshes: [boxMesh(30, 30, 10)], bodies: [body("a", [{shape: "mesh", mesh: 0}], {joint: free(), pos: [0, 0, 5]})]}), 0.5), x = Math.max(0, down(deg)[0]+0.4*down(deg)[2])*125; check(`the block as a mesh on ${deg} degrees slides`, w.travel("a")[0]*1000, x, Math.max(0.1, 0.015*x), "mm"); }
for (const [name, bodies, z] of [
  ["a ring on a bar", [body("holder", [{shape: "cylinder", radius: 3, length: 60, axis: [0, 1, 0]}], {fixed: true}), body("ring", [{shape: "mesh", mesh: 0}], {joint: free(), pos: [0, 0, -23.05], euler: [90, 0, 0]})], -23],
  ["a link in a ring", [body("holder", [{shape: "mesh", mesh: 0}], {fixed: true, euler: [90, 0, 0]}), body("ring", [{shape: "mesh", mesh: 0}], {joint: free(), pos: [0, 0, -51.5], euler: [0, 90, 0]})], -52]]) {
  const w = run(make({meshes: [torus(30, 4)], bodies}), 4), W = w.byName.ring.m*g; check(name+" hangs at", w.byName.ring.p[2]*1000, z, 0.2, "mm"); check(name+": weight carried", w.forceBetween("ring", "holder"), W, 0.02*W, "N"); check(name+" has stopped", w.speed("ring")*1000, 0, 1, "mm/s");
}

// cloth
const sheet = (nx, ny, s, at) => { const v = [], i = []; for (let y = 0; y <= ny; y++) for (let x = 0; x <= nx; x++) v.push(at[0]+(x-nx/2)*s, at[1]+(y-ny/2)*s, at[2]); for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const p = y*(nx+1)+x, q = p+nx+1; i.push(...((x+y)&1 ? [p, p+1, q+1, p, q+1, q] : [p, p+1, q, p+1, q+1, q])); } return {v, i}; };
const cloth = (name, mass, o) => ({name, mass, stretch: 2000, bend: 1.5, damping: 0.02, thickness: 1, friction: 0.5, color: "#999999", air: 0.6, ...o});
{
  const w = run(make({floor: 0, cloth: [cloth("rag", 40, sheet(16, 16, 15, [0, 0, 90]))], bodies: [body("ball", [{shape: "sphere", radius: 40, friction: 0.5}], {fixed: true, pos: [0, 0, 40]})]}), 4), c = w.cloths[0]; let deep = 0;
  for (let k = 0; k < c.n; k++) deep = Math.max(deep, 40-1000*Math.hypot(c.X[3*k], c.X[3*k+1], c.X[3*k+2]-0.04)); check("a rag over a ball: weight carried", w.forceBetween("rag", "ball")+w.forceBetween("rag", "floor"), 0.04*g, 0.03*0.04*g, "N"); check("deepest point inside the ball", deep, 0, 0.3, "mm"); check("the rag has come to rest", w.speed("rag")*1000, 0, 5, "mm/s");
}
{
  const w = run(make({cloth: [cloth("strip", 100, sheet(6, 30, 10, [0, 0, 8]))], bodies: [body("bar", [{shape: "cylinder", radius: 6, length: 120, axis: [1, 0, 0], friction: 0.6}], {mass: 20, joint: joint({type: "slide", spring: 0.5, damping: 0.01})})]}), 4);
  check("a strip of cloth over a sprung bar pushes it down", w.joints[0].value*1000, -0.12*g/0.5, 0.05, "mm"); let sum = 0, n = 0; run(w, 0.5, () => { sum += w.forceBetween("strip", "bar"); n++; });
  check("and rests on it with its weight, over half a second", sum/n, 0.1*g, 0.02, "N");
}
