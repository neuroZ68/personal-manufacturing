/* The stress estimate of a "try it" page: where a part bends and where it would break first.

   Written for this skill, no other library beyond try-engine.js. It reads the same case as fea_run.py
   (material, holds, loads, "where" regions), and works in mm, N and MPa. It is the quick look; fea_run.py,
   with a mesh that follows the surface, is the careful one.

   How it works
     Bricks    the part is cut into equal bricks that fit its box exactly. A brick the surface passes through
               counts for the share of it that is filled. Bricks bend properly (incompatible modes).
     Solving   conjugate gradients with a multigrid V-cycle, every direction of every load on its own, so that
               turning or scaling a load afterwards costs nothing.
     Reading   stress is taken at the corners of the bricks and averaged where they meet.
     Twice     first with fewer bricks, then with all of them: the change between the two says how settled it is.
     Left out  yielding, contact, creep, buckling, layers and infill (the part is solid and the same in every
               direction). A peak right at a held or loaded face is an artefact and is not counted. */
"use strict";
const StressEngine = (() => {
const T = typeof TryEngine !== "undefined" ? TryEngine : require("./try-engine.js");
const {cross, dot, sub, add, scale, norm, unit} = T;
const CORNER = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]];

// ---- one brick: its stiffness, and the stress at its corners, for E = 1
function brick(size, nu) {
  const c = 1/((1+nu)*(1-2*nu)), l = c*nu, g = 1/(2*(1+nu)), D = [[c*(1-nu),l,l,0,0,0],[l,c*(1-nu),l,0,0,0],[l,l,c*(1-nu),0,0,0],[0,0,0,g,0,0],[0,0,0,0,g,0],[0,0,0,0,0,g]];
  const strain = (x, y, z) => {                            // 6 x 33: the corners, then the three bending shapes of u, v and w
    const B = Array.from({length: 6}, () => new Float64Array(33));
    const put = (k, dx, dy, dz) => { B[0][k] = dx; B[1][k+1] = dy; B[2][k+2] = dz; B[3][k] = dy; B[3][k+1] = dx; B[4][k+1] = dz; B[4][k+2] = dy; B[5][k] = dz; B[5][k+2] = dx; };
    CORNER.forEach((p, n) => { const [a, b, d] = p.map(v => 2*v-1); put(3*n, a*(1+b*y)*(1+d*z)/4/size[0], b*(1+a*x)*(1+d*z)/4/size[1], d*(1+a*x)*(1+b*y)/4/size[2]); });
    put(24, -4*x/size[0], 0, 0); put(27, 0, -4*y/size[1], 0); put(30, 0, 0, -4*z/size[2]);
    return B;
  };
  const F = Array.from({length: 33}, () => new Float64Array(33)), G = 1/Math.sqrt(3), w = size[0]*size[1]*size[2]/8;
  for (const x of [-G, G]) for (const y of [-G, G]) for (const z of [-G, G]) {
    const B = strain(x, y, z), DB = D.map(r => { const o = new Float64Array(33); for (let k = 0; k < 6; k++) if (r[k]) for (let j = 0; j < 33; j++) o[j] += r[k]*B[k][j]; return o; });
    for (let i = 0; i < 33; i++) for (let j = 0; j < 33; j++) { let s = 0; for (let k = 0; k < 6; k++) s += B[k][i]*DB[k][j]; F[i][j] += w*s; }
  }
  // take out the nine bending shapes: a = -A^-1 C' u
  const A = Array.from({length: 9}, (_, i) => { const r = new Float64Array(33); for (let j = 0; j < 9; j++) r[j] = F[24+i][24+j]; for (let j = 0; j < 24; j++) r[9+j] = F[24+i][j]; return r; });
  for (let p = 0; p < 9; p++) { const d = A[p][p]; for (let j = 0; j < 33; j++) A[p][j] /= d; for (let i = 0; i < 9; i++) if (i !== p && A[i][p]) { const f = A[i][p]; for (let j = 0; j < 33; j++) A[i][j] -= f*A[p][j]; } }
  const K = new Float64Array(576);
  for (let i = 0; i < 24; i++) for (let j = 0; j < 24; j++) { let s = F[i][j]; for (let k = 0; k < 9; k++) s -= F[i][24+k]*A[k][9+j]; K[24*i+j] = s; }
  for (let i = 0; i < 24; i++) for (let j = 0; j < i; j++) K[24*i+j] = K[24*j+i] = (K[24*i+j]+K[24*j+i])/2;
  const S = CORNER.map(p => {                              // stress at each corner: 6 x 24
    const B = strain(...p.map(v => 2*v-1)), E = B.map(r => { const o = new Float64Array(24); for (let j = 0; j < 24; j++) { o[j] = r[j]; for (let k = 0; k < 9; k++) o[j] -= r[24+k]*A[k][9+j]; } return o; }), o = new Float64Array(144);
    for (let i = 0; i < 6; i++) for (let j = 0; j < 24; j++) { let s = 0; for (let k = 0; k < 6; k++) s += D[i][k]*E[k][j]; o[24*i+j] = s; }
    return o;
  });
  return {K, S};
}

// ---- the part as bricks
function bricks(V, I, budget) {
  const [lo, hi] = T.boxOf(V), L = sub(hi, lo), volume = T.massOfMesh(V, I).volume;
  if (!(volume > 0)) throw new Error("the part has no inside: its surface is open or turned inside out");
  let c = Math.cbrt(volume/budget); const most = 6e6;
  while (L.reduce((n, l) => n*Math.max(1, Math.round(l/c)), 1) > most) c *= 1.05;
  const n = L.map(l => Math.max(1, Math.round(l/c))), d = L.map((l, a) => l/n[a]), Q = 4, F = new Float32Array(n[0]*n[1]*n[2]);
  const {rows, odd} = T.rowCrossings(V, I, lo[1]+d[1]/Q/2, lo[2]+d[2]/Q/2, d[1]/Q, d[2]/Q, n[1]*Q, n[2]*Q);
  rows.forEach((r, at) => {
    const j = Math.floor((at % (n[1]*Q))/Q), k = Math.floor(at/(n[1]*Q)/Q), base = (k*n[1]+j)*n[0];
    for (let q = 0; q + 1 < r.length; q += 2) {
      const a = (r[q]-lo[0])/d[0], b = (r[q+1]-lo[0])/d[0];
      for (let i = Math.max(0, Math.floor(a)); i < n[0] && i < b; i++) F[base+i] += (Math.min(b, i+1) - Math.max(a, i))/(Q*Q);
    }
  });
  return {n, d, lo, hi, F, volume, odd};
}

