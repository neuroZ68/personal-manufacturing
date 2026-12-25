/* The physics of a "try it" page: rigid parts, joints, cloth and a hand that pulls, under gravity and contact.

   Written for this skill, no other library. try_it.py puts it inside the page, and runs the same code
   without a page to report numbers. A scene comes in with lengths in mm, masses in g and angles in degrees
   (the format of mujoco_scene.py); inside, everything is in metres, kilograms, seconds and radians.

   How it works
     Time      steps of 1/120 s, each cut into substeps of about 1 ms. Every substep solves contacts, joints
               and cloth once with their impulses carried over from the substep before ("soft step" solver),
               then once more without the position correction.
     Shapes    a part collides as it is drawn. Every shape is known in two ways: as points on its surface, and
               as a signed distance (exact for simple shapes, a grid for an STL). A contact is a point of one
               inside, or nearly inside, the distance field of the other, so a hook, a hole or a slot works.
     Friction  Coulomb: a pair sticks until the sideways force passes friction times the normal force.
     Cloth     points with mass, joined by springs that pull and hardly push. It pushes back on what it lies on.
     Left out  parts do not bend or break here (the stress test is separate), and nothing flows. */
"use strict";
const TryEngine = (() => {

const MM = 1e-3, DEG = Math.PI / 180, STEP = 1 / 120, SUBSTEPS = 8;
const CONTACT_RATE = 0.09, CONTACT_DAMPING = 10, JOINT_DAMPING = 5, PUSH_OUT = 1.5, BOUNCE_FROM = 0.04, SINK = 0.02e-3;   // ratios; m/s; m/s; m, how far a steady load may press a part in
const PER_PAIR = 14;                       // contact points kept for one pair of shapes, each way

// ---- quaternions (w, x, y, z) and 3x3 matrices, row by row
const mul3 = (m, v) => [m[0]*v[0]+m[1]*v[1]+m[2]*v[2], m[3]*v[0]+m[4]*v[1]+m[5]*v[2], m[6]*v[0]+m[7]*v[1]+m[8]*v[2]];
const tmul3 = (m, v) => [m[0]*v[0]+m[3]*v[1]+m[6]*v[2], m[1]*v[0]+m[4]*v[1]+m[7]*v[2], m[2]*v[0]+m[5]*v[1]+m[8]*v[2]];
const matmul = (a, b) => { const o = new Array(9); for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) o[3*r+c] = a[3*r]*b[c] + a[3*r+1]*b[3+c] + a[3*r+2]*b[6+c]; return o; };
const transpose = m => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const add = (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]];
const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const scale = (a, s) => [a[0]*s, a[1]*s, a[2]*s];
const norm = a => Math.hypot(a[0], a[1], a[2]);
const unit = a => { const l = norm(a) || 1; return [a[0]/l, a[1]/l, a[2]/l]; };
const perp = a => unit(Math.abs(a[0]) < 0.6 ? cross(a, [1, 0, 0]) : cross(a, [0, 1, 0]));
const qmul = (a, b) => [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],
  a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1], a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]];
const qmat = q => { const [w, x, y, z] = q; return [1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]; };
const qaxis = (u, t) => { const s = Math.sin(t / 2), n = unit(u); return [Math.cos(t / 2), n[0]*s, n[1]*s, n[2]*s]; };
const qunit = q => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0]/l, q[1]/l, q[2]/l, q[3]/l]; };
/* about x, then the turned y, then the turned z: MuJoCo's own reading of three angles */
const qeuler = e => e ? qmul(qmul(qaxis([1, 0, 0], e[0]*DEG), qaxis([0, 1, 0], e[1]*DEG)), qaxis([0, 0, 1], e[2]*DEG)) : [1, 0, 0, 0];
function qalong(axis) {                                    // turns z onto the axis
  const a = unit(axis), c = a[2];
  if (c > 1 - 1e-12) return [1, 0, 0, 0];
  if (c < -1 + 1e-12) return [0, 1, 0, 0];
  return qunit([1 + c, -a[1], a[0], 0]);
}
function inverse3(m) {
  const [a, b, c, d, e, f, g, h, i] = m, A = e*i-f*h, B = f*g-d*i, C = d*h-e*g, D = a*A + b*B + c*C;
  return [A/D, (c*h-b*i)/D, (b*f-c*e)/D, B/D, (a*i-c*g)/D, (c*d-a*f)/D, C/D, (b*g-a*h)/D, (a*e-b*d)/D];
}

// ---- meshes: volume, centre and inertia for density 1; the distance grid; points on the surface
function massOfMesh(V, I) {
  let vol = 0; const c = [0, 0, 0], s = [0, 0, 0, 0, 0, 0];               // xx yy zz xy yz zx
  for (let k = 0; k < I.length; k += 3) {
    const a = 3*I[k], b = 3*I[k+1], d = 3*I[k+2];
    const ax = V[a], ay = V[a+1], az = V[a+2], bx = V[b], by = V[b+1], bz = V[b+2], cx = V[d], cy = V[d+1], cz = V[d+2];
    const v = (ax*(by*cz-bz*cy) + ay*(bz*cx-bx*cz) + az*(bx*cy-by*cx)) / 6;
    vol += v; c[0] += v*(ax+bx+cx)/4; c[1] += v*(ay+by+cy)/4; c[2] += v*(az+bz+cz)/4;
    const q = (p1, p2, p3, r1, r2, r3) => v/20 * (2*(p1*r1+p2*r2+p3*r3) + p1*r2+p1*r3+p2*r1+p2*r3+p3*r1+p3*r2);
    s[0] += q(ax, bx, cx, ax, bx, cx); s[1] += q(ay, by, cy, ay, by, cy); s[2] += q(az, bz, cz, az, bz, cz);
    s[3] += q(ax, bx, cx, ay, by, cy); s[4] += q(ay, by, cy, az, bz, cz); s[5] += q(az, bz, cz, ax, bx, cx);
  }
  const m = [c[0]/vol, c[1]/vol, c[2]/vol];
  const xx = s[0]-vol*m[0]*m[0], yy = s[1]-vol*m[1]*m[1], zz = s[2]-vol*m[2]*m[2];
  const xy = s[3]-vol*m[0]*m[1], yz = s[4]-vol*m[1]*m[2], zx = s[5]-vol*m[2]*m[0];
  return {volume: vol, centre: m, inertia: [yy+zz, -xy, -zx, -xy, xx+zz, -yz, -zx, -yz, xx+yy]};
}

function closestOnTriangle(px, py, pz, V, a, b, c, out) {
  const ax = V[a], ay = V[a+1], az = V[a+2], abx = V[b]-ax, aby = V[b+1]-ay, abz = V[b+2]-az, acx = V[c]-ax, acy = V[c+1]-ay, acz = V[c+2]-az;
  const apx = px-ax, apy = py-ay, apz = pz-az, d1 = abx*apx+aby*apy+abz*apz, d2 = acx*apx+acy*apy+acz*apz;
  let v = 0, w = 0;
  if (!(d1 <= 0 && d2 <= 0)) {
    const bpx = px-V[b], bpy = py-V[b+1], bpz = pz-V[b+2], d3 = abx*bpx+aby*bpy+abz*bpz, d4 = acx*bpx+acy*bpy+acz*bpz;
    if (d3 >= 0 && d4 <= d3) v = 1;
    else {
      const vc = d1*d4 - d3*d2;
      if (vc <= 0 && d1 >= 0 && d3 <= 0) v = d1 / (d1 - d3);
      else {
        const cpx = px-V[c], cpy = py-V[c+1], cpz = pz-V[c+2], d5 = abx*cpx+aby*cpy+abz*cpz, d6 = acx*cpx+acy*cpy+acz*cpz;
        if (d6 >= 0 && d5 <= d6) w = 1;
        else {
          const vb = d5*d2 - d1*d6;
          if (vb <= 0 && d2 >= 0 && d6 <= 0) w = d2 / (d2 - d6);
          else {
            const va = d3*d6 - d5*d4;
            if (va <= 0 && d4-d3 >= 0 && d5-d6 >= 0) { w = (d4-d3) / ((d4-d3) + (d5-d6)); v = 1 - w; }
            else { const s = 1 / (va+vb+vc); v = vb*s; w = vc*s; }
          }
        }
      }
    }
  }
  out[0] = ax + abx*v + acx*w; out[1] = ay + aby*v + acy*w; out[2] = az + abz*v + acz*w;
  return (px-out[0])**2 + (py-out[1])**2 + (pz-out[2])**2;
}

/* Lines along x through a closed surface: for each, where it is inside, as [from, to, from, to, ...]. */
function rowCrossings(V, I, y0, z0, dy, dz, ny, nz) {
  const rows = new Array(ny * nz), jy = dy * 1.37e-5, jz = dz * 2.11e-5;     // a nudge, so that no line meets an edge exactly
  for (let k = 0; k < I.length; k += 3) {
    const a = 3*I[k], b = 3*I[k+1], c = 3*I[k+2];
    const ay = V[a+1], az = V[a+2], by = V[b+1], bz = V[b+2], cy = V[c+1], cz = V[c+2];
    const area = (by-ay)*(cz-az) - (bz-az)*(cy-ay);
    if (area === 0) continue;
    const j0 = Math.max(0, Math.ceil((Math.min(ay, by, cy) - y0 - jy) / dy)), j1 = Math.min(ny-1, Math.floor((Math.max(ay, by, cy) - y0 - jy) / dy));
    const k0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - z0 - jz) / dz)), k1 = Math.min(nz-1, Math.floor((Math.max(az, bz, cz) - z0 - jz) / dz));
    for (let kk = k0; kk <= k1; kk++) for (let j = j0; j <= j1; j++) {
      const y = y0 + j*dy + jy, z = z0 + kk*dz + jz;
      const u = ((by-y)*(cz-z) - (bz-z)*(cy-y)) / area, v = ((cy-y)*(az-z) - (cz-z)*(ay-y)) / area, w = 1 - u - v;
      if (u < 0 || v < 0 || w < 0) continue;
      const r = kk*ny + j; (rows[r] || (rows[r] = [])).push([u*V[a] + v*V[b] + w*V[c], area > 0 ? 1 : -1]);
    }
  }
  let odd = 0;
  rows.forEach((r, at) => {                                 // from here to there it is inside: two bodies that overlap count as one
    r.sort((p, q) => p[0] - q[0]); const spans = []; let deep = 0;
    for (const [x, way] of r) { const was = deep; deep += way; if (!was) spans.push(x); else if (!deep) spans.push(x); }
    if (deep) { odd++; if (spans.length & 1) spans.pop(); }
    rows[at] = spans;
  });
  return {rows, odd};
}

