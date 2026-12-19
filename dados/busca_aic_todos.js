// Para cada distrito da base da Zâmbia, menor AIC de cada modelo (motor web).
const fs = require("fs"), path = require("path"), vm = require("vm");
const [jsDir, raw] = process.argv.slice(2);
const ctx = { window: {}, Math, Float64Array, Array, Number };
vm.createContext(ctx);
for (const f of ["linalg.js", "models.js"]) vm.runInContext(fs.readFileSync(path.join(jsDir, f), "utf8"), ctx);
const rows = fs.readFileSync(raw, "utf8").split(/\r?\n/).slice(1).filter(Boolean).map((l) => l.split("\t").map(Number));
const byD = {};
for (const r of rows) (byD[r[9]] = byD[r[9]] || []).push({ x: r[3], y: r[0] / 100 });
const [rls, poly, bs, ps] = ctx.window.RW.models.createAll();
function best(m, configs) {
  let b = null;
  for (const c of configs) { Object.assign(m.params, c); m.fit(pts); if (m.fitted && m.aic != null && (!b || m.aic < b.aic)) b = { aic: m.aic, gl: m.gl, c: { ...c } }; }
  return b;
}
const polyC = [1, 2, 3, 4].map((g) => ({ degree: g }));
const bsC = []; for (let g = 0; g <= 3; g++) for (let k = 2; k <= 20; k++) bsC.push({ degree: g, nKnots: k });
const psC = []; for (const k of [12, 20]) for (const r of [2, 3]) for (const a of [1e-2, 1e-1, 1, 10, 100, 1e3, 1e4]) psC.push({ degree: 3, nKnots: k, r, alpha: a });
let pts;
const out = [];
for (const [d, p] of Object.entries(byD)) {
  if (p.length < 120) continue;
  pts = p; rls.fit(pts);
  const o = { d, n: p.length, rls: rls.aic, poly: best(poly, polyC), bs: best(bs, bsC), ps: best(ps, psC) };
  out.push(o);
}
for (const o of out) {
  const f = (b) => `${b.aic.toFixed(1)}(gl ${b.gl.toFixed(1)}; ${Object.values(b.c).join("/")})`;
  const ord = [["poly", o.poly.aic], ["bs", o.bs.aic], ["ps", o.ps.aic]].sort((a, b) => a[1] - b[1]).map((x) => x[0]).join(">");
  console.log(`d${o.d} n=${o.n} rls=${o.rls.toFixed(1)} poly=${f(o.poly)} bs=${f(o.bs)} ps=${f(o.ps)} melhor:${ord}`);
}