// ---- regions, as fea_run.py reads them
function inside(where, p, N) {
  if (where.box) for (let a = 0; a < 3; a++) if (p[a] < where.box[0][a] || p[a] > where.box[1][a]) return false;
  if (where.plane) { const w = where.plane.within === undefined ? 0.2 : where.plane.within; if (Math.abs(dot(sub(p, where.plane.point), unit(where.plane.normal))) > w) return false; }
  if (where.cylinder) {
    const c = where.cylinder, u = unit(c.axis), r = sub(p, c.point), t = dot(r, u), q = norm(sub(r, scale(u, t))), slack = 1e-3 + 0.01*c.radius;
    if (q > c.radius + slack || (c.radius_inner !== undefined && q < c.radius_inner - slack) || (c.between && (t < c.between[0] - 1e-6 || t > c.between[1] + 1e-6))) return false;
  }
  if (where.sphere && norm(sub(p, where.sphere.centre)) > where.sphere.radius) return false;
  if (where.facing && dot(N, unit(where.facing)) < Math.cos((where.within_deg === undefined ? 30 : where.within_deg)*T.DEG)) return false;
  if (where.except && inside(where.except, p, N)) return false;
  return true;
}
/* The surface as small patches: middle, outward normal, area. */
function patches(V, I, gap) {
  const P = [];
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [0, 1, 2].map(k => [V[3*I[t+k]], V[3*I[t+k]+1], V[3*I[t+k]+2]]), e = cross(sub(b, a), sub(c, a)), l = norm(e); if (l < 1e-12) continue;
    const N = scale(e, 1/l), n = Math.min(400, Math.max(1, Math.ceil(Math.max(norm(sub(a, b)), norm(sub(b, c)), norm(sub(c, a)))/gap))), s = l/2/(n*n);
    for (let i = 0; i < n; i++) for (let j = 0; j < 2*(n-i)-1; j++) {
      const h = j >> 1, up = j & 1, u = (i + (up ? 2/3 : 1/3))/n, v = (h + (up ? 2/3 : 1/3))/n, w = 1-u-v;
      P.push(w*a[0]+u*b[0]+v*c[0], w*a[1]+u*b[1]+v*c[1], w*a[2]+u*b[2]+v*c[2], N[0], N[1], N[2], s);
    }
  }
  return P;
}
function choose(P, where, what) {
  const out = []; let area = 0;
  for (let k = 0; k < P.length; k += 7) if (inside(where, [P[k], P[k+1], P[k+2]], [P[k+3], P[k+4], P[k+5]])) { out.push(k); area += P[k+6]; }
  if (!out.length) throw new Error(`${what}: no part of the surface lies in that region`);
  return {at: out, area};
}