function distanceGrid(V, I, most) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let k = 0; k < V.length; k += 3) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], V[k+a]); hi[a] = Math.max(hi[a], V[k+a]); }
  const L = sub(hi, lo), pad = 3;
  let cell = Math.max(...L) / 40;
  const count = c => L.reduce((n, l) => n * (Math.ceil(l / c) + 2*pad + 1), 1);
  while (count(cell) < most && cell > Math.max(...L) / 400) cell *= 0.94;
  while (count(cell) > most) cell *= 1.03;
  const n = L.map(l => Math.ceil(l / cell) + 2*pad + 1), o = lo.map((v, a) => v - ((n[a]-1)*cell - L[a]) / 2);
  const [nx, ny, nz] = n, D = new Float32Array(nx*ny*nz).fill(1e9), out = [0, 0, 0], band = 2;
  for (let t = 0; t < I.length; t += 3) {
    const a = 3*I[t], b = 3*I[t+1], c = 3*I[t+2], r0 = [], r1 = [];
    for (let k = 0; k < 3; k++) {
      r0.push(Math.max(0, Math.floor((Math.min(V[a+k], V[b+k], V[c+k]) - o[k]) / cell) - band + 1));
      r1.push(Math.min(n[k]-1, Math.ceil((Math.max(V[a+k], V[b+k], V[c+k]) - o[k]) / cell) + band - 1));
    }
    const nrm = unit(cross([V[b]-V[a], V[b+1]-V[a+1], V[b+2]-V[a+2]], [V[c]-V[a], V[c+1]-V[a+1], V[c+2]-V[a+2]])), reach = (band + 0.5) * cell;
    for (let z = r0[2]; z <= r1[2]; z++) for (let y = r0[1]; y <= r1[1]; y++) {
      const py = o[1] + y*cell, pz = o[2] + z*cell, f = nrm[1]*(py-V[a+1]) + nrm[2]*(pz-V[a+2]);
      for (let x = r0[0]; x <= r1[0]; x++) {
        const px = o[0] + x*cell;
        if (Math.abs(nrm[0]*(px-V[a]) + f) > reach) continue;
        const d = closestOnTriangle(px, py, pz, V, a, b, c, out), g = (z*ny + y)*nx + x;
        if (d < D[g]) D[g] = d;
      }
    }
  }
  for (let g = 0; g < D.length; g++) if (D[g] < 1e8) D[g] = Math.sqrt(D[g]);
  const near = [];                                          // carry the distance on, away from the surface, both ways
  for (let z = -1; z <= 1; z++) for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) if (z < 0 || (z === 0 && (y < 0 || (y === 0 && x < 0)))) near.push([x, y, z, Math.hypot(x, y, z)*cell]);
  for (const way of [1, -1]) for (let q = 0; q < D.length; q++) {
    const g = way > 0 ? q : D.length-1-q, x = g % nx, y = Math.floor(g / nx) % ny, z = Math.floor(g / (nx*ny));
    for (const [dx, dy, dz, l] of near) {
      const X = x + way*dx, Y = y + way*dy, Z = z + way*dz;
      if (X < 0 || Y < 0 || Z < 0 || X >= nx || Y >= ny || Z >= nz) continue;
      const d = D[(Z*ny + Y)*nx + X] + l; if (d < D[g]) D[g] = d;
    }
  }
  const {rows, odd} = rowCrossings(V, I, o[1], o[2], cell, cell, ny, nz);
  rows.forEach((r, at) => {
    for (let k = 0; k + 1 < r.length; k += 2)
      for (let x = Math.max(0, Math.ceil((r[k] - o[0]) / cell)); x < nx && o[0] + x*cell < r[k+1]; x++) D[at*nx + x] *= -1;
  });
  return {n, o, cell, D, odd};
}

/* Points over the surface no further apart than about `gap`, each with the direction its face looks in. A corner
   gives one point per face, set in from the edge by a hair, so that a contact at an edge knows which face it is on. */
function surfacePoints(V, I, gap, most) {
  for (;; gap *= 1.25) {
    const seen = new Set(), pts = [], nor = [], g = gap * 0.55;
    for (let t = 0; t < I.length && pts.length <= 3*most; t += 3) {
      const a = 3*I[t], b = 3*I[t+1], c = 3*I[t+2], A = [V[a], V[a+1], V[a+2]], B = [V[b], V[b+1], V[b+2]], C = [V[c], V[c+1], V[c+2]];
      const e = cross(sub(B, A), sub(C, A)), l = norm(e); if (l < 1e-16) continue;
      const N = scale(e, 1/l), M = scale(add(add(A, B), C), 1/3), n = Math.max(1, Math.ceil(Math.max(norm(sub(A, B)), norm(sub(B, C)), norm(sub(C, A))) / gap));
      const face = Math.round(N[0]*1.4) + "," + Math.round(N[1]*1.4) + "," + Math.round(N[2]*1.4) + "/";
      for (let i = 0; i <= n; i++) for (let k = 0; k <= n - i; k++) {
        const u = i/n, v = k/n, w = 1-u-v, x = u*A[0]+v*B[0]+w*C[0], y = u*A[1]+v*B[1]+w*C[1], z = u*A[2]+v*B[2]+w*C[2];
        const key = face + Math.round(x/g) + "," + Math.round(y/g) + "," + Math.round(z/g); if (seen.has(key)) continue; seen.add(key);
        const d = Math.hypot(M[0]-x, M[1]-y, M[2]-z), s = d > 0 ? Math.min(0.2, 0.15*MM/d) : 0;
        pts.push(x+(M[0]-x)*s, y+(M[1]-y)*s, z+(M[2]-z)*s); nor.push(N[0], N[1], N[2]);
      }
    }
    if (pts.length <= 3*most) return {points: new Float64Array(pts), normals: new Float64Array(nor)};
  }
}

// ---- simple shapes as meshes, for drawing and for the points on them
function latheMesh(profile, sides) {                        // profile: [[radius, z], ...] from the bottom up
  const V = [], I = [], ring = profile.map(([r, z]) => { const s = V.length/3, m = r < 1e-12 ? 1 : sides; for (let k = 0; k < m; k++) V.push(r*Math.cos(2*Math.PI*k/m), r*Math.sin(2*Math.PI*k/m), z); return [s, m]; });
  for (let p = 0; p + 1 < ring.length; p++) {
    const [a, ma] = ring[p], [b, mb] = ring[p+1];
    for (let k = 0; k < sides; k++) {
      const l = (k+1) % sides, a0 = a + (ma > 1 ? k : 0), a1 = a + (ma > 1 ? l : 0), b0 = b + (mb > 1 ? k : 0), b1 = b + (mb > 1 ? l : 0);
      if (ma > 1) I.push(a0, a1, b1);
      if (mb > 1) I.push(a0, b1, b0);
    }
  }
  return {V: new Float64Array(V), I: new Uint32Array(I)};
}
function shapeMesh(s) {
  if (s.kind === "box") {
    const [x, y, z] = s.half, V = [];
    for (let k = 0; k < 8; k++) V.push(k & 1 ? x : -x, k & 2 ? y : -y, k & 4 ? z : -z);
    return {V: new Float64Array(V), I: new Uint32Array([0,2,3, 0,3,1, 4,5,7, 4,7,6, 0,1,5, 0,5,4, 2,6,7, 2,7,3, 0,4,6, 0,6,2, 1,3,7, 1,7,5])};
  }
  if (s.kind === "cylinder") return latheMesh([[0, -s.h], [s.r, -s.h], [s.r, s.h], [0, s.h]], 64);
  const prof = [], h = s.kind === "capsule" ? s.h : 0;
  for (let k = 0; k <= 12; k++) prof.push([k ? s.r*Math.sin(Math.PI/24*k) : 0, -h - s.r*Math.cos(Math.PI/24*k)]);
  for (let k = h ? 0 : 1; k <= 12; k++) prof.push([k < 12 ? s.r*Math.cos(Math.PI/24*k) : 0, h + s.r*Math.sin(Math.PI/24*k)]);
  return latheMesh(prof, 40);
}

// ---- signed distance to a shape, in the shape's own frame. Result in SD: distance and outward normal.
const SD = new Float64Array(4);
function distanceTo(s, x, y, z) {
  if (s.kind === "plane") { SD[0] = z; SD[1] = 0; SD[2] = 0; SD[3] = 1; return z; }
  if (s.kind === "sphere") { const l = Math.sqrt(x*x+y*y+z*z) || 1e-12; SD[1] = x/l; SD[2] = y/l; SD[3] = z/l; return SD[0] = l - s.r; }
  if (s.kind === "capsule") { const t = Math.max(-s.h, Math.min(s.h, z)), l = Math.sqrt(x*x+y*y+(z-t)*(z-t)) || 1e-12; SD[1] = x/l; SD[2] = y/l; SD[3] = (z-t)/l; return SD[0] = l - s.r; }
  if (s.kind === "box") {
    const qx = Math.abs(x)-s.half[0], qy = Math.abs(y)-s.half[1], qz = Math.abs(z)-s.half[2];
    if (qx <= 0 && qy <= 0 && qz <= 0) {
      SD[1] = SD[2] = SD[3] = 0;
      if (qx >= qy && qx >= qz) { SD[1] = x < 0 ? -1 : 1; return SD[0] = qx; }
      if (qy >= qz) { SD[2] = y < 0 ? -1 : 1; return SD[0] = qy; }
      SD[3] = z < 0 ? -1 : 1; return SD[0] = qz;
    }
    const ax = Math.max(qx, 0), ay = Math.max(qy, 0), az = Math.max(qz, 0), l = Math.sqrt(ax*ax+ay*ay+az*az);
    SD[1] = (x < 0 ? -ax : ax)/l; SD[2] = (y < 0 ? -ay : ay)/l; SD[3] = (z < 0 ? -az : az)/l; return SD[0] = l;
  }
  if (s.kind === "cylinder") {
    const l = Math.sqrt(x*x+y*y) || 1e-12, qr = l - s.r, qz = Math.abs(z) - s.h, sz = z < 0 ? -1 : 1;
    if (qr <= 0 && qz <= 0) {
      if (qr >= qz) { SD[1] = x/l; SD[2] = y/l; SD[3] = 0; return SD[0] = qr; }
      SD[1] = 0; SD[2] = 0; SD[3] = sz; return SD[0] = qz;
    }
    const a = Math.max(qr, 0), b = Math.max(qz, 0), d = Math.sqrt(a*a+b*b);
    SD[1] = x/l*a/d; SD[2] = y/l*a/d; SD[3] = sz*b/d; return SD[0] = d;
  }
  const g = s.grid, c = g.cell, nx = g.n[0], ny = g.n[1], nz = g.n[2];
  let fx = (x-g.o[0])/c, fy = (y-g.o[1])/c, fz = (z-g.o[2])/c, far = 0;
  const cx = Math.max(0, Math.min(nx-1.0001, fx)), cy = Math.max(0, Math.min(ny-1.0001, fy)), cz = Math.max(0, Math.min(nz-1.0001, fz));
  if (cx !== fx || cy !== fy || cz !== fz) { far = Math.hypot(fx-cx, fy-cy, fz-cz)*c; fx = cx; fy = cy; fz = cz; }
  const i = fx|0, j = fy|0, k = fz|0, u = fx-i, v = fy-j, w = fz-k, D = g.D, p = (k*ny+j)*nx+i, q = p+nx*ny;
  const a0 = D[p], a1 = D[p+1], b0 = D[p+nx], b1 = D[p+nx+1], c0 = D[q], c1 = D[q+1], d0 = D[q+nx], d1 = D[q+nx+1];
  const a = a0+(a1-a0)*u, b = b0+(b1-b0)*u, e = c0+(c1-c0)*u, f = d0+(d1-d0)*u, ab = a+(b-a)*v, ef = e+(f-e)*v;
  const gx = ((a1-a0)*(1-v)+(b1-b0)*v)*(1-w) + ((c1-c0)*(1-v)+(d1-d0)*v)*w, gy = (b-a)*(1-w)+(f-e)*w, gz = ef-ab;
  const l = Math.sqrt(gx*gx+gy*gy+gz*gz) || 1;
  SD[1] = gx/l; SD[2] = gy/l; SD[3] = gz/l;
  return SD[0] = ab+(ef-ab)*w + far;
}

// ---- a body
let serial = 0;
class Body {
  constructor(name, group) {
    this.id = serial++; this.name = name; this.group = group || name; this.fixed = false; this.shapes = [];
    this.p = [0, 0, 0]; this.q = [1, 0, 0, 0]; this.R = qmat(this.q);
    this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.m = 0; this.im = 0; this.J = null; this.Ji = null;
    this.W = new Float64Array(6); this.radius = 0; this.parent = null; this.force = [0, 0, 0]; this.torque = [0, 0, 0];
  }
  turn() {                                                 // the matrix and the inverse inertia, after the body has turned
    this.R = qmat(this.q);
    if (this.fixed) return;
    const R = this.R, A = this.Ji, W = this.W, t = matmul(matmul(R, A), transpose(R));
    W[0] = t[0]; W[1] = t[1]; W[2] = t[2]; W[3] = t[4]; W[4] = t[5]; W[5] = t[8];
  }
  world(l) { return add(this.p, mul3(this.R, l)); }
  local(x) { return tmul3(this.R, sub(x, this.p)); }
  velocityAt(x) { return add(this.v, cross(this.w, sub(x, this.p))); }
  push(jx, jy, jz, rx, ry, rz) {                           // an impulse at an arm r from the centre of mass
    const v = this.v, w = this.w, W = this.W, m = this.im;
    v[0] += jx*m; v[1] += jy*m; v[2] += jz*m;
    const tx = ry*jz-rz*jy, ty = rz*jx-rx*jz, tz = rx*jy-ry*jx;
    w[0] += W[0]*tx+W[1]*ty+W[2]*tz; w[1] += W[1]*tx+W[3]*ty+W[4]*tz; w[2] += W[2]*tx+W[4]*ty+W[5]*tz;
  }
  twist(tx, ty, tz) { const w = this.w, W = this.W; w[0] += W[0]*tx+W[1]*ty+W[2]*tz; w[1] += W[1]*tx+W[3]*ty+W[4]*tz; w[2] += W[2]*tx+W[4]*ty+W[5]*tz; }
  loose(rx, ry, rz, nx, ny, nz) {                          // how easily the point at arm r moves along n
    const W = this.W, a = ry*nz-rz*ny, b = rz*nx-rx*nz, c = rx*ny-ry*nx;
    return this.im + a*(W[0]*a+W[1]*b+W[2]*c) + b*(W[1]*a+W[3]*b+W[4]*c) + c*(W[2]*a+W[4]*b+W[5]*c);
  }
}

