// Detalhe de alguns distritos: splines cúbicos (grau 3), como no Fahrmeir.
const fs = require("fs"), path = require("path"), vm = require("vm");
const [jsDir, raw, ...ds] = process.argv.slice(2);
const ctx = { window: {}, Math, Float64Array, Array, Number };
vm.createContext(ctx);
for (const f of ["linalg.js", "models.js"]) vm.runInContext(fs.readFileSync(path.join(jsDir, f), "utf8"), ctx);
const rows = fs.readFileSync(raw, "utf8").split(/\r?\n/).slice(1).filter(Boolean).map((l) => l.split("\t").map(Number));
const [rls, poly, bs, ps] = ctx.window.RW.models.createAll();
for (const d of ds) {
  const pts = rows.filter((r) => r[9] === +d).map((r) => ({ x: r[3], y: r[0] / 100 }));
  rls.fit(pts); const lines = [`d${d} n=${pts.length} rls ${rls.aic.toFixed(2)}`];
  for (let g = 2; g <= 4; g++) { poly.params.degree = g; poly.fit(pts); lines.push(`  poly g${g}: ${poly.aic.toFixed(2)}`); }
  const bsr = []; for (let k = 2; k <= 20; k++) { Object.assign(bs.params, { degree: 3, nKnots: k }); bs.fit(pts); if (bs.aic != null) bsr.push([bs.aic, k, bs.gl]); }
  bsr.sort((a, b) => a[0] - b[0]); lines.push(`  bs g3 top: ${bsr.slice(0, 3).map((x) => `${x[0].toFixed(2)}(${x[1]} nos)`).join(" ")}`);
  const psr = []; for (const r of [2, 3]) for (const a of [0, 1e-2, 1e-1, 1, 10, 100, 1e3, 1e4]) { Object.assign(ps.params, { degree: 3, nKnots: 20, r, alpha: a }); ps.fit(pts); if (ps.aic != null) psr.push([ps.aic, r, a, ps.gl]); }
  psr.sort((a, b) => a[0] - b[0]); lines.push(`  ps g3 20 nos top: ${psr.slice(0, 4).map((x) => `${x[0].toFixed(2)}(r${x[1]}, l${x[2]}, gl ${x[3].toFixed(1)})`).join(" ")}`);
  console.log(lines.join("\n"));
}