// ---- the model at one brick size
class Model {
  constructor(part, budget, nu) {
    const g = bricks(part.V, part.I, budget); Object.assign(this, g); this.part = part; this.nu = nu;
    const [nx, ny, nz] = g.n; this.brick = brick(g.d, nu); this.gap = Math.min(...g.d);
    this.P = patches(part.V, part.I, 0.5*this.gap);
    this.sx = nx+1; this.sxy = (nx+1)*(ny+1);
  }
  cellAt(p, N) {                                           // the filled brick behind a point of the surface, and where in it the point lies
    const {n, d, lo, on} = this, q = N ? 0.3*this.gap : 0, i0 = [0, 1, 2].map(a => Math.max(0, Math.min(n[a]-1, Math.floor((p[a]-(N ? N[a]*q : 0)-lo[a])/d[a]))));
    let best = -1, far = Infinity, bi = null;
    for (let r = 0; r <= 2 && best < 0; r++) for (let z = -r; z <= r; z++) for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) {
      if (Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) !== r) continue;
      const i = i0[0]+x, j = i0[1]+y, k = i0[2]+z; if (i < 0 || j < 0 || k < 0 || i >= n[0] || j >= n[1] || k >= n[2]) continue;
      const c = (k*n[1]+j)*n[0]+i; if (!on[c]) continue;
      const e = Math.hypot((i+0.5)*d[0]+lo[0]-p[0], (j+0.5)*d[1]+lo[1]-p[1], (k+0.5)*d[2]+lo[2]-p[2]) - 0.5*this.gap*this.F[c]; if (e < far) { far = e; best = c; bi = [i, j, k]; }
    }
    if (best < 0) return null;
    const f = bi.map((i, a) => Math.max(0, Math.min(1, (p[a]-lo[a])/d[a]-i)));
    return {base: (bi[2]*(n[1]+1)+bi[1])*(n[0]+1)+bi[0], w: CORNER.map(c => (c[0] ? f[0] : 1-f[0])*(c[1] ? f[1] : 1-f[1])*(c[2] ? f[2] : 1-f[2]))};
  }
  corner(base, k) { const c = CORNER[k]; return base + c[0] + c[1]*this.sx + c[2]*this.sxy; }

  /* Loads that balance need no hold: the fewest single supports that stop the part drifting, far apart. */
  supports() {
    const {n, on, F} = this, ends = []; for (let k = 0; k < 8; k++) { let best = -Infinity, at = null; for (let c = 0; c < on.length; c++) if (on[c] && F[c] > 0.5) { const p = [c % n[0], Math.floor(c/n[0]) % n[1], Math.floor(c/(n[0]*n[1]))], s = p.reduce((q, v, a) => q + (k >> a & 1 ? 1 : -1)*v*this.d[a], 0); if (s > best) { best = s; at = p; } } ends.push(at.map((v, a) => v + (k >> a & 1))); }
    const L = sub(this.hi, this.lo), R = norm(L)/2, rows = [], out = new Map();
    while (rows.length < 6) {
      let best = 0, pick = null;
      for (const g of ends) for (let a = 0; a < 3; a++) { const u = [0, 0, 0]; u[a] = 1; const r = g.map((v, q) => (v*this.d[q]-L[q]/2)/R), v = [...u, ...cross(r, u)]; for (const w of rows) { const s = v.reduce((q, x, i) => q + x*w[i], 0); for (let i = 0; i < 6; i++) v[i] -= s*w[i]; } const l = Math.hypot(...v); if (l > best + 1e-9) { best = l; pick = [g, a, v.map(x => x/l)]; } }
      if (best < 1e-3) break;
      rows.push(pick[2]); const g = pick[0][2]*this.sxy + pick[0][1]*this.sx + pick[0][0]; out.set(g, (out.get(g) || 0) | 1 << pick[1]);
    }
    return out;
  }
  hold(holds, balanced) {
    const {n, F} = this, [nx, ny, nz] = n, many = nx*ny*nz; this.on = new Uint8Array(many);
    for (let c = 0; c < many; c++) if (F[c] > 0.06) this.on[c] = 1;
    const fixed = new Map(); this.holds = holds.map((h, q) => {
      const some = choose(this.P, h.where, h.name || `hold ${q+1}`), W = new Map(); let most = 0;
      for (const k of some.at) { const s = this.cellAt([this.P[k], this.P[k+1], this.P[k+2]], [this.P[k+3], this.P[k+4], this.P[k+5]]); if (!s) continue; s.w.forEach((w, a) => { const g = this.corner(s.base, a), v = (W.get(g) || 0) + w*this.P[k+6]; W.set(g, v); most = Math.max(most, v); }); }
      const dirs = [0, 1, 2].filter(a => (h.fix || "xyz").includes("xyz"[a])), list = [];
      for (const [g, v] of W) if (v > 0.2*most) { list.push(g); fixed.set(g, (fixed.get(g) || 0) | dirs.reduce((m, a) => m | 1 << a, 0)); }
      return {name: h.name || `hold ${q+1}`, fix: h.fix || "xyz", area: some.area, nodes: list, dirs, marks: some.at.map(k => [this.P[k], this.P[k+1], this.P[k+2]])};
    });
    if (balanced) { const some = this.supports(), nodes = [...some.keys()]; for (const [g, m] of some) fixed.set(g, (fixed.get(g) || 0) | m); this.holds.push({name: "supports", fix: "3-2-1", area: 0, nodes, dirs: [0, 1, 2], marks: [], balanced: true}); }
    // only what hangs together with a hold can carry anything
    const seen = new Uint8Array(many), queue = [];
    for (const g of fixed.keys()) { const x = g % this.sx, y = Math.floor(g/this.sx) % (ny+1), z = Math.floor(g/this.sxy); for (let k = 0; k < 8; k++) { const i = x-CORNER[k][0], j = y-CORNER[k][1], l = z-CORNER[k][2]; if (i < 0 || j < 0 || l < 0 || i >= nx || j >= ny || l >= nz) continue; const c = (l*ny+j)*nx+i; if (this.on[c] && !seen[c]) { seen[c] = 1; queue.push(c); } } }
    for (let q = 0; q < queue.length; q++) {
      const c = queue[q], i = c % nx, j = Math.floor(c/nx) % ny, l = Math.floor(c/(nx*ny));
      for (const [ok, m] of [[i > 0, c-1], [i < nx-1, c+1], [j > 0, c-nx], [j < ny-1, c+nx], [l > 0, c-nx*ny], [l < nz-1, c+nx*ny]]) if (ok && this.on[m] && !seen[m]) { seen[m] = 1; queue.push(m); }
    }
    let all = 0, kept = 0; for (let c = 0; c < many; c++) if (this.on[c]) { all += F[c]; if (seen[c]) kept += F[c]; else this.on[c] = 0; }
    this.apart = 1 - kept/all;
    // number the corners that are used
    const id = this.id = new Int32Array((nx+1)*(ny+1)*(nz+1)).fill(-1), cells = this.cells = queue.sort((a, b) => a-b), E = this.E = new Uint32Array(8*cells.length), f = this.f = new Float64Array(cells.length); let N = 0;
    cells.forEach((c, e) => { const i = c % nx, j = Math.floor(c/nx) % ny, l = Math.floor(c/(nx*ny)), base = l*this.sxy + j*this.sx + i; f[e] = Math.min(1, F[c]); for (let k = 0; k < 8; k++) { const g = this.corner(base, k); if (id[g] < 0) id[g] = N++; E[8*e+k] = id[g]; } });
    this.N = N; this.pos = new Float64Array(3*N);
    for (let g = 0; g < id.length; g++) if (id[g] >= 0) { const m = 3*id[g]; this.pos[m] = this.lo[0]+(g % this.sx)*this.d[0]; this.pos[m+1] = this.lo[1]+(Math.floor(g/this.sx) % (ny+1))*this.d[1]; this.pos[m+2] = this.lo[2]+Math.floor(g/this.sxy)*this.d[2]; }
    this.free = new Uint8Array(3*N).fill(1);
    for (const [g, m] of fixed) if (id[g] >= 0) for (let a = 0; a < 3; a++) if (m >> a & 1) this.free[3*id[g]+a] = 0;
    for (const h of this.holds) h.nodes = h.nodes.map(g => id[g]).filter(k => k >= 0);
    this.steady();
    this.levels = multigrid(this);
  }
  steady() {                                               // the holds have to stop all six ways of moving as a whole
    const c = scale(add(this.lo, this.hi), 0.5), R = norm(sub(this.hi, this.lo))/2, G = Array.from({length: 6}, () => new Float64Array(6)); let count = 0;
    for (let k = 0; k < this.free.length; k++) if (!this.free[k]) { const m = 3*Math.floor(k/3), a = k % 3, u = [0, 0, 0]; u[a] = 1; const r = scale(sub([this.pos[m], this.pos[m+1], this.pos[m+2]], c), 1/R), t = cross(r, u), v = [...u, ...t]; count++; for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) G[i][j] += v[i]*v[j]; }
    let rank = 0; const left = new Set([0, 1, 2, 3, 4, 5]);
    while (left.size) { let p = -1; for (const i of left) if (p < 0 || G[i][i] > G[p][p]) p = i; if (G[p][p] < 1e-7*count + 1e-12) break; rank++; left.delete(p); for (const i of left) { const q = G[i][p]/G[p][p]; for (const j of left) G[i][j] -= q*G[p][j]; } }
    if (rank < 6) throw new Error("the holds leave the part free to slide or turn: hold it in more directions or at a second place");
  }

  /* Spread a force and a turning moment over a region, as pushes on the corners. */
  load(where, what) {
    const P = this.P, some = choose(P, where, what); let c = [0, 0, 0];
    for (const k of some.at) c = add(c, scale([P[k], P[k+1], P[k+2]], P[k+6]/some.area));
    const J = [0, 0, 0, 0, 0, 0, 0, 0, 0];
    for (const k of some.at) { const r = sub([P[k], P[k+1], P[k+2]], c), rr = dot(r, r); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) J[3*i+j] += P[k+6]*((i === j ? rr : 0) - r[i]*r[j]); }
    const spots = some.at.map(k => ({r: sub([P[k], P[k+1], P[k+2]], c), a: P[k+6], N: [P[k+3], P[k+4], P[k+5]], s: this.cellAt([P[k], P[k+1], P[k+2]], [P[k+3], P[k+4], P[k+5]])})).filter(s => s.s);
    if (!spots.length) throw new Error(`${what}: that piece of the part does not hang together with a hold`);
    const area = spots.reduce((s, x) => s+x.a, 0), most = Math.max(J[0], J[4], J[8]), Ji = most > 0 ? T.inverse3(J.map((x, k) => x + (k % 4 ? 0 : 1e-6*most))) : null;
    const make = push => { const b = new Float64Array(3*this.N); for (const s of spots) { const t = push(s); for (let k = 0; k < 8; k++) { const m = 3*this.id[this.corner(s.s.base, k)]; for (let a = 0; a < 3; a++) b[m+a] += s.s.w[k]*s.a*t[a]; } } return b; };
    return {area: some.area, centre: c, marks: some.at.map(k => [P[k], P[k+1], P[k+2]]),
      vector: (force, at, torque) => { const M = add(at ? cross(sub(at, c), force) : [0, 0, 0], torque || [0, 0, 0]), w = Ji && norm(M) ? T.mul3(Ji, M) : [0, 0, 0]; return make(s => add(scale(force, 1/area), cross(w, s.r))); },
      pressure: p => make(s => scale(s.N, -p))};
  }

  // ---- after the solving
  stress(u) {                                              // six numbers a corner (xx yy zz xy yz zx), for E = 1
    const {E, f, N} = this, S = this.brick.S, out = new Float64Array(6*N), W = new Float64Array(N), e = new Float64Array(24);
    for (let c = 0; c < f.length; c++) {
      for (let k = 0; k < 8; k++) { const m = 3*E[8*c+k]; e[3*k] = u[m]; e[3*k+1] = u[m+1]; e[3*k+2] = u[m+2]; }
      const w = f[c]*f[c];
      for (let k = 0; k < 8; k++) { const M = S[k], o = 6*E[8*c+k]; W[E[8*c+k]] += w; for (let i = 0; i < 6; i++) { let s = 0; for (let j = 0; j < 24; j++) s += M[24*i+j]*e[j]; out[o+i] += w*s; } }
    }
    for (let k = 0; k < N; k++) for (let i = 0; i < 6; i++) out[6*k+i] /= W[k];
    this.weight = W; return out;
  }
  /* Where to read the results for points of a drawn surface. */
  readers(V) {
    const n = V.length/3, at = new Int32Array(8*n), w = new Float32Array(8*n);
    for (let k = 0; k < n; k++) { const s = this.cellAt([V[3*k], V[3*k+1], V[3*k+2]], null); if (!s) { at[8*k] = -1; continue; } for (let j = 0; j < 8; j++) { at[8*k+j] = this.id[this.corner(s.base, j)]; w[8*k+j] = s.w[j]; } }
    return {n, at, w};
  }
}