function softness(hertz, ratio, h) { const o = 2*Math.PI*hertz, a1 = 2*ratio + h*o, a2 = h*o*a1, a3 = 1/(1+a2); return {rate: o/a1, mass: a2*a3, keep: a3}; }

// ---- one line of a joint: a direction in which two bodies may not, or may only with a spring, move against each other
class Row {
  constructor() { this.lam = 0; this.lo = -Infinity; this.hi = Infinity; this.on = false; this.bias = 0; this.gamma = 0; this.ms = 1; this.is = 0; this.rigid = true;
    this.l = [0, 0, 0]; this.a = [0, 0, 0]; this.b = [0, 0, 0]; this.k = 0; }
  set(A, B, l, a, b) {
    this.l = l; this.a = a; this.b = b; this.on = true;
    const e = (M, t) => { const W = M.W; return t[0]*(W[0]*t[0]+W[1]*t[1]+W[2]*t[2]) + t[1]*(W[1]*t[0]+W[3]*t[1]+W[4]*t[2]) + t[2]*(W[2]*t[0]+W[4]*t[1]+W[5]*t[2]); };
    this.free = dot(l, l)*(A.im + B.im) + e(A, a) + e(B, b);
  }
  stiff(C, s) { this.gamma = 0; this.bias = Math.max(-PUSH_OUT*4, Math.min(PUSH_OUT*4, s.rate*C)); this.ms = s.mass; this.is = s.keep; this.rigid = true; this.k = this.free > 0 ? 1/this.free : 0; }
  spring(C, k, d, h) { const g = h*(d + h*k); this.gamma = g > 0 ? 1/g : 0; this.bias = C*h*k*this.gamma; this.ms = 1; this.is = 0; this.rigid = false; this.k = g > 0 ? 1/(this.free + this.gamma) : 0; if (!(g > 0)) this.on = false; }
  drive(speed, most) { this.gamma = 0; this.bias = -speed; this.ms = 1; this.is = 0; this.rigid = false; this.k = this.free > 0 ? 1/this.free : 0; this.lo = -most; this.hi = most; }
  apply(A, B, x) {
    const l = this.l, a = this.a, b = this.b;
    A.v[0] += l[0]*x*A.im; A.v[1] += l[1]*x*A.im; A.v[2] += l[2]*x*A.im; A.twist(a[0]*x, a[1]*x, a[2]*x);
    B.v[0] -= l[0]*x*B.im; B.v[1] -= l[1]*x*B.im; B.v[2] -= l[2]*x*B.im; B.twist(b[0]*x, b[1]*x, b[2]*x);
  }
  solve(A, B, correct) {
    if (!this.on) return;
    const l = this.l, a = this.a, b = this.b;
    const rel = l[0]*(A.v[0]-B.v[0]) + l[1]*(A.v[1]-B.v[1]) + l[2]*(A.v[2]-B.v[2]) + a[0]*A.w[0]+a[1]*A.w[1]+a[2]*A.w[2] + b[0]*B.w[0]+b[1]*B.w[1]+b[2]*B.w[2];
    let x;
    if (this.rigid && !correct) x = -this.k*rel; else x = -this.k*this.ms*(rel + this.bias + this.gamma*this.lam) - this.is*this.lam;
    const was = this.lam; this.lam = Math.max(this.lo, Math.min(this.hi, was + x)); x = this.lam - was;
    if (x) this.apply(A, B, x);
  }
}

class Joint {
  constructor(kind, child, parent, spec) {
    this.kind = kind; this.A = child; this.B = parent; this.name = child.name; Object.assign(this, spec);
    this.rows = {}; this.value = 0; this.motor = null; this.held = 0;
  }
  row(key) { return this.rows[key] || (this.rows[key] = new Row()); }
  /* anchor and axis are given in the world, with both bodies where the design is drawn */
  attach(at, axis) {
    const A = this.A, B = this.B;
    this.la = A.local(at); this.lb = B.local(at);
    if (axis) { const u = perp(axis), w = cross(axis, u);
      this.xa = tmul3(A.R, axis); this.xb = tmul3(B.R, axis); this.ra = tmul3(A.R, u); this.u = tmul3(B.R, u); this.t = tmul3(B.R, w); }
    this.q0 = qmul([B.q[0], -B.q[1], -B.q[2], -B.q[3]], A.q);
  }
  prepare(h, soft) {
    const A = this.A, B = this.B, ra = mul3(A.R, this.la), rb = mul3(B.R, this.lb), d = sub(add(A.p, ra), add(B.p, rb));
    for (const k in this.rows) this.rows[k].on = false;
    const E = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], both = u => [u, u, scale(u, -1)];
    const free = (key, l, a, b, C) => { const r = this.row(key); r.set(A, B, l, a, b); r.stiff(C, soft); return r; };
    if (this.kind !== "slide") E.forEach((e, i) => free("p"+i, e, cross(ra, e), scale(cross(rb, e), -1), d[i]));
    if (this.kind === "ball") {
      if (this.damping || this.friction) E.forEach((e, i) => this.drag("d"+i, both(e), h));
      return;
    }
    const axis = mul3(B.R, this.xb);
    if (this.kind === "hinge") {
      const mine = mul3(A.R, this.xa), err = cross(axis, mine), u = mul3(B.R, this.u), t = mul3(B.R, this.t), z = [0, 0, 0];
      free("a0", z, u, scale(u, -1), dot(err, u)); free("a1", z, t, scale(t, -1), dot(err, t));
      const m = mul3(A.R, this.ra); let now = Math.atan2(dot(m, t), dot(m, u));
      now += 2*Math.PI*Math.round((this.value - now) / (2*Math.PI)); this.value = now;
      if (this.axle) {                                     // friction in a plain bearing: the load it carries, at the pin's radius
        const load = [this.row("p0").lam, this.row("p1").lam, this.row("p2").lam].map(x => x/h), along = dot(load, axis);
        this.held = this.axle.friction * this.axle.radius * norm(sub(load, scale(axis, along)));
      }
      this.work(h, soft, [z, axis, scale(axis, -1)]);
    } else {
      const want = qmul(B.q, this.q0), e = qmul(A.q, [want[0], -want[1], -want[2], -want[3]]), s = e[0] < 0 ? -2 : 2, z = [0, 0, 0];
      E.forEach((x, i) => free("a"+i, z, x, scale(x, -1), s*e[i+1]));
      if (this.kind === "weld") return;
      const u = mul3(B.R, this.u), t = mul3(B.R, this.t), rd = add(rb, d);
      free("s0", u, cross(ra, u), scale(cross(rd, u), -1), dot(d, u)); free("s1", t, cross(ra, t), scale(cross(rd, t), -1), dot(d, t));
      this.value = dot(d, axis);
      this.work(h, soft, [axis, cross(ra, axis), scale(cross(rd, axis), -1)]);
    }
  }
  drag(key, J, h) {
    if (this.damping) { const r = this.row(key + "c"); r.set(this.A, this.B, ...[[0, 0, 0], J[1], J[2]]); r.spring(0, 0, this.damping, h); }
    if (this.friction) { const r = this.row(key + "f"); r.set(this.A, this.B, ...[[0, 0, 0], J[1], J[2]]); r.drive(0, this.friction*h); }
  }
  work(h, soft, J) {                                       // spring, damping, friction, motor and stops along the free direction
    const A = this.A, B = this.B, x = this.value;
    if (this.spring || this.damping) { const r = this.row("spring"); r.set(A, B, ...J); r.spring(x - this.spring_rest, this.spring, this.damping, h); }
    const hold = this.friction + this.held;
    if (hold) { const r = this.row("friction"); r.set(A, B, ...J); r.drive(0, hold*h); }
    if (this.motor) { const r = this.row("motor"); r.set(A, B, ...J); r.drive(this.motor.speed, this.motor.most*h); }
    if (this.range) for (const [key, gap, way] of [["low", x - this.range[0], 1], ["high", this.range[1] - x, -1]]) {
      const r = this.row(key);
      if (gap > 0.5) { r.lam = 0; continue; }
      r.set(A, B, scale(J[0], way), scale(J[1], way), scale(J[2], way)); r.lo = 0; r.stiff(gap, soft);
      if (gap > 0) { r.bias = gap/h; r.ms = 1; r.is = 0; r.rigid = false; }
    }
  }
  each(f) { for (const k in this.rows) { const r = this.rows[k]; if (r.on) f(r); else r.lam = 0; } }
  load(h) { return Math.hypot(...["p0", "p1", "p2", "s0", "s1"].map(k => this.rows[k] ? this.rows[k].lam : 0)) / h; }
}

// ---- a contact between a point of A (with a radius) and the surface of B
class Contact {
  constructor() { this.n = 0; this.fx = this.fy = this.fz = 0; this.seen = 0; this.lost = 0; }
}

function boxOf(P) { const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]; for (let k = 0; k < P.length; k += 3) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], P[k+a]); hi[a] = Math.max(hi[a], P[k+a]); } return [lo, hi]; }

class World {
  /* scene: what try_it.py wrote. unpack(text, "f"|"I") turns packed numbers into an array. */
  constructor(scene, unpack) {
    this.scene = scene; this.notes = []; this.time = 0; this.frame = 0;
    this.h = (scene.step || STEP) / (scene.substeps || SUBSTEPS); this.dt = scene.step || STEP; this.sub = scene.substeps || SUBSTEPS;
    this.g = scene.gravity.slice(); this.slope = 0;
    this.meshes = scene.meshes.map(m => { const V = unpack(m.v, "f"), W = new Float64Array(V.length); for (let k = 0; k < V.length; k++) W[k] = V[k]*MM; return {V: W, I: unpack(m.i, "I"), name: m.name}; });
    this.ground = new Body("floor"); this.ground.fixed = true;                          // also stands for "the world" in a joint
    this.bodies = []; this.joints = []; this.byName = {floor: this.ground}; this.hands = []; this.pushes = [];
    this.softContact = softness(CONTACT_RATE/this.h, CONTACT_DAMPING, this.h); this.hardFrom = (2*Math.PI*CONTACT_RATE/this.h)**2; this.softJoint = softness(0.25/this.h, JOINT_DAMPING, this.h);
    if (scene.floor !== null && scene.floor !== undefined) {
      const s = {kind: "plane", pos: [0, 0, 0], R: qmat([1, 0, 0, 0]), friction: scene.floor_friction, collide: true, points: new Float64Array(0), rims: [], r: 0, bounce: 0, rolling: 0, body: this.ground, id: 0, reach: 1e9};
      this.ground.p = [0, 0, scene.floor*MM]; this.ground.shapes.push(s); this.ground.radius = 1e9;
    }
    for (const b of scene.bodies) this.addBody(b);
    this.cloths = (scene.cloth || []).map(c => this.addCloth(c, unpack));
    this.pairs = this.findPairs();
    this.pushes = this.given();
    this.settleOverlaps();
    this.drawn = this.start = this.save();
    if (scene.settle) { this.run(scene.settle); this.start = this.save(); this.reset(); }
    this.energy0 = this.energy(); this.work = 0;
  }

