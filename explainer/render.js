// node render.js <workdir> <out.mp4>   (workdir holds storyboard.json + narration.wav)   |  --stills t1,t2 for previews
const fs = require('fs'), path = require('path'), http = require('http'), { spawn } = require('child_process');
let pw; try { pw = require('playwright-core'); } catch { pw = require('playwright'); }
const [work, out, stills] = process.argv.slice(2), here = __dirname;
const srv = http.createServer((q, r) => { const u = q.url.split('?')[0].slice(1) || 'index.html';
  const f = u === 'storyboard.json' ? path.join(work, u) : u.startsWith('fonts/') ? path.join(here, '../faceless-shorts/styles/auto-cards/example', u) : path.join(here, u);
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); r.end(d); }); });
srv.listen(0, async () => {
  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  try {
    const page = await browser.newPage(); const errs = []; page.on('pageerror', (e) => errs.push(e.message));
    await page.goto(`http://127.0.0.1:${srv.address().port}/`); await page.waitForFunction('window.ready || window.bootError', null, { timeout: 120000 });
    const bad = await page.evaluate('window.bootError'); if (bad) throw new Error(bad);
    const S = JSON.parse(fs.readFileSync(path.join(work, 'storyboard.json'))), jpg = async (t) => Buffer.from((await page.evaluate((t) => window.frame(t), t)).split(',')[1], 'base64');
    if (stills) { let i = 0; for (const t of stills.split(',')) fs.writeFileSync(`${out}-${String(i++).padStart(2, '0')}.jpg`, await jpg(+t)); }
    else {
      const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-i', path.join(work, 'narration.wav'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
      const n = Math.floor(S.duration * 30);
      for (let i = 0; i < n; i++) { if (!ff.stdin.write(await jpg(i / 30))) await new Promise((r) => ff.stdin.once('drain', r)); if (i % 150 === 0) console.log(`frame ${i}/${n}`); }
      ff.stdin.end(); if (await new Promise((r) => ff.on('close', r))) throw new Error('ffmpeg failed');
    }
    if (errs.length) throw new Error(errs.join('\n'));
  } finally { await browser.close(); srv.close(); }
}).on('error', (e) => { throw e; });
process.on('unhandledRejection', (e) => { console.error(e); process.exit(1); });
