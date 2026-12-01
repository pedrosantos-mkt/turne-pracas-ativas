// Captura a primeira dobra de páginas como no celular (390×844), via Chrome DevTools, sem dependências.
// uso: node captura.mjs saida_dir url1 url2 ...   → saida_dir/<nome>.jpg, com nome = url sem protocolo, / trocado por _
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, existsSync } from 'node:fs';
const [dir, ...urls] = process.argv.slice(2);
mkdirSync(dir, { recursive: true });
const CHROME = process.env.CHROME || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium-browser'].find(existsSync);
const porta = 9300 + Math.floor(Math.random() * 500);
const ch = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars', `--remote-debugging-port=${porta}`, `--user-data-dir=/tmp/cap-${porta}`, 'about:blank'], { stdio: 'ignore' });
const espera = ms => new Promise(r => setTimeout(r, ms));
let alvo;
for (let i = 0; i < 200 && !alvo; i++) { await espera(200); try { alvo = (await (await fetch(`http://127.0.0.1:${porta}/json`)).json()).find(t => t.type === 'page'); } catch {} }
if (!alvo) { console.log('Chrome não abriu a tempo'); ch.kill(); process.exit(3); }
const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = {};
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend[m.id]) { pend[m.id](m); delete pend[m.id]; } };
const cmd = (method, params = {}) => new Promise(r => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await cmd('Page.enable');
await cmd('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await cmd('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' });
let ok = 0;
for (const u of urls) {
  const nome = u.replace(/^https?:\/\//, '').replace(/[^a-z0-9.-]+/gi, '_');
  try {
    await Promise.race([cmd('Page.navigate', { url: /^https?:/.test(u) ? u : 'https://' + u }), espera(20000)]);
    await espera(5000);   // fontes, imagens e animações de entrada
    const r = await Promise.race([cmd('Page.captureScreenshot', { format: 'jpeg', quality: 70, clip: { x: 0, y: 0, width: 390, height: 844, scale: 1 } }), espera(20000)]);
    if (r && r.result) { writeFileSync(`${dir}/${nome}.jpg`, Buffer.from(r.result.data, 'base64')); ok++; }
    else console.log('sem captura:', u);
  } catch (e) { console.log('erro:', u, String(e).slice(0, 120)); }
}
ws.close(); ch.kill();
console.log(ok, 'de', urls.length, 'páginas capturadas');
process.exit(0);