  // ---- building
  addBody(b) {
    const body = new Body(b.name, b.group), parent = b.parent ? this.byName[b.parent] : null;
    const fp = parent ? parent.frame : {p: [0, 0, 0], q: [1, 0, 0, 0]}, fR = qmat(fp.q);
    body.fixed = b.fixed && (!parent || parent.fixed); body.spec = b;
    const drawn = {p: add(fp.p, mul3(fR, scale(b.pos, MM))), q: qmul(fp.q, qeuler(b.euler))};
    // where the design is drawn; the joint's start is applied below
    const parts = [];
    for (const s of b.shapes) {
      const shape = {kind: s.shape, pos: scale(s.pos, MM), q: s.shape === "cylinder" || s.shape === "capsule" ? qmul(qeuler(s.euler), qalong(s.axis || [0, 0, 1])) : qeuler(s.euler),
        friction: s.friction, rolling: (s.rolling || 0)*MM, bounce: s.bounce || 0, collide: s.collide, visible: s.visible, color: s.color, alpha: s.alpha, r: 0};
      let mass;
      if (s.shape === "mesh") {
        const mesh = this.meshes[s.mesh], R = qmat(shape.q), V = new Float64Array(mesh.V.length);
        for (let k = 0; k < V.length; k += 3) { const p = add(mul3(R, [mesh.V[k], mesh.V[k+1], mesh.V[k+2]]), shape.pos); V[k] = p[0]; V[k+1] = p[1]; V[k+2] = p[2]; }
        shape.V = V; shape.I = mesh.I; shape.pos = [0, 0, 0]; shape.q = [1, 0, 0, 0]; mass = massOfMesh(V, mesh.I); mass.centre = mass.centre; mass.placed = true;
        if (!(mass.volume > 0)) throw new Error(b.name + ": " + mesh.name + " has no inside: the surface is open or turned inside out");
      } else {
        if (s.shape === "box") { shape.half = scale(s.size, MM/2); const [x, y, z] = scale(s.size, MM); mass = {volume: x*y*z, inertia: [x*y*z*(y*y+z*z)/12, 0, 0, 0, x*y*z*(x*x+z*z)/12, 0, 0, 0, x*y*z*(x*x+y*y)/12]}; }
        else {
          const r = shape.r = s.radius*MM, h = shape.h = (s.length || 0)*MM/2, vc = Math.PI*r*r*2*h, vs = 4/3*Math.PI*r**3;
          if (s.shape === "sphere") mass = {volume: vs, inertia: [0.4*vs*r*r, 0, 0, 0, 0.4*vs*r*r, 0, 0, 0, 0.4*vs*r*r]};
          else if (s.shape === "cylinder") { const t = vc*(r*r/4 + h*h/3); mass = {volume: vc, inertia: [t, 0, 0, 0, t, 0, 0, 0, vc*r*r/2]}; }
          else { const t = vc*(r*r/4 + h*h/3) + vs*(0.4*r*r + h*h + 0.75*h*r); mass = {volume: vc+vs, inertia: [t, 0, 0, 0, t, 0, 0, 0, vc*r*r/2 + 0.4*vs*r*r]}; }
        }
        mass.centre = [0, 0, 0];
      }
      parts.push([shape, s.weightless ? {volume: 0, inertia: [0, 0, 0, 0, 0, 0, 0, 0, 0], centre: mass.centre, placed: mass.placed} : mass]);
    }
    let vol = 0, c = [0, 0, 0];
    for (const [s, m] of parts) { const at = m.placed ? m.centre : s.pos; vol += m.volume; c = add(c, scale(at, m.volume)); }
    c = scale(c, 1/vol);
    const J = [0, 0, 0, 0, 0, 0, 0, 0, 0];
    for (const [s, m] of parts) {
      const R = qmat(s.q), I = m.placed ? m.inertia : matmul(matmul(R, m.inertia), transpose(R)), d = sub(m.placed ? m.centre : s.pos, c), dd = dot(d, d);
      for (let r = 0; r < 3; r++) for (let k = 0; k < 3; k++) J[3*r+k] += I[3*r+k] + m.volume*((r === k ? dd : 0) - d[r]*d[k]);
    }
    const density = b.mass ? b.mass*1e-3/vol : b.density*1000;
    body.volume = vol; body.m = density*vol; body.centre = c;
    if (!body.fixed) { body.im = 1/body.m; body.J = J.map(x => x*density); body.Ji = inverse3(body.J); }
    for (const [s] of parts) this.finishShape(body, s, c);
    // the pose, and the joint
    body.frame = drawn; body.q = drawn.q; body.p = add(drawn.p, mul3(qmat(drawn.q), c)); body.turn();
    body.parent = parent;
    const j = b.joint, base = parent || this.ground;
    if (!body.fixed && !j) { const w = new Joint("weld", body, base, {}); w.attach(body.p.slice(), null); this.joints.push(w); body.joint = w; }
    if (j && j.type === "free") {
      if (j.velocity) body.v = scale(j.velocity, MM);
      if (j.spin) body.w = scale(j.spin, DEG);
    } else if (j) {
      const turning = j.type !== "slide", u = turning ? MM : 1/MM, a = turning ? DEG : MM;   // N mm to N m; N/mm to N/m
      const spec = {spring: j.spring*u, damping: j.damping*u, friction: j.friction*(turning ? MM : 1), spring_rest: j.spring_rest*a,
        range: j.range ? [j.range[0]*a, j.range[1]*a] : null, axle: j.axle ? {radius: j.axle.radius*MM, friction: j.axle.friction} : null};
      const R = qmat(drawn.q), at = add(drawn.p, mul3(R, scale(j.at, MM))), axis = j.axis ? unit(mul3(R, j.axis)) : null;
      const joint = new Joint(j.type, body, base, spec);
      joint.attach(j.type === "slide" ? body.p.slice() : at, axis);      // where along a slide it pushes makes no difference, and through its own middle it does not lean
      if (axis && j.start) {                               // move it to where the scene starts, as MuJoCo does
        joint.value = j.start*a;
        if (turning) { const t = qaxis(axis, j.start*DEG), T = qmat(t); body.q = qmul(t, body.q); body.p = add(at, mul3(T, sub(body.p, at))); }
        else body.p = add(body.p, scale(axis, j.start*MM));
        body.turn();
      }
      if (j.start_speed) { if (turning) { body.w = scale(axis, j.start_speed*DEG); body.v = cross(body.w, sub(body.p, at)); } else body.v = scale(axis, j.start_speed*MM); }
      this.joints.push(joint); body.joint = joint;
      body.frame = {q: body.q, p: sub(body.p, mul3(body.R, c))};
    }
    this.bodies.push(body); this.byName[b.name] = body;
  }

  finishShape(body, s, c) {                                // into the frame of the centre of mass, with its points and its distance field
    if (s.kind === "mesh") {
      for (let k = 0; k < s.V.length; k += 3) for (let a = 0; a < 3; a++) s.V[k+a] -= c[a];
      const [lo, hi] = boxOf(s.V), size = norm(sub(hi, lo));
      s.pos = [0, 0, 0]; s.R = qmat([1, 0, 0, 0]);
      if (s.collide) {
        s.grid = distanceGrid(s.V, s.I, this.scene.grid_cells || 700000);
        Object.assign(s, surfacePoints(s.V, s.I, Math.max(size/160, 0.6*MM), 6000));
        if (s.grid.odd) this.notes.push(`${body.name}: the surface is not closed in ${s.grid.odd} places, so inside and outside may be mixed up there`);
      } else s.points = new Float64Array(0);
      s.draw = {V: s.V, I: s.I}; s.rims = [];
    } else {
      s.pos = sub(s.pos, c); s.R = qmat(s.q);
      const mesh = shapeMesh(s), V = new Float64Array(mesh.V.length);
      for (let k = 0; k < V.length; k += 3) { const p = add(mul3(s.R, [mesh.V[k], mesh.V[k+1], mesh.V[k+2]]), s.pos); V[k] = p[0]; V[k+1] = p[1]; V[k+2] = p[2]; }
      s.draw = {V, I: mesh.I}; s.rims = [];
      if (s.kind === "sphere") s.points = new Float64Array(s.pos);
      else if (s.kind === "capsule") { const n = Math.max(1, Math.min(40, Math.ceil(s.h/s.r))), p = []; for (let k = -n; k <= n; k++) p.push(...add(s.pos, mul3(s.R, [0, 0, s.h*k/n]))); s.points = new Float64Array(p); }
      else if (s.kind === "cylinder") {                    // round all the way: the lowest point of each rim is found as it turns
        s.rims = [-1, 1]; const p = [], n = Math.max(2, Math.min(30, Math.ceil(2*s.h/Math.max(s.r, 4*MM))));
        for (let i = 0; i <= n; i++) for (let k = 0; k < 16; k++) p.push(...add(s.pos, mul3(s.R, [s.r*Math.cos(k*Math.PI/8), s.r*Math.sin(k*Math.PI/8), s.h*(2*i/n-1)])));
        s.points = new Float64Array(p); s.round = true; 
      } else { const longest = 2*Math.max(...s.half); Object.assign(s, surfacePoints(V, mesh.I, longest/12, 1500)); }
    }
    s.body = body; s.id = body.shapes.length;
    let r = 0; for (let k = 0; k < s.draw.V.length; k += 3) r = Math.max(r, Math.hypot(s.draw.V[k], s.draw.V[k+1], s.draw.V[k+2]));
    s.reach = r; body.radius = Math.max(body.radius, r); body.shapes.push(s);
  }

  findPairs() {
    const pairs = [], all = [this.ground, ...this.bodies], skip = new Set((this.scene.ignore || []).map(p => p.slice().sort().join("|")));
    for (let i = 0; i < all.length; i++) for (let j = i+1; j < all.length; j++) {
      const A = all[i], B = all[j];
      if (A.fixed && B.fixed) continue;
      if ((B.parent === A && !A.fixed) || (A.parent === B && !B.fixed)) continue;           // joined parts are held by their joint
      if (skip.has([A.name, B.name].sort().join("|")) || skip.has([A.group, B.group].sort().join("|"))) continue;
      for (const a of A.shapes) for (const b of B.shapes) if (a.collide && b.collide) pairs.push(this.pair(a, b));
    }
    return pairs;
  }
  pair(a, b) {
    const f = Math.sqrt(a.friction*b.friction);
    return {a, b, A: a.body, B: b.body, friction: f, bounce: Math.max(a.bounce, b.bounce), rolling: Math.max(a.rolling, b.rolling), live: new Map(), list: [], force: 0, peak: 0, push: [0, 0, 0], where: null};
  }

  settleOverlaps() {                                       // parts drawn inside each other would fly apart: say so, and let joined ones pass
    const keep = [];
    for (const p of this.pairs) {
      this.gather(p, 0); let deep = 0;
      for (const c of p.list) { this.place(c); deep = Math.min(deep, c.s); }
      p.live.clear(); p.list = [];
      const joined = p.B.parent === p.A || p.A.parent === p.B;
      if (deep < -0.1*MM) {
        const what = `${p.A.name} and ${p.B.name} are drawn ${(-deep*1000).toFixed(2)} mm inside each other`;
        if (joined) { this.notes.push(what + "; they are joined, so they pass through each other here"); continue; }
        this.notes.push(what + " and will push apart at the start");
      }
      keep.push(p);
    }
    this.pairs = keep;
  }

  // ---- cloth
  addCloth(c, unpack) {
    const P = unpack(c.v, "f"), T = unpack(c.i, "I"), n = P.length/3, X = new Float64Array(P.length);
    for (let k = 0; k < P.length; k++) X[k] = P[k]*MM;
    const area = new Float64Array(n); let total = 0;
    for (let t = 0; t < T.length; t += 3) {
      const [a, b, d] = [0, 1, 2].map(k => [X[3*T[t+k]], X[3*T[t+k]+1], X[3*T[t+k]+2]]), s = norm(cross(sub(b, a), sub(d, a)))/2;
      total += s; for (let k = 0; k < 3; k++) area[T[t+k]] += s/3;
    }
    const m = c.mass*1e-3, im = new Float64Array(n), mass = new Float64Array(n);
    for (let k = 0; k < n; k++) { mass[k] = m*(0.7*area[k]/total + 0.3/n); im[k] = 1/mass[k]; }
    const links = new Map(), wing = new Map(), key = (a, b) => a < b ? a*n+b : b*n+a;
    for (let t = 0; t < T.length; t += 3) for (let k = 0; k < 3; k++) {
      const a = T[t+k], b = T[t+(k+1)%3], o = T[t+(k+2)%3], q = key(a, b);
      links.set(q, [a, b, 0]);
      if (wing.has(q)) { const w = wing.get(q); if (w !== o && !links.has(key(w, o))) links.set(key(w, o), [w, o, 1]); } else wing.set(q, o);
    }
    const E = [...links.values()], ne = E.length, ia = new Uint32Array(ne), ib = new Uint32Array(ne), L = new Float64Array(ne), kind = new Uint8Array(ne), near = Array.from({length: n}, () => []);
    E.forEach(([a, b, k], i) => { ia[i] = a; ib[i] = b; kind[i] = k; L[i] = Math.hypot(X[3*a]-X[3*b], X[3*a+1]-X[3*b+1], X[3*a+2]-X[3*b+2]); near[a].push(b); near[b].push(a); });
    let gap = 0, ng = 0; for (let i = 0; i < ne; i++) if (!kind[i]) { gap += L[i]; ng++; }
    const cloth = {name: c.name, group: c.name, isCloth: true, spec: c, n, X, V: new Float64Array(3*n), im, mass, m, T, ia, ib, L, kind, lam: new Float64Array(ne), near,
      stretch: c.stretch, bend: c.bend, damp: c.damping, thick: c.thickness*MM/2, friction: c.friction, gap: gap/ng, color: c.color, drag: c.air, contacts: [], live: new Map(), force: {}, peak: {}, spots: {}, lag: 1};
    // where it is touched: every point, and the middle of every edge, so that a thin bar does not slip between two points
    const spots = []; for (let k = 0; k < n; k++) spots.push([k, k]); for (let i = 0; i < ne; i++) if (!kind[i]) spots.push([ia[i], ib[i]]);
    cloth.touch = spots;
    this.byName[c.name] = cloth;
    return cloth;
  }

