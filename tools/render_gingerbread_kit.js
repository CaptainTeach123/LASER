// Rasterises the gingerbread kit previews. Usage: node tools/render_gingerbread_kit.js
// (run tools/make_gingerbread_kit.py first; needs playwright)
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const dir = path.join(__dirname, '..', 'gingerbread', 'previews');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ deviceScaleFactor: 2, viewport: { width: 1700, height: 1000 } });
  const shot = async (html, sel, name) => {
    await p.setContent(`<style>body{margin:0;background:#24282c}</style>${html}`);
    await (await p.$(sel)).screenshot({ path: path.join(dir, name) });
  };
  const homes = fs.readFileSync(path.join(dir, 'kit_homes.svg'), 'utf8');
  await shot(`<div id="w" style="width:1650px">${homes}</div>`, '#w', 'kit_homes.png');
  const maps = JSON.parse(fs.readFileSync(path.join(dir, 'sheet_maps.json'), 'utf8'));
  for (let i = 0; i < maps.length; i += 10) {
    const cells = maps.slice(i, i + 10).map(m => `<div style="width:320px">${m}</div>`).join('');
    await shot(`<div id="w" style="display:flex;flex-wrap:wrap;gap:8px;width:1640px;padding:8px;align-items:flex-start">${cells}</div>`,
      '#w', `kit_sheets_${i / 10 + 1}.png`);
  }
  const hol = path.join(dir, 'holiday_maps.json');
  if (fs.existsSync(hol)) {
    const cells = JSON.parse(fs.readFileSync(hol, 'utf8')).map(m => `<div style="width:540px">${m}</div>`).join('');
    await shot(`<div id="w" style="display:flex;flex-wrap:wrap;gap:8px;width:1640px;padding:8px;align-items:flex-start">${cells}</div>`,
      '#w', 'kit_holiday.png');
  }
  await b.close();
})();
