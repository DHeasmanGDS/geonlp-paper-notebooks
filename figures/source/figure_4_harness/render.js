// Render Figure 4 at publication resolution from render.html using the installed Chrome.
// Usage: node render.js [deviceScaleFactor] [out.png]
const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');

const DPR = parseFloat(process.argv[2] || '3');
const OUT = process.argv[3] || 'Figure_4.png';
const HERE = __dirname.replace(/\\/g, '/');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';

(async () => {
  // Inline the graph JSON so the page is self-contained.
  const graph = fs.readFileSync(path.join(__dirname, 'fig4_graph.json'), 'utf8');
  const html = fs.readFileSync(path.join(__dirname, 'render.html'), 'utf8').replace('__GRAPH__', graph);
  fs.writeFileSync(path.join(__dirname, 'render.built.html'), html);

  const browser = await puppeteer.launch({
    executablePath: CHROME, headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--allow-file-access-from-files',
           `--user-data-dir=${path.join(__dirname, 'chrome-profile')}`],
  });
  const page = await browser.newPage();
  page.on('console', m => console.log('  [page]', m.text()));
  page.on('pageerror', e => console.log('  [pageerror]', e.message));
  await page.setViewport({ width: 1240, height: 1130, deviceScaleFactor: DPR });
  await page.goto(`file:///${HERE}/render.built.html`, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction('window.__stable === true', { timeout: 60000 });
  await new Promise(r => setTimeout(r, 500));

  const info = await page.evaluate(() => {
    const n = window.network;
    return { nodes: n.body.data.nodes.length, edges: n.body.data.edges.length,
             selected: n.getSelectedNodes(), scale: n.getScale() };
  });
  console.log('  graph:', JSON.stringify(info));

  const el = await page.$('#net-canvas');
  await el.screenshot({ path: path.join(__dirname, OUT), omitBackground: false });
  await browser.close();
  console.log('  wrote', OUT, 'at DPR', DPR);
})().catch(e => { console.error('RENDER FAILED:', e); process.exit(1); });