  // ---- contact points: which ones are near enough this step, and which few of those carry the pair
  gather(p, dt) {
    const {A, B} = p; this.frame++;
    const far = Math.hypot(A.p[0]-B.p[0], A.p[1]-B.p[1], A.p[2]-B.p[2]);
    p.list = [];
    if (A.radius < 1e8 && far > A.radius + B.radius + 0.01) { p.live.clear(); return; }
    this.gatherOne(p, p.a, p.b, 0, dt); this.gatherOne(p, p.b, p.a, 1, dt);
    for (const [k, c] of p.live) if (c.seen !== this.frame) p.live.delete(k);
  }
  gatherOne(p, a, b, side, dt) {                            // points of a against the surface of b
    const A = a.body, B = b.body, P = a.points, n = P.length/3;
    if (!n && !a.rims.length) return;
    const rel = Math.hypot(A.v[0]-B.v[0], A.v[1]-B.v[1], A.v[2]-B.v[2]) + norm(A.w)*Math.min(a.reach, 1) + (B.fixed ? 0 : norm(B.w)*Math.min(a.reach + B.radius, 1));
    const margin = 0.3*MM + 1.5*rel*dt + 10*dt*dt;
    const S = b.R, T = b.pos, R = A.R, Q = B.R, found = [];
    const test = (id, lx, ly, lz, rim) => {
      const x = R[0]*lx+R[1]*ly+R[2]*lz+A.p[0]-B.p[0], y = R[3]*lx+R[4]*ly+R[5]*lz+A.p[1]-B.p[1], z = R[6]*lx+R[7]*ly+R[8]*lz+A.p[2]-B.p[2];
      const u = Q[0]*x+Q[3]*y+Q[6]*z-T[0], v = Q[1]*x+Q[4]*y+Q[7]*z-T[1], w = Q[2]*x+Q[5]*y+Q[8]*z-T[2];
      const d = distanceTo(b, S[0]*u+S[3]*v+S[6]*w, S[1]*u+S[4]*v+S[7]*w, S[2]*u+S[5]*v+S[8]*w) - (rim === undefined ? a.r*(a.round ? 0 : 1) : 0);
      if (d > margin) return;
      const e = S[0]*SD[1]+S[1]*SD[2]+S[2]*SD[3], f = S[3]*SD[1]+S[4]*SD[2]+S[5]*SD[3], g = S[6]*SD[1]+S[7]*SD[2]+S[8]*SD[3];
      const N = [Q[0]*e+Q[1]*f+Q[2]*g, Q[3]*e+Q[4]*f+Q[5]*g, Q[6]*e+Q[7]*f+Q[8]*g];
      if (a.normals && id >= 0) {                          // a face can only be pushed from in front
        const nx = a.normals[3*id], ny = a.normals[3*id+1], nz = a.normals[3*id+2];
        if (N[0]*(R[0]*nx+R[1]*ny+R[2]*nz) + N[1]*(R[3]*nx+R[4]*ny+R[5]*nz) + N[2]*(R[6]*nx+R[7]*ny+R[8]*nz) > -0.3) return;
      }
      const vel = sub(A.velocityAt([x+B.p[0], y+B.p[1], z+B.p[2]]), B.velocityAt([x+B.p[0], y+B.p[1], z+B.p[2]]));
      found.push({id, lx, ly, lz, x, y, z, N, rim, d: Math.min(d, d + dot(vel, N)*dt)});
    };
    if (a.round) for (const cap of a.rims) test(cap < 0 ? -1 : -2, ...this.rimPoint(a, b, cap), cap);
    // a cylinder rolling on a flat floor is carried by its rims alone; standing on end it needs points round the rim
    const axisUp = a.round && b.kind === "plane" ? Math.abs(mul3(A.R, mul3(a.R, [0, 0, 1]))[2]) : 1;
    if (!a.round || axisUp > 0.98 || b.kind !== "plane") {
      if (n > 200 && b.kind === "plane" && !a.deepest) a.deepest = this.outerPoints(P);
      const some = b.kind === "plane" && a.deepest;
      if (some) for (const k of some) test(k, P[3*k], P[3*k+1], P[3*k+2]); else for (let k = 0; k < n; k++) test(k, P[3*k], P[3*k+1], P[3*k+2]);
    }
    if (!found.length) return;
    let first = 0, old = -1; for (let k = 0; k < found.length; k++) { if (found[k].d < found[first].d) first = k; if (old < 0 && p.live.has(2*found[k].id+side)) old = k; }
    if (old >= 0 && found[old].d < found[first].d + 0.03*MM) first = old;      // keep the same points from step to step while they do the job
    const size = 1 / Math.max(a.reach < b.reach || b.kind === "plane" ? a.reach : b.reach, 1e-6), kept = [], score = new Float64Array(found.length).fill(1e9), used = new Uint8Array(found.length);
    for (let next = first; next >= 0 && kept.length < PER_PAIR;) {
      const c = found[next]; used[next] = 1; kept.push(c); next = -1; let best = 1e-4;
      for (let k = 0; k < found.length; k++) {
        if (used[k]) continue;
        const f = found[k], away = Math.hypot(f.x-c.x, f.y-c.y, f.z-c.z)*size + 2*(1-dot(f.N, c.N)); if (away < score[k]) score[k] = away;
        const s = score[k]*(p.live.has(2*f.id+side) ? 1.35 : 1) - 0.4*Math.max(0, f.d)/margin; if (s > best) { best = s; next = k; }
      }
    }
    for (const f of kept) {
      const key = 2*f.id+side; let c = p.live.get(key);
      if (!c) { c = new Contact(); c.pair = p; c.a = a; c.b = b; c.A = A; c.B = B; c.side = side; p.live.set(key, c); }
      c.lx = f.lx; c.ly = f.ly; c.lz = f.lz; c.rim = f.rim; c.seen = this.frame; p.list.push(c);
    }
  }
  outerPoints(P) {                                         // only points on the outside can touch a flat floor: the furthest in many directions
    const keep = new Set(), n = P.length/3, N = 1500;
    for (let d = 0; d < N; d++) {
      const z = 1 - 2*(d+0.5)/N, r = Math.sqrt(1-z*z), t = d*2.399963, x = r*Math.cos(t), y = r*Math.sin(t);
      let best = -Infinity, at = 0;
      for (let k = 0; k < n; k++) { const s = P[3*k]*x + P[3*k+1]*y + P[3*k+2]*z; if (s > best + 1e-9) { best = s; at = k; } }
      keep.add(at);
    }
    // flat faces: every corner and edge point of a face lies as far out as its furthest point
    const hull = [...keep], dirs = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
    for (const d of dirs) { let best = -Infinity; for (let k = 0; k < n; k++) best = Math.max(best, P[3*k]*d[0]+P[3*k+1]*d[1]+P[3*k+2]*d[2]); for (let k = 0; k < n; k++) if (P[3*k]*d[0]+P[3*k+1]*d[1]+P[3*k+2]*d[2] > best - 1e-5) keep.add(k); }
    return hull.length > n*0.7 ? null : [...keep];
  }
  rimPoint(a, b, cap) {                                    // the point of a cylinder's rim nearest to the other surface
    const A = a.body, B = b.body, axis = mul3(A.R, mul3(a.R, [0, 0, 1])), c = add(A.world(a.pos), scale(axis, cap*a.h));
    let N = b.kind === "plane" ? [0, 0, 1] : this.normalAt(b, c), dir = null;
    for (let k = 0; k < 3; k++) {
      const e = sub(scale(axis, dot(N, axis)), N), l = norm(e);
      dir = l > 1e-6 ? scale(e, 1/l) : (dir || perp(axis));
      if (b.kind === "plane") break;
      N = this.normalAt(b, add(c, scale(dir, a.r)));
    }
    return A.local(add(c, scale(dir, a.r)));
  }
  normalAt(b, x) { const l = tmul3(b.R, sub(b.body.local(x), b.pos)); distanceTo(b, l[0], l[1], l[2]); return mul3(b.body.R, mul3(b.R, [SD[1], SD[2], SD[3]])); }

