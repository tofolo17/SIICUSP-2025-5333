// Captura as telas da versão web usadas nos capítulos 3 e 4 dos slides.
// Uso (com webapp/ servida em localhost:8123):
//   node figuras_cap3.js <dados.csv> <pasta de saída>
const fs = require("fs"), { spawn } = require("child_process");
const path = require("path"), os = require("os");
const [csv, out] = process.argv.slice(2);
const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const PORT = 9347, URL_APP = "http://127.0.0.1:8123/";
const W = 840, H = 630;                      // tablet 4:3, deitado
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${path.join(os.tmpdir(), "edge-defesa-cap3")}`,
  "--no-first-run", "--disable-extensions", "about:blank"],
  { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
setTimeout(() => { console.log("tempo esgotado"); edge.kill(); process.exit(1); }, 50000);

(async () => {
  let alvo;
  for (let i = 0; i < 50 && !alvo; i++) {
    try {
      const l = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();
      alvo = l.find((t) => t.type === "page");
    } catch (e) { /* o navegador ainda está abrindo */ }
    if (!alvo) await sleep(200);
  }
  const ws = new WebSocket(alvo.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  let id = 0; const pend = new Map();
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
  });
  const send = (method, params = {}) => new Promise((res) => {
    const n = ++id; pend.set(n, res);
    ws.send(JSON.stringify({ id: n, method, params }));
  });
  const js = async (expression) => {
    const r = await send("Runtime.evaluate",
      { expression, awaitPromise: true, returnByValue: true });
    if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
    return r.result.result.value;
  };
  const mouse = (type, x, y, b) => send("Input.dispatchMouseEvent", {
    type, x, y, button: b ? "left" : "none",
    buttons: b && type !== "mouseReleased" ? 1 : 0, clickCount: b ? 1 : 0 });
  const foto = async (nome) => {
    await sleep(500);
    const s = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(out, nome), Buffer.from(s.result.data, "base64"));
    console.log(nome, "|", (await js(`document.getElementById("legend").innerText + " | " +
      document.getElementById("r2badge").innerText`)).replace(/\n/g, " / "));
  };

  await send("Emulation.setDeviceMetricsOverride",
    { width: W, height: H, deviceScaleFactor: 2, mobile: false });
  await send("Page.enable");
  await send("Network.enable");
  await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Page.navigate", { url: URL_APP }); await sleep(1500);
  await js(`localStorage.setItem("re_lang", "pt"); true`);
  await send("Page.navigate", { url: URL_APP }); await sleep(2500);
  await js(`window.C = [...document.querySelectorAll("#panel .model-card")];
    window.liga = (i, v) => { const c = C[i].querySelector(".en"); if (c.checked !== v) c.click(); };
    window.par = (i, k, v) => { const r = C[i].querySelectorAll("input[type=range]")[k];
      r.value = v; r.dispatchEvent(new Event("input")); };
    document.getElementById("hint").style.display = "none";
    document.getElementById("panel-close").click();
    liga(0, true); [1, 2, 3].forEach((i) => liga(i, false));
    document.getElementById("btn-clear").click(); true`);

  // poucos pontos, tocados na tela
  const P = [[110, 500], [190, 418], [270, 432], [350, 340], [430, 352],
    [510, 262], [600, 236], [690, 150]];
  for (const p of P) {
    await mouse("mouseMoved", ...p); await mouse("mousePressed", ...p, 1);
    await mouse("mouseReleased", ...p, 1); await sleep(60);
  }
  await mouse("mouseMoved", 20, 610); await foto("app1.png");

  // o segundo ponto arrastado para cima
  const [x, y] = P[1]; await mouse("mouseMoved", x, y); await mouse("mousePressed", x, y, 1);
  for (let k = 1; k <= 12; k++) await mouse("mouseMoved", x, y - k * 26, 1);
  await mouse("mouseReleased", x, y - 312, 1); await mouse("mouseMoved", 20, 610);
  await foto("app2.png");

  // os dados simulados do capítulo 2
  const doc = await send("DOM.getDocument", {});
  const q = await send("DOM.querySelector",
    { nodeId: doc.result.root.nodeId, selector: "#file-csv" });
  await send("DOM.setFileInputFiles",
    { nodeId: q.result.nodeId, files: [path.resolve(csv)] });
  await sleep(700);
  const arrasta = async (dx, dy) => {              // desloca a vista pelo fundo
    await mouse("mouseMoved", 420, 90); await mouse("mousePressed", 420, 90, 1);
    for (let k = 1; k <= 10; k++) await mouse("mouseMoved", 420 + dx * k / 10, 90 + dy * k / 10, 1);
    await mouse("mouseReleased", 420 + dx, 90 + dy, 1); await mouse("mouseMoved", 20, 620);
  };
  const afasta = (d) => send("Input.dispatchMouseEvent",
    { type: "mouseWheel", x: 420, y: 315, deltaX: 0, deltaY: d });
  await js(`document.getElementById("r2badge").style.display = "none";
    [0, 1, 2, 3].forEach((i) => liga(i, true));
    par(1, 0, 4); par(2, 0, 3); par(2, 1, 12);
    par(3, 0, 3); par(3, 1, 30); par(3, 2, 7); par(3, 3, 2);
    document.getElementById("btn-fit").click(); true`);
  await afasta(120); await sleep(300); await arrasta(0, -30);
  await foto("app3.png");

  // painel aberto, com a vista deslocada para a parte livre da tela
  await js(`document.getElementById("btn-panel").click();
    C[3].scrollIntoView({ block: "end" }); true`);
  await sleep(400); await afasta(120); await afasta(120); await sleep(300);
  await arrasta(-160, 0); await foto("app4.png");

  // decomposição do B-spline
  await js(`document.getElementById("panel-close").click();
    [0, 1, 3].forEach((i) => liga(i, false));
    [...C[2].querySelectorAll(".ctl")].filter((c) => /bases|contribui/i.test(c.innerText))
      .forEach((c) => c.querySelector("input").click());
    document.getElementById("btn-fit").click(); true`);
  await sleep(400); await afasta(120); await afasta(120); await sleep(300); await arrasta(0, -40);
  await foto("app5.png");

  // AIC na legenda
  await js(`[...C[2].querySelectorAll(".ctl")].filter((c) => /bases|contribui/i.test(c.innerText))
      .forEach((c) => c.querySelector("input").click());
    [0, 1, 3].forEach((i) => liga(i, true));
    document.querySelector("#panel > .ctl input").click();
    document.getElementById("btn-fit").click(); true`);
  await afasta(120); await afasta(120); await sleep(300); await arrasta(0, -35);
  await foto("app6.png");

  // capítulo 4: distrito 89, com as configurações da Tabela 4.1
  await send("DOM.setFileInputFiles", { nodeId: q.result.nodeId,
    files: [path.join(__dirname, "../../dados/zambia_distrito89.csv")] });
  await sleep(700);
  await js(`par(1, 0, 2); par(2, 0, 3); par(2, 1, 5);
    par(3, 0, 3); par(3, 1, 20); par(3, 2, 8); par(3, 3, 3);
    document.getElementById("btn-fit").click(); true`);
  await afasta(120); await sleep(300); await arrasta(0, -25);
  await foto("app7.png");
  ws.close(); edge.kill(); process.exit(0);
})().catch((e) => { console.error(e); edge.kill(); process.exit(1); });