// ---- multigrid
function gridLevel(E, nodes, n, id) { return {E, N: nodes, n, id, count: E.length/8}; }
function multigrid(m) {
  const K = m.brick.K, levels = [Object.assign(gridLevel(m.E, m.N, m.n, m.id), {f: m.f, K, free: m.free, cells: m.cells})];
  const L0 = levels[0]; L0.diag = new Float64Array(3*m.N);
  for (let e = 0; e < L0.count; e++) for (let k = 0; k < 8; k++) for (let a = 0; a < 3; a++) L0.diag[3*m.E[8*e+k]+a] += m.f[e]*K[(3*k+a)*25];
  for (let k = 0; k < L0.diag.length; k++) if (!m.free[k]) L0.diag[k] = 0;
  while (3*levels[levels.length-1].N > 1200 && levels.length < 9) { const c = coarser(levels[levels.length-1]); if (c.N >= 0.9*levels[levels.length-1].N) break; levels.push(c); }
  const last = levels[levels.length-1]; last.factor = 3*last.N <= 3000 ? cholesky(last) : null;
  for (const l of levels) { l.inv = new Float64Array(3*l.N); for (let k = 0; k < l.inv.length; k++) l.inv[k] = l.diag[k] > 0 ? 1/l.diag[k] : 0; l.top = 1.15*largest(l); for (const v of ["x", "b", "r", "p", "q"]) l[v] = new Float64Array(3*l.N); }
  return levels;
}
function coarser(l) {
  const n = l.n, half = n.map(v => v > 1 ? 2 : 1), nc = n.map((v, a) => Math.ceil(v/half[a])), sx = nc[0]+1, sxy = sx*(nc[1]+1), id = new Int32Array(sxy*(nc[2]+1)).fill(-1), at = new Map(), E = [], cells = []; let N = 0;
  const parent = new Int32Array(l.count), child = new Uint8Array(l.count);
  for (let e = 0; e < l.count; e++) {
    const c = l.cells[e], p = [c % n[0], Math.floor(c/n[0]) % n[1], Math.floor(c/(n[0]*n[1]))], q = p.map((v, a) => Math.floor(v/half[a])), g = (q[2]*nc[1]+q[1])*nc[0]+q[0];
    child[e] = p.reduce((s, v, a) => s | (v - q[a]*half[a]) << a, 0);
    let k = at.get(g); if (k === undefined) { k = cells.length; at.set(g, k); cells.push(g); const base = q[2]*sxy + q[1]*sx + q[0]; for (const d of CORNER) { const o = base + d[0] + d[1]*sx + d[2]*sxy; if (id[o] < 0) id[o] = N++; E.push(id[o]); } }
    parent[e] = k;
  }
  const W = Array.from({length: 8}, (_, c) => { const w = new Float64Array(64); CORNER.forEach((a, i) => CORNER.forEach((A, j) => { let v = 1; for (let k = 0; k < 3; k++) { const t = half[k] === 2 ? ((c >> k & 1) + a[k])/2 : a[k]; v *= A[k] ? t : 1-t; } w[8*i+j] = v; })); return w; });
  const M = new Float64Array(576*cells.length), tmp = new Float64Array(576), own = new Float64Array(576);
  const fold = (K, s, w, o) => {                           // o += s W' K W
    tmp.fill(0);
    for (let i = 0; i < 24; i++) for (let b = 0; b < 8; b++) { const v0 = K[24*i+3*b], v1 = K[24*i+3*b+1], v2 = K[24*i+3*b+2]; if (!v0 && !v1 && !v2) continue; for (let B = 0; B < 8; B++) { const q = w[8*b+B]; if (q) { tmp[24*i+3*B] += q*v0; tmp[24*i+3*B+1] += q*v1; tmp[24*i+3*B+2] += q*v2; } } }
    for (let a = 0; a < 8; a++) for (let A = 0; A < 8; A++) { const q = s*w[8*a+A]; if (q) for (let x = 0; x < 3; x++) { const r = 24*(3*a+x), t = o + 24*(3*A+x); for (let j = 0; j < 24; j++) M[t+j] += q*tmp[r+j]; } }
  };
  let ready = null;
  if (l.f) { ready = W.map((w, c) => { const keep = M.slice(0, 576); M.fill(0, 0, 576); fold(l.K, 1, w, 0); const r = M.slice(0, 576); M.set(keep, 0); return r; }); }
  for (let e = 0; e < l.count; e++) {
    const o = 576*parent[e], c = child[e];
    if (l.f) {
      let plain = true; for (let k = 0; k < 8 && plain; k++) { const m = 3*l.E[8*e+k]; plain = l.free[m] && l.free[m+1] && l.free[m+2]; }
      if (plain) { const R = ready[c], s = l.f[e]; for (let k = 0; k < 576; k++) M[o+k] += s*R[k]; continue; }
      own.set(l.K); for (let i = 0; i < 24; i++) if (!l.free[3*l.E[8*e+Math.floor(i/3)]+i%3]) for (let j = 0; j < 24; j++) own[24*i+j] = own[24*j+i] = 0;
      fold(own, l.f[e], W[c], o);
    } else fold(l.M.subarray(576*e, 576*e+576), 1, W[c], o);
  }
  const diag = new Float64Array(3*N), Eu = new Uint32Array(E);
  for (let e = 0; e < cells.length; e++) for (let i = 0; i < 24; i++) diag[3*Eu[8*e+Math.floor(i/3)]+i%3] += M[576*e+25*i];
  // how fine corners read coarse ones: each fine corner once, from the first brick that has it
  const seen = new Uint8Array(l.N), from = new Int32Array(8*l.N).fill(-1), wt = new Float64Array(8*l.N);
  for (let e = 0; e < l.count; e++) for (let k = 0; k < 8; k++) { const f = l.E[8*e+k]; if (seen[f]) continue; seen[f] = 1; const w = W[child[e]]; let q = 0; for (let A = 0; A < 8; A++) if (w[8*k+A]) { from[8*f+q] = Eu[8*parent[e]+A]; wt[8*f+q++] = w[8*k+A]; } }
  l.from = from; l.wt = wt;
  return {E: Eu, N, n: nc, id, count: cells.length, cells, M, diag};
}
function times(l, x, y) {
  y.fill(0); const {E, count} = l, u = new Float64Array(24), K = l.f ? l.K : l.M;
  for (let e = 0; e < count; e++) {
    const b = 8*e, s = l.f ? l.f[e] : 1; let o = l.f ? 0 : 576*e;
    for (let k = 0; k < 8; k++) { const m = 3*E[b+k]; u[3*k] = x[m]; u[3*k+1] = x[m+1]; u[3*k+2] = x[m+2]; }
    for (let k = 0; k < 8; k++) {
      const m = 3*E[b+k]; let p = 0, q = 0, r = 0;
      for (let j = 0; j < 24; j++) { const v = u[j]; p += K[o+j]*v; q += K[o+24+j]*v; r += K[o+48+j]*v; }
      y[m] += s*p; y[m+1] += s*q; y[m+2] += s*r; o += 72;
    }
  }
  if (l.free) for (let k = 0; k < y.length; k++) if (!l.free[k]) y[k] = 0;
}
function largest(l) {                                      // the largest eigenvalue of D^-1 K, roughly
  const n = 3*l.N, x = new Float64Array(n), y = new Float64Array(n); let seed = 1, v = 1;
  for (let k = 0; k < n; k++) { seed = (seed*16807) % 2147483647; x[k] = l.inv[k] ? seed/2147483647-0.5 : 0; }
  for (let i = 0; i < 12; i++) { times(l, x, y); let s = 0; for (let k = 0; k < n; k++) { y[k] *= l.inv[k]; s += y[k]*y[k]; } s = Math.sqrt(s) || 1; let t = 0; for (let k = 0; k < n; k++) t += x[k]*x[k]; v = s/Math.sqrt(t || 1); for (let k = 0; k < n; k++) x[k] = y[k]/s; }
  return v;
}
function cholesky(l) {
  const n = 3*l.N, A = new Float64Array(n*n), at = new Int32Array(24);
  for (let e = 0; e < l.count; e++) { for (let i = 0; i < 24; i++) at[i] = 3*l.E[8*e+Math.floor(i/3)]+i%3; const s = l.f ? l.f[e] : 1, o = l.f ? 0 : 576*e, K = l.f ? l.K : l.M; for (let i = 0; i < 24; i++) if (!l.free || l.free[at[i]]) for (let j = 0; j < 24; j++) if (!l.free || l.free[at[j]]) A[at[i]*n+at[j]] += s*K[o+24*i+j]; }
  let most = 0; for (let k = 0; k < n; k++) most = Math.max(most, A[k*n+k]);
  for (let j = 0; j < n; j++) {
    const rj = j*n; let d = A[rj+j]; for (let k = 0; k < j; k++) d -= A[rj+k]*A[rj+k];
    if (d < 1e-10*most) { for (let i = j; i < n; i++) A[i*n+j] = 0; continue; }
    d = Math.sqrt(d); A[rj+j] = d;
    for (let i = j+1; i < n; i++) { const ri = i*n; let s = A[ri+j]; for (let k = 0; k < j; k++) s -= A[ri+k]*A[rj+k]; A[ri+j] = s/d; }
  }
  return {n, A};
}
function backsolve({n, A}, b, x) {
  for (let i = 0; i < n; i++) { const r = i*n; if (!A[r+i]) { x[i] = 0; continue; } let s = b[i]; for (let k = 0; k < i; k++) s -= A[r+k]*x[k]; x[i] = s/A[r+i]; }
  for (let i = n-1; i >= 0; i--) { const r = i*n; if (!A[r+i]) { x[i] = 0; continue; } const v = x[i] /= A[r+i]; for (let k = 0; k < i; k++) x[k] -= A[r+k]*v; }
}
function smooth(l, b, x, zero) {                           // three steps of a Chebyshev iteration on the upper part of the spectrum
  const hi = l.top, lo = hi/12, th = (hi+lo)/2, de = (hi-lo)/2, {inv, r, p, q} = l, n = x.length; let rho = de/th;
  if (zero) { x.fill(0); r.set(b); } else { times(l, x, q); for (let k = 0; k < n; k++) r[k] = b[k]-q[k]; }
  for (let k = 0; k < n; k++) { p[k] = inv[k]*r[k]/th; x[k] += p[k]; }
  for (let s = 1; s < 3; s++) { times(l, p, q); const now = 1/(2*th/de-rho), a = now*rho, c = 2*now/de; for (let k = 0; k < n; k++) { r[k] -= q[k]; p[k] = a*p[k] + c*inv[k]*r[k]; x[k] += p[k]; } rho = now; }
}
function vcycle(levels, d, b, x) {
  const l = levels[d];
  if (d === levels.length-1) { if (l.factor) backsolve(l.factor, b, x); else { smooth(l, b, x, true); for (let k = 0; k < 6; k++) smooth(l, b, x, false); } return; }
  smooth(l, b, x, true); times(l, x, l.q);
  const c = levels[d+1], {from, wt} = l; c.b.fill(0);
  for (let f = 0; f < l.N; f++) { const m = 3*f, r0 = b[m]-l.q[m], r1 = b[m+1]-l.q[m+1], r2 = b[m+2]-l.q[m+2]; for (let j = 8*f; j < 8*f+8 && from[j] >= 0; j++) { const o = 3*from[j], w = wt[j]; c.b[o] += w*r0; c.b[o+1] += w*r1; c.b[o+2] += w*r2; } }
  vcycle(levels, d+1, c.b, c.x);
  for (let f = 0; f < l.N; f++) { let a = 0, e = 0, g = 0; for (let j = 8*f; j < 8*f+8 && from[j] >= 0; j++) { const o = 3*from[j], w = wt[j]; a += w*c.x[o]; e += w*c.x[o+1]; g += w*c.x[o+2]; } const m = 3*f; if (!l.free || l.free[m]) x[m] += a; if (!l.free || l.free[m+1]) x[m+1] += e; if (!l.free || l.free[m+2]) x[m+2] += g; }
  smooth(l, b, x, false);
}
/* Solve K u = b for E = 1. A generator, so that a page can go on drawing between the steps. */
function* solve(m, b, guess, tol = 1e-5) {
  const L = m.levels[0], n = b.length, u = guess ? guess.slice() : new Float64Array(n), r = new Float64Array(n), z = new Float64Array(n), p = new Float64Array(n), q = new Float64Array(n);
  let bb = 0; for (let k = 0; k < n; k++) { if (!m.free[k]) { b[k] = 0; u[k] = 0; } bb += b[k]*b[k]; }
  if (!bb) return {u: new Float64Array(n), rounds: 0};
  times(L, u, q); for (let k = 0; k < n; k++) r[k] = b[k]-q[k];
  let rz = 0, rounds = 0, left = 1;
  for (; rounds < 400; rounds++) {
    let rr = 0; for (let k = 0; k < n; k++) rr += r[k]*r[k]; left = Math.sqrt(rr/bb); if (left < tol) break;
    vcycle(m.levels, 0, r, z); let now = 0; for (let k = 0; k < n; k++) now += r[k]*z[k];
    const be = rounds ? now/rz : 0; rz = now; for (let k = 0; k < n; k++) p[k] = z[k]+be*p[k];
    times(L, p, q); let pq = 0; for (let k = 0; k < n; k++) pq += p[k]*q[k]; const a = rz/pq; for (let k = 0; k < n; k++) { u[k] += a*p[k]; r[k] -= a*q[k]; }
    yield Math.min(0.99, Math.max(0, Math.log(1/left)/Math.log(1/tol)));
  }
  if (left > 100*tol) throw new Error("the solver did not settle: the part may be held by almost nothing");
  return {u, rounds};
}