  place(c) {                                               // the distance, the normal and the arms of a contact, where the bodies are now
    const A = c.A, B = c.B, a = c.a, b = c.b;
    if (c.rim !== undefined) { const r = this.rimPoint(a, b, c.rim); c.lx = r[0]; c.ly = r[1]; c.lz = r[2]; }
    const R = A.R, Q = B.R, S = b.R, T = b.pos, lx = c.lx, ly = c.ly, lz = c.lz, rad = a.round ? 0 : a.r;
    const ax = R[0]*lx+R[1]*ly+R[2]*lz, ay = R[3]*lx+R[4]*ly+R[5]*lz, az = R[6]*lx+R[7]*ly+R[8]*lz;
    const x = ax+A.p[0]-B.p[0], y = ay+A.p[1]-B.p[1], z = az+A.p[2]-B.p[2];
    const u = Q[0]*x+Q[3]*y+Q[6]*z-T[0], v = Q[1]*x+Q[4]*y+Q[7]*z-T[1], w = Q[2]*x+Q[5]*y+Q[8]*z-T[2];
    const d = distanceTo(b, S[0]*u+S[3]*v+S[6]*w, S[1]*u+S[4]*v+S[7]*w, S[2]*u+S[5]*v+S[8]*w);
    const e = S[0]*SD[1]+S[1]*SD[2]+S[2]*SD[3], f = S[3]*SD[1]+S[4]*SD[2]+S[5]*SD[3], g = S[6]*SD[1]+S[7]*SD[2]+S[8]*SD[3];
    const nx = c.nx = Q[0]*e+Q[1]*f+Q[2]*g, ny = c.ny = Q[3]*e+Q[4]*f+Q[5]*g, nz = c.nz = Q[6]*e+Q[7]*f+Q[8]*g;
    c.s = d - rad; c.ax = ax - nx*rad; c.ay = ay - ny*rad; c.az = az - nz*rad; c.bx = x - nx*rad; c.by = y - ny*rad; c.bz = z - nz*rad;
    let tx, ty, tz; if (Math.abs(nx) < 0.6) { const l = 1/Math.sqrt(nz*nz+ny*ny); tx = 0; ty = nz*l; tz = -ny*l; } else { const l = 1/Math.sqrt(nz*nz+nx*nx); tx = -nz*l; ty = 0; tz = nx*l; }
    c.tx = tx; c.ty = ty; c.tz = tz; const ux = c.ux = ny*tz-nz*ty, uy = c.uy = nz*tx-nx*tz, uz = c.uz = nx*ty-ny*tx;
    c.kn = 1/(A.loose(c.ax, c.ay, c.az, nx, ny, nz) + B.loose(c.bx, c.by, c.bz, nx, ny, nz));
    c.kt = 1/(A.loose(c.ax, c.ay, c.az, tx, ty, tz) + B.loose(c.bx, c.by, c.bz, tx, ty, tz));
    c.ku = 1/(A.loose(c.ax, c.ay, c.az, ux, uy, uz) + B.loose(c.bx, c.by, c.bz, ux, uy, uz));
    const k = c.fx*nx + c.fy*ny + c.fz*nz; c.fx -= k*nx; c.fy -= k*ny; c.fz -= k*nz;        // friction carried over stays in the plane
    c.p1 = c.fx*tx + c.fy*ty + c.fz*tz; c.p2 = c.fx*ux + c.fy*uy + c.fz*uz;
  }
  closing(c) {
    const A = c.A, B = c.B, v = A.v, w = A.w, V = B.v, W = B.w;
    c.rx = v[0]+w[1]*c.az-w[2]*c.ay - V[0]-W[1]*c.bz+W[2]*c.by; c.ry = v[1]+w[2]*c.ax-w[0]*c.az - V[1]-W[2]*c.bx+W[0]*c.bz; c.rz = v[2]+w[0]*c.ay-w[1]*c.ax - V[2]-W[0]*c.by+W[1]*c.bx;
    return c.rx*c.nx + c.ry*c.ny + c.rz*c.nz;
  }
  press(c, jx, jy, jz) { c.A.push(jx, jy, jz, c.ax, c.ay, c.az); c.B.push(-jx, -jy, -jz, c.bx, c.by, c.bz); }
  solveContact(c, correct) {
    let vn = this.closing(c), bias = 0, ms = 1, is = 0;
    if (c.s > 0) bias = c.quick ? 1e9 : c.s/this.h;
    else if (correct) {
      let S = this.softContact;                            // softness goes by weight, so a light part under a heavy preload, a clamp's wheel, would sink: there the contact gets stiffer
      const hard = c.load/(c.kn*SINK); if (hard > this.hardFrom) { const o = Math.sqrt(hard), a = 2*CONTACT_DAMPING + this.h*o, e = this.h*o*a, f = 1/(1+e); S = {rate: o/a, mass: e*f, keep: f}; }
      bias = Math.max(S.rate*c.s, -PUSH_OUT); ms = S.mass; is = S.keep; }
    let x = -c.kn*ms*(vn + bias) - is*c.n; const was = c.n; c.n = Math.max(0, was + x); x = c.n - was;
    if (x) this.press(c, x*c.nx, x*c.ny, x*c.nz);
    this.closing(c);
    const most = c.pair.friction*c.n, a = c.p1, b = c.p2;
    let p1 = a - c.kt*(c.rx*c.tx+c.ry*c.ty+c.rz*c.tz), p2 = b - c.ku*(c.rx*c.ux+c.ry*c.uy+c.rz*c.uz);
    const l = Math.sqrt(p1*p1+p2*p2); if (l > most) { const k = l > 0 ? most/l : 0; p1 *= k; p2 *= k; }
    c.p1 = p1; c.p2 = p2; const d1 = p1-a, d2 = p2-b;
    if (d1 || d2) this.press(c, d1*c.tx+d2*c.ux, d1*c.ty+d2*c.uy, d1*c.tz+d2*c.uz);
  }
  rollingDrag(c) {
    const A = c.A, B = c.B, r = c.pair.rolling; if (!r || !c.n) return;
    let x = A.w[0]-B.w[0], y = A.w[1]-B.w[1], z = A.w[2]-B.w[2]; const l = Math.sqrt(x*x+y*y+z*z); if (l < 1e-9) return;
    x /= l; y /= l; z /= l; const e = M => M.W[0]*x*x + M.W[3]*y*y + M.W[5]*z*z + 2*(M.W[1]*x*y + M.W[2]*x*z + M.W[4]*y*z);
    const j = Math.min(r*c.n, l/(e(A)+e(B))); A.twist(-x*j, -y*j, -z*j); B.twist(x*j, y*j, z*j);
  }

