// Captura a versão web (servida em localhost:8000) com o Edge headless via CDP.
// Uso: node shot_app.js <csv> <out.png>
const fs = require("fs");
const { spawn } = require("child_process");
const [csvPath, outPng] = process.argv.slice(2);
const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const PORT = 9333;
const profile = require("path").join(require("os").tmpdir(), "edge-shot-profile");
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${profile}`, "--no-first-run", "--disable-extensions",
  "--window-size=1200,800", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();
      target = list.find((t) => t.type === "page");
    } catch (e) { await sleep(200); }
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  let id = 0; const pending = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
  });
  const send = (method, params = {}) => new Promise((res) => {
    const mid = ++id; pending.set(mid, res); ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const evalJS = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
    return r.result.result.value;
  };
  await send("Emulation.setDeviceMetricsOverride", { width: 1200, height: 760, deviceScaleFactor: 2, mobile: false });
  await send("Page.enable");
  await send("Page.navigate", { url: "http://localhost:8000/" });
  await sleep(2500);
  await evalJS(`localStorage.setItem("re_lang", "pt"); true`);
  const doc = await send("DOM.getDocument", {});
  const q = await send("DOM.querySelector", { nodeId: doc.result.root.nodeId, selector: "#file-csv" });
  await send("DOM.setFileInputFiles", { nodeId: q.result.nodeId, files: [require("path").resolve(csvPath)] });
  await sleep(800);
  const legend = await evalJS(`(async () => {
    document.querySelectorAll("#panel .en").forEach((cb) => { if (!cb.checked) cb.click(); });
    const aic = document.querySelector("#panel > .ctl input"); if (!aic.checked) aic.click();
    const cards = [...document.querySelectorAll("#panel .model-card")];
    const set = (card, i, v) => { const r = card.querySelectorAll('input[type=range]')[i]; r.value = v; r.dispatchEvent(new Event("input")); };
    set(cards[1], 0, 2);
    set(cards[2], 0, 3); set(cards[2], 1, 5);
    set(cards[3], 0, 3); set(cards[3], 1, 20); set(cards[3], 2, 8); set(cards[3], 3, 3);
    const hint = document.getElementById("hint"); if (hint) hint.style.display = "none";
    const r2 = document.getElementById("r2badge"); if (r2) r2.hidden = true;
    document.getElementById("panel-close").click();
    await new Promise((r) => setTimeout(r, 600));
    document.getElementById("btn-fit").click();
    await new Promise((r) => setTimeout(r, 800));
    return document.getElementById("legend").innerText;
  })()`);
  console.log(legend.replace(/\n/g, " | "));
  const shot = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(outPng, Buffer.from(shot.result.data, "base64"));
  ws.close(); edge.kill();
  process.exit(0);
})().catch((e) => { console.error(e); edge.kill(); process.exit(1); });
