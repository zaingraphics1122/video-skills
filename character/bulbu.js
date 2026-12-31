// "Bulbu" — original stickman-style mascot. Pure SVG, no AI. Usage: node bulbu.js -> writes sheet.html
const INK = '#1d1d2b', SCARF = '#ff8a1f', SCARF_D = '#d9650a', SHOE = '#2bb3c0', BLUSH = '#ff9aa8', BULB = '#ffd84a';
const SW = 9;

function face(expr) {
  // head centre at (0,0), radius 52
  let eyes = '', brows = '', mouth = '', extra = '';
  const eye = (x, ry = 12) => `<ellipse cx="${x}" cy="2" rx="8" ry="${ry}" fill="${INK}"/><circle cx="${x + 3}" cy="-3" r="3" fill="#fff"/>`;
  switch (expr) {
    case 'happy':
      eyes = eye(-17) + eye(17);
      mouth = `<path d="M-16 20 Q0 38 16 20 Z" fill="${INK}"/><path d="M-8 28 Q0 34 8 28" fill="#ff6b7a"/>`;
      break;
    case 'surprised':
      eyes = `<circle cx="-17" cy="0" r="11" fill="#fff" stroke="${INK}" stroke-width="4"/><circle cx="-17" cy="0" r="5" fill="${INK}"/>` +
             `<circle cx="17" cy="0" r="11" fill="#fff" stroke="${INK}" stroke-width="4"/><circle cx="17" cy="0" r="5" fill="${INK}"/>`;
      brows = `<path d="M-27 -22 Q-17 -30 -7 -22 M7 -22 Q17 -30 27 -22" stroke="${INK}" stroke-width="4" fill="none" stroke-linecap="round"/>`;
      mouth = `<ellipse cx="0" cy="28" rx="8" ry="10" fill="${INK}"/>`;
      break;
    case 'sad':
      eyes = eye(-17, 10) + eye(17, 10);
      brows = `<path d="M-27 -14 L-9 -20 M9 -20 L27 -14" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
      mouth = `<path d="M-12 32 Q0 22 12 32" stroke="${INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>`;
      extra = `<path d="M24 14 q4 9 0 12 q-4 -3 0 -12z" fill="#5ec8ff"/>`;
      break;
    case 'angry':
      eyes = eye(-17, 9) + eye(17, 9);
      brows = `<path d="M-28 -18 L-8 -10 M8 -10 L28 -18" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>`;
      mouth = `<path d="M-12 30 Q0 22 12 30" stroke="${INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>`;
      extra = `<path d="M30 -46 l6 8 l-9 -2 l8 8" stroke="#e8423c" stroke-width="4" fill="none" stroke-linecap="round"/>`;
      break;
    case 'thinking':
      eyes = `<ellipse cx="-14" cy="-2" rx="7" ry="10" fill="${INK}"/><ellipse cx="20" cy="-2" rx="7" ry="10" fill="${INK}"/><circle cx="-11" cy="-7" r="2.6" fill="#fff"/><circle cx="23" cy="-7" r="2.6" fill="#fff"/>`;
      brows = `<path d="M8 -20 Q20 -27 30 -19" stroke="${INK}" stroke-width="4" fill="none" stroke-linecap="round"/>`;
      mouth = `<path d="M-6 28 Q6 24 14 30" stroke="${INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>`;
      break;
    case 'laugh':
      eyes = `<path d="M-26 2 Q-17 -9 -8 2 M8 2 Q17 -9 26 2" stroke="${INK}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
      mouth = `<path d="M-19 16 Q0 46 19 16 Z" fill="${INK}"/><path d="M-10 30 Q0 38 10 30" fill="#ff6b7a"/>`;
      break;
  }
  const blush = `<ellipse cx="-31" cy="18" rx="8" ry="5" fill="${BLUSH}" opacity=".75"/><ellipse cx="31" cy="18" rx="8" ry="5" fill="${BLUSH}" opacity=".75"/>`;
  return blush + eyes + brows + mouth + extra;
}

function head(expr, bulb = false) {
  const hair = `<path d="M-6 -50 C-14 -72 4 -82 16 -76 C4 -72 2 -62 8 -50" fill="${INK}"/>`;
  const bulbSvg = bulb ? `<g transform="translate(46,-98)">
      <circle r="34" fill="${BULB}" opacity=".25"/>
      <path d="M-16 0 a16 16 0 1 1 32 0 c0 8 -6 12 -7 20 h-18 c-1 -8 -7 -12 -7 -20z" fill="${BULB}" stroke="${INK}" stroke-width="4"/>
      <rect x="-9" y="22" width="18" height="9" rx="2" fill="#9aa3b5" stroke="${INK}" stroke-width="3.5"/>
      <path d="M-30 -18 l-9 -6 M30 -18 l9 -6 M0 -26 v-10 M-36 4 h-10 M36 4 h10" stroke="${INK}" stroke-width="3.5" stroke-linecap="round"/>
    </g>` : '';
  return `${bulbSvg}${hair}<circle r="52" fill="#fff" stroke="${INK}" stroke-width="${SW}"/>${face(expr)}`;
}

// pose: angles in degrees for limbs; returns full character with head at (0,0), feet near y=235
function character({ expr = 'happy', bulb = false, la = [210, 250], ra = [-30, -70], ll = [100, 95], rl = [80, 85], lean = 0, scarfWave = 0 }) {
  const P = (x, y, ang, len) => [x + Math.cos(ang * Math.PI / 180) * len, y + Math.sin(ang * Math.PI / 180) * len];
  const limb = (x, y, a1, a2, l1, l2) => { const [mx, my] = P(x, y, a1, l1); const [ex, ey] = P(mx, my, a2, l2); return { d: `M${x} ${y} L${mx.toFixed(1)} ${my.toFixed(1)} L${ex.toFixed(1)} ${ey.toFixed(1)}`, ex, ey }; };
  const sh = [0, 80], hip = [0, 158];
  const A1 = limb(...sh, la[0], la[1], 38, 36), A2 = limb(...sh, ra[0], ra[1], 38, 36);
  const L1 = limb(...hip, ll[0], ll[1], 40, 38), L2 = limb(...hip, rl[0], rl[1], 40, 38);
  const shoe = (l, dir) => `<ellipse cx="${(l.ex + dir * 6).toFixed(1)}" cy="${(l.ey + 3).toFixed(1)}" rx="15" ry="9" fill="${SHOE}" stroke="${INK}" stroke-width="4"/>`;
  const hand = l => `<circle cx="${l.ex.toFixed(1)}" cy="${l.ey.toFixed(1)}" r="8" fill="#fff" stroke="${INK}" stroke-width="4"/>`;
  const sw = scarfWave;
  const scarf = `<path d="M-6 62 C-26 ${70 + sw} -46 ${60 - sw} -64 ${70 + sw} L-58 ${84 + sw} C-40 ${76 - sw} -24 ${86 + sw} -4 76 Z" fill="${SCARF_D}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>
    <rect x="-24" y="54" width="48" height="18" rx="9" fill="${SCARF}" stroke="${INK}" stroke-width="4"/>`;
  return `<g transform="rotate(${lean} 0 160)">
    <g fill="none" stroke="${INK}" stroke-width="${SW}" stroke-linecap="round" stroke-linejoin="round">
      <path d="M0 50 L0 158"/><path d="${L1.d}"/><path d="${L2.d}"/>
    </g>
    ${shoe(L1, -1)}${shoe(L2, 1)}${scarf}
    <g>${head(expr, bulb)}</g>
    <g fill="none" stroke="${INK}" stroke-width="${SW}" stroke-linecap="round" stroke-linejoin="round"><path d="${A1.d}"/><path d="${A2.d}"/></g>
    ${hand(A1)}${hand(A2)}
  </g>`;
}

const POSES = {
  stand:    { expr: 'happy', la: [120, 100], ra: [60, 80], ll: [100, 92], rl: [80, 88] },
  wave:     { expr: 'laugh', la: [120, 100], ra: [-10, -60], ll: [100, 92], rl: [80, 88], scarfWave: 6 },
  idea:     { expr: 'thinking', bulb: true, la: [120, 100], ra: [-10, -62], ll: [100, 92], rl: [80, 88] },
  walk:     { expr: 'happy', la: [110, 120], ra: [70, 40], ll: [115, 95], rl: [65, 100], lean: 4, scarfWave: 10 },
  point:    { expr: 'surprised', la: [125, 100], ra: [-5, -5], ll: [102, 90], rl: [78, 90] },
  jump:     { expr: 'laugh', la: [-170, -120], ra: [-10, -60], ll: [125, 75], rl: [55, 105], scarfWave: 12 },
};

const cell = (svg, w, h, vb, label) => `<figure><svg viewBox="${vb}" width="${w}" height="${h}">${svg}</svg><figcaption>${label}</figcaption></figure>`;
const exprs = ['happy', 'laugh', 'surprised', 'thinking', 'sad', 'angry'];
const urdu = { happy: 'خوش', laugh: 'ہنسی', surprised: 'حیرت', thinking: 'سوچ', sad: 'اداس', angry: 'غصہ' };

const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff7ec;font-family:'Noto Naskh Arabic','Segoe UI',sans-serif;color:${INK};width:1600px}
.wrap{padding:40px 50px}
h1{margin:0;font-size:64px;letter-spacing:2px} .sub{font-size:24px;opacity:.75;margin:6px 0 22px}
.row{display:flex;gap:18px;align-items:flex-end;flex-wrap:wrap}
figure{margin:0;background:#fff;border-radius:22px;padding:10px 10px 6px;box-shadow:0 4px 0 #f0dcc2;text-align:center}
figcaption{font-size:22px;font-weight:700;padding:4px 0}
h2{font-size:30px;margin:28px 0 12px}
.pal{display:flex;gap:14px} .sw{width:120px;border-radius:14px;overflow:hidden;background:#fff;box-shadow:0 4px 0 #f0dcc2;font-size:16px;text-align:center}
.sw div{height:60px}
.hero{display:flex;gap:30px;align-items:center}
.notes{font-size:22px;line-height:1.6}
</style></head><body><div class="wrap">
<div class="hero">
${cell(character(POSES.wave), 430, 560, '-150 -140 300 390', 'BULBU — main pose')}
<div><h1>BULBU</h1><div class="sub">Original stickman mascot · character model sheet</div>
<div class="notes">
• Stickman body: 9px ink lines, round white hands<br>
• Big round head, one curly hair-spike (signature)<br>
• Orange scarf = instantly recognisable in any thumbnail<br>
• Teal shoes · pink cheeks · glowing bulb appears on "idea" moments<br>
• Head = ~⅓ of height (chibi ratio → reads well on mobile)
</div>
<h2>Palette</h2><div class="pal">
${[[INK,'Ink'],[SCARF,'Scarf'],[SCARF_D,'Scarf shade'],[SHOE,'Shoes'],[BLUSH,'Blush'],[BULB,'Bulb']].map(([c,n])=>`<div class="sw"><div style="background:${c}"></div>${n}<br>${c}</div>`).join('')}
</div></div></div>
<h2>Expressions · تاثرات</h2><div class="row">
${exprs.map(e => cell(head(e), 200, 185, '-80 -95 160 150', `${e} · ${urdu[e]}`)).join('')}
</div>
<h2>Poses</h2><div class="row">
${['stand','walk','point','idea','jump'].map(p => cell(character(POSES[p]), 250, 335, '-150 -150 300 400', p)).join('')}
</div></div></body></html>`;

require('fs').writeFileSync(__dirname + '/sheet.html', html);
// single transparent character files
for (const p of Object.keys(POSES)) {
  require('fs').writeFileSync(`${__dirname}/bulbu_${p}.svg`, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-150 -150 300 400" width="1200" height="1600">${character(POSES[p])}</svg>`);
}