  /* A light cloth under a hard pull: its points would fly further in one step than the threads can follow. While it is
     pulled, and a moment after, they are given more inertia (not more weight), so it moves a little later and holds as much. */
  steady(c, dt) {
    const most = Math.max(1, 0.4e-3*c.n/c.m), pulled = this.hands.some(x => x.t === c) || this.pushes.some(p => p.body === c && this.time >= p.start);
    const lag = pulled ? most : Math.max(1, c.lag - (most-1)*dt/0.3);
    if (lag !== c.lag) { for (let k = 0; k < c.n; k++) c.im[k] *= c.lag/lag; c.lag = lag; }
  }
  // ---- cloth against parts, cloth against itself
  gatherCloth(c, dt) {
    const old = c.live, X = c.X, V = c.V, list = []; c.live = new Map();
    const [lo, hi] = boxOf(X);
    let fast = 0; for (let k = 0; k < V.length; k++) fast = Math.max(fast, Math.abs(V[k]));
    const targets = [];
    for (const b of [this.ground, ...this.bodies]) {
      if ((this.scene.ignore || []).some(p => p.includes(b.name) && p.includes(c.name))) continue;
      const g = b.radius < 1e8 ? b.radius + 0.02 : 0, clear = b.radius < 1e8 ? [0, 1, 2].some(a => b.p[a]+g < lo[a] || b.p[a]-g > hi[a]) : lo[2] > b.p[2] + 0.05;
      if (!clear) for (const s of b.shapes) if (s.collide) targets.push([b, s]);
    }
    for (const [b, s] of targets) {
      const margin = c.thick + 1*MM + 1.5*(fast + norm(b.v) + norm(b.w)*(b.fixed ? 0 : b.radius))*dt, Q = b.R, S = s.R, T = s.pos;
      c.touch.forEach(([i, j], id) => {
        const x = (X[3*i]+X[3*j])/2-b.p[0], y = (X[3*i+1]+X[3*j+1])/2-b.p[1], z = (X[3*i+2]+X[3*j+2])/2-b.p[2];
        if (s.kind !== "plane" && x*x+y*y+z*z > (s.reach+margin)**2) return;
        const u = Q[0]*x+Q[3]*y+Q[6]*z-T[0], v = Q[1]*x+Q[4]*y+Q[7]*z-T[1], w = Q[2]*x+Q[5]*y+Q[8]*z-T[2];
        if (distanceTo(s, S[0]*u+S[3]*v+S[6]*w, S[1]*u+S[4]*v+S[7]*w, S[2]*u+S[5]*v+S[8]*w) > margin) return;
        const key = b.id*64 + s.id + "/" + id, was = old.get(key) || {n: 0, fx: 0, fy: 0, fz: 0, i, j, b, s2: s, mu: Math.sqrt(c.friction*s.friction), half: i === j ? 1 : 0.5};
        c.live.set(key, was); list.push(was);
      });
    }
    c.contacts = list;
    // itself: points that are not neighbours keep a small distance
    const r = c.self = Math.min(0.5*c.gap, 12*MM), cell = r*1.6, grid = new Map(), pairs = [];
    if (this.scene.cloth_self === false) { c.selfPairs = pairs; return; }
    const kx = v => Math.floor(v/cell), code = (a, b, d) => (a+512)*1048576 + (b+512)*1024 + d + 512;
    for (let k = 0; k < c.n; k++) { const q = code(kx(X[3*k]), kx(X[3*k+1]), kx(X[3*k+2])), g = grid.get(q); if (g) g.push(k); else grid.set(q, [k]); }
    for (let k = 0; k < c.n; k++) for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let d = -1; d <= 1; d++) {
      const g = grid.get(code(kx(X[3*k])+a, kx(X[3*k+1])+b, kx(X[3*k+2])+d)); if (!g) continue;
      for (const m of g) if (m > k && Math.hypot(X[3*k]-X[3*m], X[3*k+1]-X[3*m+1], X[3*k+2]-X[3*m+2]) < cell && !c.near[k].includes(m)) pairs.push(k, m);
    }
    c.selfPairs = pairs;
  }
  prepareCloth(c) {
    const X = c.X, V = c.V;
    for (const t of c.contacts) {
      const b = t.b, s = t.s2, i = t.i, j = t.j, Q = b.R, S = s.R, T = s.pos;
      const x = (X[3*i]+X[3*j])/2-b.p[0], y = (X[3*i+1]+X[3*j+1])/2-b.p[1], z = (X[3*i+2]+X[3*j+2])/2-b.p[2];
      const u = Q[0]*x+Q[3]*y+Q[6]*z-T[0], v = Q[1]*x+Q[4]*y+Q[7]*z-T[1], w = Q[2]*x+Q[5]*y+Q[8]*z-T[2];
      const d = distanceTo(s, S[0]*u+S[3]*v+S[6]*w, S[1]*u+S[4]*v+S[7]*w, S[2]*u+S[5]*v+S[8]*w);
      const e = S[0]*SD[1]+S[1]*SD[2]+S[2]*SD[3], f = S[3]*SD[1]+S[4]*SD[2]+S[5]*SD[3], g = S[6]*SD[1]+S[7]*SD[2]+S[8]*SD[3];
      const nx = t.nx = Q[0]*e+Q[1]*f+Q[2]*g, ny = t.ny = Q[3]*e+Q[4]*f+Q[5]*g, nz = t.nz = Q[6]*e+Q[7]*f+Q[8]*g;
      t.s = d - c.thick; t.bx = x - nx*c.thick; t.by = y - ny*c.thick; t.bz = z - nz*c.thick;
      t.im = i === j ? c.im[i] : (c.im[i]+c.im[j])/4;
      t.kn = 1/(t.im + b.loose(t.bx, t.by, t.bz, nx, ny, nz)); t.kt = 1/(t.im + b.im + (b.fixed ? 0 : (t.bx*t.bx+t.by*t.by+t.bz*t.bz)*Math.max(b.W[0], b.W[3], b.W[5])));
      const k = t.fx*nx+t.fy*ny+t.fz*nz; t.fx -= k*nx; t.fy -= k*ny; t.fz -= k*nz;
      if (t.n || t.fx || t.fy || t.fz) this.pressCloth(c, t, t.n*nx+t.fx, t.n*ny+t.fy, t.n*nz+t.fz);
    }
    const h = this.h;
    for (let e = 0; e < c.ia.length; e++) {                // carry the thread tension over
      const l = c.lam[e]; if (!l) continue;
      const a = 3*c.ia[e], b = 3*c.ib[e], x = X[a]-X[b], y = X[a+1]-X[b+1], z = X[a+2]-X[b+2], r = l/(Math.sqrt(x*x+y*y+z*z) || 1), ma = c.im[c.ia[e]]*r, mb = c.im[c.ib[e]]*r;
      V[a] += x*ma; V[a+1] += y*ma; V[a+2] += z*ma; V[b] -= x*mb; V[b+1] -= y*mb; V[b+2] -= z*mb;
    }
  }
  pressCloth(c, t, jx, jy, jz) {
    const V = c.V, i = 3*t.i, j = 3*t.j;
    if (i === j) { const m = c.im[t.i]; V[i] += jx*m; V[i+1] += jy*m; V[i+2] += jz*m; }
    else { const a = c.im[t.i]/2, b = c.im[t.j]/2; V[i] += jx*a; V[i+1] += jy*a; V[i+2] += jz*a; V[j] += jx*b; V[j+1] += jy*b; V[j+2] += jz*b; }
    if (!t.b.fixed) t.b.push(-jx, -jy, -jz, t.bx, t.by, t.bz);
  }
  clothClosing(c, t) { const V = c.V, i = 3*t.i, j = 3*t.j, W = t.b.w, w = t.b.v; return ((V[i]+V[j])/2-w[0]-W[1]*t.bz+W[2]*t.by)*t.nx + ((V[i+1]+V[j+1])/2-w[1]-W[2]*t.bx+W[0]*t.bz)*t.ny + ((V[i+2]+V[j+2])/2-w[2]-W[0]*t.by+W[1]*t.bx)*t.nz; }
  solveThreads(c) {
    const {ia, ib, L, kind, lam, X, V, im} = c, h = this.h, g = k => { const s = h*(c.damp + h*k); return 1/s; };
    const firm = Math.min(c.stretch, 6*c.m*c.lag/c.n/(h*h));       // threads much stiffer than their points can carry in one step would shake the cloth apart
    const pull = [firm, c.bend], give = [firm*0.01, c.bend], gp = pull.map(g), gg = give.map(g);
    for (let e = 0; e < ia.length; e++) {
      const i = ia[e], j = ib[e], a = 3*i, b = 3*j; let x = X[a]-X[b], y = X[a+1]-X[b+1], z = X[a+2]-X[b+2];
      const d = Math.sqrt(x*x+y*y+z*z) || 1e-9, C = d - L[e], q = kind[e], k = C > 0 ? pull[q] : give[q], G = C > 0 ? gp[q] : gg[q];
      x /= d; y /= d; z /= d;
      const v = (V[a]-V[b])*x + (V[a+1]-V[b+1])*y + (V[a+2]-V[b+2])*z, s = -(v + C*h*k*G + G*lam[e]) / (im[i]+im[j]+G);
      lam[e] += s; const ma = im[i]*s, mb = im[j]*s;
      V[a] += x*ma; V[a+1] += y*ma; V[a+2] += z*ma; V[b] -= x*mb; V[b+1] -= y*mb; V[b+2] -= z*mb;
    }
  }
  solveCloth(c, correct) {
    const V = c.V, X = c.X, h = this.h;
    for (const t of c.contacts) {
      const b = t.b, i = 3*t.i, j = 3*t.j, W = b.w, w = b.v;
      const rel = () => { t.rx = (V[i]+V[j])/2 - w[0]-W[1]*t.bz+W[2]*t.by; t.ry = (V[i+1]+V[j+1])/2 - w[1]-W[2]*t.bx+W[0]*t.bz; t.rz = (V[i+2]+V[j+2])/2 - w[2]-W[0]*t.by+W[1]*t.bx; };
      rel();                                               // firm, not springy: a point of cloth is so light that a springy contact lets it through under a hard pull
      const bias = t.s > 0 ? t.s/h : correct ? Math.max(0.2*t.s/h, -PUSH_OUT) : 0;
      let x = -t.kn*(t.rx*t.nx+t.ry*t.ny+t.rz*t.nz + bias); const was = t.n; t.n = Math.max(0, was+x); x = t.n-was;
      if (x) { this.pressCloth(c, t, x*t.nx, x*t.ny, x*t.nz); rel(); }
      const vn = t.rx*t.nx+t.ry*t.ny+t.rz*t.nz, fx = t.fx, fy = t.fy, fz = t.fz;
      let a = fx - t.kt*(t.rx-vn*t.nx), d = fy - t.kt*(t.ry-vn*t.ny), e = fz - t.kt*(t.rz-vn*t.nz);
      const l = Math.sqrt(a*a+d*d+e*e), most = t.mu*t.n; if (l > most) { const k = l > 0 ? most/l : 0; a *= k; d *= k; e *= k; }
      t.fx = a; t.fy = d; t.fz = e; if (a !== fx || d !== fy || e !== fz) this.pressCloth(c, t, a-fx, d-fy, e-fz);
    }
    const P = c.selfPairs;
    if (correct) for (let k = 0; k < P.length; k += 2) {
      const i = P[k], j = P[k+1], a = 3*i, b = 3*j, x = X[a]-X[b], y = X[a+1]-X[b+1], z = X[a+2]-X[b+2], d2 = x*x+y*y+z*z;
      if (d2 > c.self*c.self) continue;
      const d = Math.sqrt(d2) || 1e-9, v = ((V[a]-V[b])*x + (V[a+1]-V[b+1])*y + (V[a+2]-V[b+2])*z)/d, want = Math.min(0.3, (c.self-d)*20);
      if (v >= want) continue;
      const s = (want-v)/(c.im[i]+c.im[j])/d, ma = c.im[i]*s, mb = c.im[j]*s;
      V[a] += x*ma; V[a+1] += y*ma; V[a+2] += z*ma; V[b] -= x*mb; V[b+1] -= y*mb; V[b+2] -= z*mb;
    }
  }

  // ---- hands: a soft pull on one point, no stronger than `most`
  grab(name, at, most, reach) {                            // at: a point in the world, metres; reach: how far the hand leads for its strongest pull, at the furthest
    const t = this.byName[name]; if (!t || t.fixed) return null;
    const hand = {t, target: at.slice(), most: most || 40, lam: [0, 0, 0], force: 0, name};
    if (t.isCloth) {
      hand.points = this.nearest(t, t.X, at).map(k => ({k, off: [0, 1, 2].map(a => t.X[3*k+a]-at[a]), lam: [0, 0, 0]}));
    } else hand.local = t.local(at);
    // stiff enough to lead what hangs on it, whatever that weighs
    let m = t.m; if (!t.isCloth) for (const b of this.bodies) if (b !== t && this.linked(b, t)) m += b.m;
    hand.k = Math.max(m*(2*Math.PI*4)**2, reach ? hand.most/reach : 0); hand.d = 2*Math.sqrt(hand.k*m)*0.9;
    this.hands.push(hand); return hand;
  }
  nearest(t, X, at) {                                      // a handful of cloth: the points around the nearest one
    const d = []; for (let k = 0; k < t.n; k++) d.push([Math.hypot(X[3*k]-at[0], X[3*k+1]-at[1], X[3*k+2]-at[2]), k]);
    d.sort((a, b) => a[0]-b[0]); return d.slice(0, 14).filter(e => e[0] < d[0][0] + 2.4*t.gap).map(e => e[1]);
  }
  linked(a, b) { const root = x => { while (x.parent && !x.parent.fixed) x = x.parent; return x; }; return root(a) === root(b); }
  release(hand) { this.hands = this.hands.filter(x => x !== hand); }
  handAt(hand) { const t = hand.t; if (!t.isCloth) return t.world(hand.local); const p = [0, 0, 0]; for (const q of hand.points) for (let a = 0; a < 3; a++) p[a] += (t.X[3*q.k+a]-q.off[a])/hand.points.length; return p; }
  solveHand(hand, first) {
    const h = this.h, t = hand.t, one = (lam, at, vel, free, k, d, most, target, give) => {
      const g = 1/(h*(d + h*k)), out = [0, 0, 0], was = lam.slice();
      for (let a = 0; a < 3; a++) lam[a] += -((vel[a]) + (at[a]-target[a])*h*k*g + g*lam[a]) / (free + g);
      const l = norm(lam); if (l > most*h) for (let a = 0; a < 3; a++) lam[a] *= most*h/l;
      for (let a = 0; a < 3; a++) out[a] = lam[a]-was[a]; give(out);
    };
    if (t.isCloth) {
      const n = hand.points.length; let f = [0, 0, 0];
      for (const q of hand.points) {
        const i = 3*q.k, m = t.im[q.k], X = t.X, V = t.V, give = j => { V[i] += j[0]*m; V[i+1] += j[1]*m; V[i+2] += j[2]*m; };
        if (first) give(q.lam);
        one(q.lam, [X[i], X[i+1], X[i+2]], [V[i], V[i+1], V[i+2]], m, hand.k/n, hand.d/n, hand.most/n, add(hand.target, q.off), give); f = add(f, q.lam);
      }
      hand.lam = f;
    } else {
      const x = t.world(hand.local), r = sub(x, t.p), give = j => t.push(j[0], j[1], j[2], r[0], r[1], r[2]);
      if (first) give(hand.lam);
      const free = Math.max(t.loose(r[0], r[1], r[2], 1, 0, 0), t.loose(r[0], r[1], r[2], 0, 1, 0), t.loose(r[0], r[1], r[2], 0, 0, 1));
      one(hand.lam, x, t.velocityAt(x), free, hand.k, hand.d, hand.most, hand.target, give);
    }
    hand.force = norm(hand.lam)/h;
  }

  // ---- time
  run(seconds, each) { for (let k = Math.round(seconds/this.dt); k > 0; k--) { this.step(); if (each) each(this); } }
  step() {
    const h = this.h, dt = this.dt;
    for (const p of this.pairs) { this.gather(p, dt); p.force = 0; p.push = [0, 0, 0]; }
    for (const c of this.cloths) { this.steady(c, dt); this.gatherCloth(c, dt); c.force = {}; }
    const list = []; for (const p of this.pairs) for (const c of p.list) list.push(c);
    for (let s = 0; s < this.sub; s++) this.substep(h, list);
    for (const p of this.pairs) {                          // the force in the pair, as the average over the step
      let fx = 0, fy = 0, fz = 0, big = 0;
      for (const c of p.list) { const k = c.side ? 1 : -1; if (!c.tot) continue; fx += k*c.tot[0]; fy += k*c.tot[1]; fz += k*c.tot[2]; const m = norm(c.tot); if (m > big) { big = m; p.where = c.A.world([c.lx, c.ly, c.lz]); } c.tot = null; }
      p.push = [fx/dt, fy/dt, fz/dt]; p.force = norm(p.push); if (this.time > 0.05) p.peak = Math.max(p.peak, p.force);
    }
    for (const c of this.cloths) for (const n in c.force) { const f = norm(c.force[n])/dt; c.force[n].size = f; if (this.time > 0.05) c.peak[n] = Math.max(c.peak[n] || 0, f); }
    this.time += dt;
    for (const j of this.joints) if (j.motor && this.time > j.motor.end - 0.01*dt) j.motor = null;
    if (this.pushes.length) this.pushes = this.pushes.filter(p => p.end > this.time + 0.01*dt);
  }
  substep(h, list) {
    const g = this.gravity(), tnow = this.time;
    for (const b of this.bodies) if (!b.fixed) {
      const f = b.force, k = b.torque; f[0] = f[1] = f[2] = k[0] = k[1] = k[2] = 0;
    }
    for (const p of this.pushes) if (tnow >= p.start - 0.01*this.dt && tnow < p.end - 0.01*this.dt) {      // whole steps, whatever the rounding
      const b = p.body, F = scale(p.force, p.ramp ? eased(tnow + 0.5*this.dt - p.start, p.end - p.ramp - p.start, p.ramp) : 1);
      if (b.isCloth) { const n = p.points.length; for (const k of p.points) for (let a = 0; a < 3; a++) { b.V[3*k+a] += h*F[a]/n*b.im[k]; this.work += F[a]/n*b.V[3*k+a]*h; } continue; }
      const x = p.local ? b.world(p.local) : b.p, t = cross(sub(x, b.p), F);
      for (let a = 0; a < 3; a++) { b.force[a] += F[a]; b.torque[a] += t[a]; }
      this.work += dot(F, b.velocityAt(x))*h;
    }
    for (const b of this.bodies) if (!b.fixed) {
      for (let a = 0; a < 3; a++) b.v[a] += h*(g[a] + b.force[a]*b.im);
      if (b.torque[0] || b.torque[1] || b.torque[2]) b.twist(h*b.torque[0], h*b.torque[1], h*b.torque[2]);
    }
    for (const c of this.cloths) { const V = c.V, keep = Math.exp(-c.drag*h); for (let k = 0; k < V.length; k += 3) { V[k] = V[k]*keep + h*g[0]/c.lag; V[k+1] = V[k+1]*keep + h*g[1]/c.lag; V[k+2] = V[k+2]*keep + h*g[2]/c.lag; } }
    for (const c of list) {
      this.place(c); c.v0 = this.closing(c); c.quick = c.s > 0 && c.pair.bounce > 0 && c.v0 < -BOUNCE_FROM;
      if (c.s > 0 && c.s/h > 50) c.n = 0;
      if (c.n || c.p1 || c.p2) this.press(c, c.n*c.nx+c.p1*c.tx+c.p2*c.ux, c.n*c.ny+c.p1*c.ty+c.p2*c.uy, c.n*c.nz+c.p1*c.tz+c.p2*c.uz);
    }
    for (const j of this.joints) { j.prepare(h, this.softJoint); j.each(r => { if (r.lam) r.apply(j.A, j.B, r.lam); }); }
    for (const c of this.cloths) this.prepareCloth(c);
    for (const x of this.hands) this.solveHand(x, true);
    for (const c of this.cloths) { this.solveThreads(c); this.solveCloth(c, true); this.solveThreads(c); }
    for (let k = 0; k < 2; k++) for (const j of this.joints) j.each(r => r.solve(j.A, j.B, true));
    for (let k = 0; k < 2; k++) for (const c of list) this.solveContact(c, true);
    for (const c of list) c.big = c.n;
    for (const c of this.cloths) this.solveCloth(c, true);
    for (const c of list) c.s += h*this.closing(c);          // where the gap will be after the move
    for (const c of this.cloths) for (const t of c.contacts) t.s += h*this.clothClosing(c, t);
    this.move(h);
    for (const x of this.hands) { this.solveHand(x, false); const at = this.handAt(x); if (x.was) this.work += dot(x.lam, sub(at, x.was))/h; x.was = at; }
    for (const j of this.joints) j.each(r => r.solve(j.A, j.B, false));
    for (let k = 0; k < 2; k++) for (const c of list) this.solveContact(c, false);     // the same order as before: the other way round, tall stacks tremble
    for (const c of list) {
      if (c.pair.bounce && c.v0 < -BOUNCE_FROM && (c.n > 0 || c.big > 0)) { const x = Math.max(-c.n, -c.kn*(this.closing(c) + c.pair.bounce*c.v0)); c.n += x; this.press(c, x*c.nx, x*c.ny, x*c.nz); }
      this.rollingDrag(c); c.load = (c.load || 0) + (c.n/h-(c.load || 0))*Math.min(1, h/0.02);
      c.fx = c.p1*c.tx+c.p2*c.ux; c.fy = c.p1*c.ty+c.p2*c.uy; c.fz = c.p1*c.tz+c.p2*c.uz;
      if (c.n) { const t = c.tot || (c.tot = [0, 0, 0]); t[0] += c.n*c.nx+c.fx; t[1] += c.n*c.ny+c.fy; t[2] += c.n*c.nz+c.fz; }
    }
    for (const c of this.cloths) { this.solveCloth(c, false); for (const t of c.contacts) if (t.n) { const f = c.force[t.b.name] || (c.force[t.b.name] = [0, 0, 0]); f[0] -= t.n*t.nx+t.fx; f[1] -= t.n*t.ny+t.fy; f[2] -= t.n*t.nz+t.fz; } }
  }
  move(h) {
    for (const b of this.bodies) if (!b.fixed) {
      const p = b.p, v = b.v, w = b.w, q = b.q; p[0] += h*v[0]; p[1] += h*v[1]; p[2] += h*v[2];
      if (!w[0] && !w[1] && !w[2]) continue;
      const L = mul3(b.R, mul3(b.J, tmul3(b.R, w)));       // the turning momentum stays; the turning speed follows from it
      const turned = (x, y, z) => { const d = qmul([0, x*h/2, y*h/2, z*h/2], q); b.q = qunit([q[0]+d[0], q[1]+d[1], q[2]+d[2], q[3]+d[3]]); b.turn(); return mul3(b.R, mul3(b.Ji, tmul3(b.R, L))); };
      let n = turned(w[0], w[1], w[2]); n = turned((w[0]+n[0])/2, (w[1]+n[1])/2, (w[2]+n[2])/2);
      w[0] = n[0]; w[1] = n[1]; w[2] = n[2];
    }
    for (const c of this.cloths) {                         // no point of cloth moves further in one small step than a part of its own mesh
      const X = c.X, V = c.V, far = 0.35*c.gap/h;
      for (let k = 0; k < X.length; k += 3) { const v = Math.hypot(V[k], V[k+1], V[k+2]); if (v > far) { V[k] *= far/v; V[k+1] *= far/v; V[k+2] *= far/v; } X[k] += h*V[k]; X[k+1] += h*V[k+1]; X[k+2] += h*V[k+2]; }
    }
  }
  gravity() { if (!this.slope) return this.g; const s = Math.sin(this.slope), c = Math.cos(this.slope), g = this.g; return [g[0]*c - g[2]*s, g[1], g[2]*c + g[0]*s]; }   // a tilted floor is a turned pull
  energy() {
    const g = this.gravity(); let e = 0;
    for (const b of this.bodies) if (!b.fixed) { const l = tmul3(b.R, b.w); e += b.m*dot(b.v, b.v)/2 + dot(l, mul3(b.J, l))/2 - b.m*dot(g, b.p); }
    for (const j of this.joints) if (j.spring) e += j.spring*(j.value-j.spring_rest)**2/2;
    for (const c of this.cloths) for (let k = 0; k < c.n; k++) { const i = 3*k; e += c.mass[k]*((c.V[i]**2+c.V[i+1]**2+c.V[i+2]**2)/2 - g[0]*c.X[i]-g[1]*c.X[i+1]-g[2]*c.X[i+2]); }
    return e;
  }

  // ---- the state, to start again from
  save() { return {bodies: this.bodies.map(b => [b.p.slice(), b.q.slice(), b.v.slice(), b.w.slice()]), joints: this.joints.map(j => j.value), cloths: this.cloths.map(c => [c.X.slice(), c.V.slice()])}; }
  reset() {
    this.bodies.forEach((b, k) => { const s = this.start.bodies[k]; b.p = s[0].slice(); b.q = s[1].slice(); b.v = s[2].slice(); b.w = s[3].slice(); b.turn(); });
    this.joints.forEach((j, k) => { j.value = this.start.joints[k]; j.motor = null; for (const r in j.rows) j.rows[r].lam = 0; });
    this.cloths.forEach((c, k) => { c.X.set(this.start.cloths[k][0]); c.V.set(this.start.cloths[k][1]); c.lam.fill(0); c.live = new Map(); c.contacts = []; c.force = {}; c.peak = {}; });
    for (const p of this.pairs) { p.live.clear(); p.list = []; p.force = p.peak = 0; }
    this.hands = []; this.pushes = this.given(); this.time = 0; this.work = 0; this.energy0 = this.energy();
  }

  given() { return (this.scene.forces || []).map(f => { const b = this.byName[f.body]; return {body: b, local: f.at ? sub(scale(f.at, MM), b.centre) : null, force: f.force, start: f.start, end: f.end === null ? Infinity : f.end}; }); }

  // ---- what the scene lets a person change
  setMass(name, grams) {
    const t = this.byName[name], k = grams*1e-3/t.m; t.m *= k;
    if (t.isCloth) for (let i = 0; i < t.n; i++) { t.mass[i] *= k; t.im[i] /= k; } else { t.im = 1/t.m; t.J = t.J.map(x => x*k); t.Ji = t.Ji.map(x => x/k); t.turn(); }
  }
  setFriction(name, f) {
    const t = this.byName[name]; if (t.isCloth) t.friction = f; else for (const s of t.shapes) s.friction = f;
    for (const p of this.pairs) p.friction = Math.sqrt(p.a.friction*p.b.friction);
    for (const c of this.cloths) c.live = new Map();
  }

  // ---- reading it
  spot(name) { const t = this.byName[name]; if (!t.isCloth) return t.p.slice(); const p = [0, 0, 0]; for (let k = 0; k < t.n; k++) for (let a = 0; a < 3; a++) p[a] += t.X[3*k+a]*t.mass[k]/t.m; return p; }
  frameOf(b) { return sub(b.p, mul3(b.R, b.centre)); }
  touching(a, b) { return this.forceBetween(a, b) > 1e-4; }
  forceBetween(a, b, peak) {                               // newtons, now or the most so far
    let f = 0;
    for (const p of this.pairs) if ((p.A.name === a || p.A.group === a) && (p.B.name === b || p.B.group === b) || (p.A.name === b || p.A.group === b) && (p.B.name === a || p.B.group === a)) f += peak ? p.peak : p.force;
    for (const c of this.cloths) for (const [x, y] of [[a, b], [b, a]]) if (c.name === x) f += peak ? c.peak[y] || 0 : (c.force[y] || {size: 0}).size || 0;
    return f;
  }
  inside(names, box, on) {                                 // how many have their middle in a box drawn in the scene; with "on" it rides on that part
    const b = on ? this.byName[on] : null, was = b ? this.drawn.bodies[this.bodies.indexOf(b)] : null; let n = 0;
    for (const name of names) { let p = this.spot(name); if (b) p = add(mul3(qmat(was[1]), b.local(p)), was[0]); if ([0, 1, 2].every(a => p[a] >= box[0][a]*MM && p[a] <= box[1][a]*MM)) n++; }
    return n;
  }
  tilt(name) { const b = this.byName[name], k = this.bodies.indexOf(b), q = this.drawn.bodies[k][1], R = qmat(q), up = tmul3(R, [0, 0, 1]); return Math.acos(Math.max(-1, Math.min(1, mul3(b.R, up)[2])))/DEG; }
  travel(name) { const t = this.byName[name], now = this.spot(name), k = t.isCloth ? this.cloths.indexOf(t) : this.bodies.indexOf(t); let was;
    if (t.isCloth) { was = [0, 0, 0]; const X = this.start.cloths[k][0]; for (let i = 0; i < t.n; i++) for (let a = 0; a < 3; a++) was[a] += X[3*i+a]*t.mass[i]/t.m; } else was = this.start.bodies[k][0];
    return sub(now, was); }
  speed(name) { const t = this.byName[name]; if (!t.isCloth) return norm(t.v); let s = [0, 0, 0]; for (let k = 0; k < t.n; k++) for (let a = 0; a < 3; a++) s[a] += t.V[3*k+a]*t.mass[k]/t.m; return norm(s); }
}