// ---- judging
const vonMises = (S, o) => { const a = S[o], b = S[o+1], c = S[o+2], d = S[o+3], e = S[o+4], f = S[o+5]; return Math.sqrt(0.5*((a-b)**2+(b-c)**2+(c-a)**2) + 3*(d*d+e*e+f*f)); };
const pull = (S, o, n) => n[0]*n[0]*S[o]+n[1]*n[1]*S[o+1]+n[2]*n[2]*S[o+2] + 2*(n[0]*n[1]*S[o+3]+n[1]*n[2]*S[o+4]+n[2]*n[0]*S[o+5]);

/* One case at one size: everything that does not depend on how strong or which way the loads push. */
class Study {
  constructor(part, stress, budget) {
    this.part = part; this.spec = stress; this.m = new Model(part, budget, stress.material.poisson); this.m.hold(stress.holds || [], stress.hold === "3-2-1"); this.E = stress.material.E;
    this.loads = stress.loads.map((l, k) => { const name = l.name || `load ${k+1}`; return {name, spec: l, ...this.m.load(l.where, name), unit: [null, null, null], extra: null}; });
    const away = stress.away_mm || 2.5*Math.max(...this.m.d), marks = [...this.m.holds, ...this.loads].flatMap(x => x.marks), c = away, H = new Set(), key = p => Math.floor(p[0]/c)+","+Math.floor(p[1]/c)+","+Math.floor(p[2]/c), G = new Map();
    for (const p of marks) { const k = key(p); if (!G.has(k)) G.set(k, []); G.get(k).push(p); }
    const {pos, N} = this.m; this.near = new Uint8Array(N); this.away = away;
    for (let k = 0; k < N; k++) { const p = [pos[3*k], pos[3*k+1], pos[3*k+2]], q = p.map(v => Math.floor(v/c)); look: for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) for (const s of G.get((q[0]+x)+","+(q[1]+y)+","+(q[2]+z)) || []) if (Math.hypot(s[0]-p[0], s[1]-p[1], s[2]-p[2]) < away) { this.near[k] = 1; break look; } }
  }
  needs(forces) { const out = []; this.loads.forEach((l, i) => { for (let a = 0; a < 3; a++) if (Math.abs(forces[i][a]) > 1e-9 && !l.unit[a]) out.push([i, a]); if ((l.spec.torque || l.spec.pressure) && !l.extra) out.push([i, 3]); }); return out; }
  * prepare(forces, coarse) {                              // solve for 1 N in each direction that is used
    const list = this.needs(forces); let done = 0; this.rounds = this.rounds || 0;
    for (const [i, a] of list) {
      const l = this.loads[i], e = [0, 0, 0]; if (a < 3) e[a] = 1;
      const b = a < 3 ? l.vector(e, l.spec.at) : l.spec.torque ? l.vector([0, 0, 0], null, l.spec.torque) : l.pressure(l.spec.pressure);
      const from = coarse && (a < 3 ? coarse.loads[i].unit[a] : coarse.loads[i].extra), g = solve(this.m, b, from ? this.carry(coarse, from.u) : null); let s;
      while (!(s = g.next()).done) yield (done + s.value)/list.length;
      const r = {u: s.value.u, S: this.m.stress(s.value.u)}; this.rounds = Math.max(this.rounds, s.value.rounds); if (a < 3) l.unit[a] = r; else l.extra = r; done++;
    }
  }
  carry(other, u) {                                        // a result on other bricks, read at this one's corners
    const r = other.m.readers(this.m.pos), out = new Float64Array(3*this.m.N); for (let k = 0; k < r.n; k++) for (let j = 8*k; j < 8*k+8; j++) { if (r.at[j] < 0) break; for (let a = 0; a < 3; a++) out[3*k+a] += r.w[j]*u[3*r.at[j]+a]; } return out;
  }
  mix(forces, only) {                                      // movement in mm and stress in MPa for these forces, or for some of the loads
    const {N} = this.m, u = new Float64Array(3*N), S = new Float64Array(6*N);
    const put = (r, f) => { const g = f/this.E; for (let k = 0; k < u.length; k++) u[k] += g*r.u[k]; for (let k = 0; k < S.length; k++) S[k] += f*r.S[k]; };
    this.loads.forEach((l, i) => { if (only && !only(l.spec)) return; for (let a = 0; a < 3; a++) if (l.unit[a] && forces[i][a]) put(l.unit[a], forces[i][a]); if (l.extra) put(l.extra, 1); });
    return {u, S};
  }
  judge(forces, mixed) {
    const {u, S} = mixed, {pos, N} = this.m, mat = this.spec.material, at = k => [pos[3*k], pos[3*k+1], pos[3*k+2]], out = {};
    const W = this.m.weight, most = f => { let a = -1, b = -1, va = -Infinity, vb = -Infinity; for (let k = 0; k < N; k++) { if (W[k] < 0.3) continue; const v = f(6*k); if (v > va) { va = v; a = k; } if (!this.near[k] && v > vb) { vb = v; b = k; } } return {value: b < 0 ? va : vb, where: at(b < 0 ? a : b), anywhere: va, anywhere_where: at(a)}; };
    out.von_mises = most(o => vonMises(S, o)); out.factor = mat.strength/out.von_mises.value;
    let big = 0, bk = 0; for (let k = 0; k < N; k++) { const d = Math.hypot(u[3*k], u[3*k+1], u[3*k+2]); if (d > big) { big = d; bk = k; } } out.moves = {value: big, where: at(bk)};
    const b = this.loads.map((l, i) => { const n = norm(forces[i]); if (!n) return 0; const v = l.vector(scale(forces[i], 1/n), l.spec.at); let s = 0; for (let k = 0; k < v.length; k++) s += v[k]*u[k]; return s; }); out.along = b;
    out.layers = Object.entries(mat.print_up || {}).map(([name, up]) => { const n = unit(up), p = most(o => pull(S, o, n)), v = Math.max(p.value, 1e-9), cautious = mat.strength/3/v, given = mat.strength_across_layers ? mat.strength_across_layers/v : null; return {name, up: n, pull: p, given, cautious, factor: Math.min(out.factor, given === null ? cautious : given)}; });
    if (this.loads.some(l => l.spec.steady)) this.beside(forces, S, out);
    // the forces at the holds: what the bricks push back with
    const L = this.m.levels[0], keep = L.free, y = new Float64Array(3*N); L.free = null; times(L, u, y); L.free = keep;
    out.reactions = this.m.holds.map(h => { const r = [0, 0, 0]; for (const k of h.nodes) for (const a of h.dirs) if (!keep[3*k+a]) r[a] += this.E*y[3*k+a]; return {name: h.name, force: r, balanced: !!h.balanced, size: h.nodes.reduce((s, k) => s + h.dirs.reduce((q, a) => q + (keep[3*k+a] ? 0 : Math.abs(this.E*y[3*k+a])), 0), 0)}; });
    const total = [0, 0, 0]; this.loads.forEach((l, i) => { for (let a = 0; a < 3; a++) total[a] += forces[i][a]; }); out.applied = total;
    return out;
  }
}

