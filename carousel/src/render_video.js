// Builds video versions of the lesson slides (2–5): the static slide as background,
// the uploaded clip playing in the photo frame, and the quote plaque on top.
// Usage: node render_video.js <clip1> <clip2> <clip3> <clip4>
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const clips = process.argv.slice(2);
if (clips.length !== 4) { console.error('need 4 clips'); process.exit(1); }
const out = path.join(__dirname, '..');
const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'carousel-'));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1400 } });
  await page.goto('file://' + path.join(__dirname, 'slides.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);

  const jobs = [];
  for (let n = 2; n <= 5; n++) {
    const id = `#s${n}`;
    const base = path.join(tmp, `base${n}.png`);
    const top = path.join(tmp, `top${n}.png`);
    const rect = await page.$eval(`${id} .photo`, (el) => {
      const r = el.getBoundingClientRect(), s = el.closest('section').getBoundingClientRect();
      return { x: Math.round(r.left - s.left), y: Math.round(r.top - s.top), w: Math.round(r.width), h: Math.round(r.height) };
    });
    await (await page.$(id)).screenshot({ path: base });
    // layer with only the quote plaque, transparent elsewhere
    await page.evaluate((id) => {
      const s = document.querySelector(id);
      s.dataset.bg = s.style.background;
      s.style.background = 'transparent';
      s.classList.add('toponly');
      for (const c of s.children) if (!c.classList.contains('quote')) c.style.visibility = 'hidden';
    }, id);
    await page.addStyleTag({ content: '.toponly::after{display:none!important} body{background:transparent!important}' });
    await (await page.$(id)).screenshot({ path: top, omitBackground: true });
    await page.evaluate((id) => {
      const s = document.querySelector(id);
      s.style.background = s.dataset.bg; s.classList.remove('toponly');
      for (const c of s.children) c.style.visibility = '';
    }, id);
    jobs.push({ n, base, top, rect, clip: clips[n - 2] });
  }
  await browser.close();

  for (const j of jobs) {
    const { x, y, w, h } = j.rect;
    const dst = path.join(out, `${String(j.n).padStart(2, '0')}.mp4`);
    execFileSync('ffmpeg', ['-v', 'error', '-y',
      '-loop', '1', '-i', j.base, '-i', j.clip, '-loop', '1', '-i', j.top,
      '-filter_complex',
      `[1:v]fps=30,scale=${w}:${h}:force_original_aspect_ratio=increase,crop=${w}:${h},setsar=1[v];` +
      `[0:v][v]overlay=${x}:${y}:shortest=1[b];[b][2:v]overlay=0:0:shortest=1,format=yuv420p[o]`,
      '-map', '[o]', '-map', '1:a', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-r', '30',
      '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', dst]);
    console.log(dst);
  }
})();