// ---- what a button does, what a readout shows, and the checks: the same code for the page and for a run without one
function act(world, a) {
  if (a.reset) { world.reset(); return; }
  const now = world.time + (a.after || 0), end = now + (a.for || 0.3);
  if (a.slope !== undefined) { world.slope = a.slope*DEG; return; }
  if (a.drive) { const j = world.byName[a.drive].joint, turn = j.kind !== "slide"; j.motor = {speed: a.speed*(turn ? DEG : MM), most: a.most*(turn ? MM : 1), end}; return; }
  const b = world.byName[a.on];
  if (a.lift) { b.p = add(b.p, scale(a.lift, MM)); b.v = [0, 0, 0]; b.w = [0, 0, 0]; return; }
  if (b.isCloth) world.pushes.push({body: b, points: a.at ? world.nearest(b, world.drawn.cloths[world.cloths.indexOf(b)][0], scale(a.at, MM)) : Array.from({length: b.n}, (_, k) => k), force: a.force, start: now, end: end+0.1, ramp: 0.1});
  else {                                                   // "at" is where the design is drawn; from there it rides on the part
    const [p, q] = world.drawn.bodies[world.bodies.indexOf(b)];
    world.pushes.push({body: b, local: a.at ? tmul3(qmat(q), sub(scale(a.at, MM), p)) : null, force: a.force, start: now, end: end+0.05, ramp: 0.05});
  }
}
/* A push comes on over a moment and goes off over the same moment, so force times time is what was asked for. */
const eased = (t, whole, ramp) => Math.max(0, Math.min(1, t/ramp) - Math.max(0, Math.min(1, (t-whole)/ramp)));
const UNIT = {travel: "mm", rise: "mm", speed: "mm/s", tilt: "deg", force: "N", joint: "deg", touching: ""};
function measure(world, r) {
  const t = r.of ? world.byName[r.of] : null;
  if (r.what === "travel") { const d = world.travel(r.of); return (r.along ? dot(d, unit(r.along)) : norm(d))/MM; }
  if (r.what === "rise") return world.travel(r.of)[2]/MM;
  if (r.what === "speed") return world.speed(r.of)/MM;
  if (r.what === "tilt") return world.tilt(r.of);
  if (r.what === "joint") return t.joint.value/(t.joint.kind === "slide" ? MM : DEG);
  if (r.what === "inside") return world.inside(r.of, r.box, r.on);
  if (r.what === "force") return world.forceBetween(r.between[0], r.between[1]);
  return world.touching(r.between[0], r.between[1]) ? 1 : 0;
}
const unitOf = (world, r) => r.what === "inside" ? "of "+r.of.length : r.what === "joint" && world.byName[r.of].joint.kind === "slide" ? "mm" : UNIT[r.what];
/* Every check of the scene: start again, do what it says, look at the end of it, or at the most on the way. */
function check(world, tests) {
  const slope = world.slope, out = tests.map(test => {
    world.reset(); world.slope = 0; for (const a of test.do) act(world, a);
    const most = test.expect.map(() => 0); let worst = 0;
    world.run(test.seconds, w => { test.expect.forEach((e, k) => { if (e.peak) { const v = measure(w, e); if (Math.abs(v) > Math.abs(most[k])) most[k] = v; } }); worst = Math.max(worst, w.energy() - w.energy0 - w.work); });
    const results = test.expect.map((e, k) => { const v = e.peak ? most[k] : measure(world, e); return {...e, value: v, unit: unitOf(world, e), ok: Number.isFinite(v) && (e.above === undefined || v > e.above) && (e.below === undefined || v < e.below)}; });
    return {name: test.name, ok: results.every(r => r.ok), results, energy_made: worst};
  });
  world.reset(); world.slope = slope;
  return out;
}

return {World, act, measure, unitOf, check, MM, DEG, mul3, tmul3, cross, dot, add, sub, scale, norm, unit, perp, qmat, qeuler, qalong, massOfMesh, distanceGrid, distanceTo, SD, surfacePoints, rowCrossings, closestOnTriangle, boxOf, shapeMesh, inverse3, matmul, transpose};
})();
if (typeof module !== "undefined") module.exports = TryEngine;
