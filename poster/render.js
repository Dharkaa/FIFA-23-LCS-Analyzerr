// Ekspor poster.html ke poster.pdf (A3) dan poster.png.
//   node poster/render.js
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const dir = __dirname;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1123, height: 1587 }, deviceScaleFactor: 2 });
  await page.goto('file://' + path.join(dir, 'poster.html'));
  await page.evaluate(() => document.fonts.ready);
  const over = await page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll('main > *, header')) {
      const r = el.getBoundingClientRect();
      if (r.bottom > 1587) out.push(el.className + ' bottom=' + Math.round(r.bottom));
    }
    for (const el of document.querySelectorAll('.card')) {
      if (el.scrollHeight > el.clientHeight + 1) out.push('overflow ' + el.className);
    }
    return { last: Math.round(document.querySelector('.foot').getBoundingClientRect().bottom), out };
  });
  console.log(JSON.stringify(over));
  await page.screenshot({ path: path.join(dir, 'poster.png'), fullPage: false });
  await page.pdf({ path: path.join(dir, 'poster.pdf'), width: '297mm', height: '420mm', printBackground: true, pageRanges: '1' });
  await browser.close();
})();
