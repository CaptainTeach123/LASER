// Slate-look preview of an engrave-only SVG. Usage: node tools/render_slate_preview.js <svg> <out.png> [zoom.png]
const fs = require('fs');
const { chromium } = require('playwright');
(async () => {
  const [svgPath, out, zoom] = process.argv.slice(2);
  const svg = fs.readFileSync(svgPath, 'utf8');
  const html = `<style>body{margin:0;background:#e9e4dc}.c{width:1820px;height:1820px;margin:90px;border-radius:90px;background:#2f3336}
    svg{width:100%;height:100%;display:block}svg path{fill:#c9ccc8}</style><div class="c">${svg}</div>`;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 2000, height: 2000 } });
  await p.setContent(html);
  await p.screenshot({ path: out });
  if (zoom) {
    await p.setContent(html.replace('1820px;height:1820px', '5460px;height:5460px'));
    await p.setViewportSize({ width: 1800, height: 1800 });
    await p.evaluate(() => window.scrollTo(1930, 1930));
    await p.screenshot({ path: zoom });
  }
  await b.close();
})();