/* Some loads are always there, such as the pull of a clamp. How many times can the others grow before the part breaks?
   Stress adds up brick by brick, so each brick has its own answer: where the steady stress and that many times the other
   reach the strength. The lowest one counts. */
Study.prototype.beside = function (forces, S, out) {
  const {pos, N, weight: W} = this.m, mat = this.spec.material, A = this.mix(forces, l => l.steady).S, B = S.map((v, k) => v-A[k]), steady = this.judgeAlone(A), at = k => [pos[3*k], pos[3*k+1], pos[3*k+2]];
  const least = f => { let v = Infinity, w = -1; for (let k = 0; k < N; k++) { if (W[k] < 0.3 || this.near[k]) continue; const x = f(6*k); if (x < v) { v = x; w = k; } } return {times: v, where: w < 0 ? null : at(w)}; };
  const vm2 = (p, q, o) => { const a = p[o], b = p[o+1], c = p[o+2], x = q[o], y = q[o+1], z = q[o+2]; return 0.5*((a-b)*(x-y)+(b-c)*(y-z)+(c-a)*(z-x)) + 3*(p[o+3]*q[o+3]+p[o+4]*q[o+4]+p[o+5]*q[o+5]); };
  const limit = mat.strength**2, own = least(o => { const a = vm2(B, B, o), b = vm2(A, B, o), c = vm2(A, A, o)-limit; return c >= 0 ? 0 : a < 1e-18 ? Infinity : (-b+Math.sqrt(b*b-a*c))/a; });
  out.steady = {factor: steady.factor, where: steady.where}; out.takes = own;
  out.layers.forEach(l => { const most = mat.strength_across_layers || mat.strength/3, t = least(o => { const a = pull(A, o, l.up), b = pull(B, o, l.up); return a >= most ? 0 : b > 1e-12 ? (most-a)/b : Infinity; }); l.takes = t.times < own.times ? {...t, layers: true} : {...own, layers: false}; });
  // three ways to run out: everything as it is, the steady load by itself, and the others growing on top of it. The least counts.
  const least3 = (f, w, t) => [{factor: f, where: w, why: "together"}, {...out.steady, why: "alone"}, {factor: t.times, where: t.where || w, layers: !!t.layers, why: "more"}].reduce((a, b) => b.factor < a.factor ? b : a);
  out.least = least3(out.factor, out.von_mises.where, own); out.layers.forEach(l => { const lay = l.factor < out.factor; l.least = least3(l.factor, lay ? l.pull.where : out.von_mises.where, l.takes); if (l.least.why === "together") l.least.layers = lay; });
};
Study.prototype.judgeAlone = function (S) { let v = 0, w = 0; for (let k = 0; k < this.m.N; k++) { if (this.m.weight[k] < 0.3 || this.near[k]) continue; const x = vonMises(S, 6*k); if (x > v) { v = x; w = k; } } return {factor: this.spec.material.strength/Math.max(v, 1e-9), where: [0, 1, 2].map(a => this.m.pos[3*w+a])}; };

/* Both sizes, one after the other. Yields {step, share}; returns {study, first, mixed, result, change}. */
function* examine(part, stress, forces, budget = 40000) {
  const t0 = Date.now(), all = forces || stress.loads.map(l => l.force || [0, 0, 0]);
  yield {step: "first look", share: 0};
  const rough = new Study(part, stress, Math.round(budget/5)); let g = rough.prepare(all), s;
  while (!(s = g.next()).done) yield {step: "first look", share: 0.2*s.value};
  const a = rough.judge(all, rough.mix(all)); yield {step: "finer", share: 0.2, early: {study: rough, result: a}};
  const study = new Study(part, stress, budget); g = study.prepare(all, rough);
  while (!(s = g.next()).done) yield {step: "finer", share: 0.2+0.8*s.value};
  const mixed = study.mix(all), result = study.judge(all, mixed), pc = (x, y) => 100*(y/x-1);
  return {study, rough, mixed, result, seconds: (Date.now()-t0)/1000, change: {von_mises: pc(a.von_mises.value, result.von_mises.value), moves: pc(a.moves.value, result.moves.value)}};
}
function run(g) { let s; while (!(s = g.next()).done); return s.value; }

return {brick, bricks, Model, Study, examine, run, solve, inside, patches, vonMises, pull, CORNER};
})();
if (typeof module !== "undefined") module.exports = StressEngine;
