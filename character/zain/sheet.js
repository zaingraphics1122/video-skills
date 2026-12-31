const fs=require('fs');const {char,head,svg,C}=require('./toon.js');
const ex=[['smile','مسکان'],['happy','خوش'],['surprised','حیرت'],['thinking','سوچ'],['sad','اداس'],['angry','غصہ']];
const poses=[['cross','smile','بازو باندھے'],['wave','happy','ہیلو'],['point','surprised','اشارہ']];
const cell=(inner,vb,w,h,l)=>`<figure><svg viewBox="${vb}" width="${w}" height="${h}">${inner}</svg><figcaption>${l}</figcaption></figure>`;
const html=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;width:1600px;background:linear-gradient(#fff4e6,#ffe9d2);font-family:'Noto Naskh Arabic','Segoe UI',sans-serif;color:#2a1c16}
.w{padding:36px 48px}h1{font-size:60px;margin:0}.sub{font-size:24px;opacity:.7;margin:4px 0 18px}
.row{display:flex;gap:16px;align-items:flex-end}figure{margin:0;background:#fff;border-radius:24px;padding:8px 8px 4px;box-shadow:0 5px 0 #f1d2b0;text-align:center}
figcaption{font-size:22px;font-weight:700;padding:2px 0 6px}h2{font-size:30px;margin:26px 0 12px}
.top{display:flex;gap:28px;align-items:flex-start}.pal{display:flex;gap:10px;flex-wrap:wrap}.sw{width:96px;background:#fff;border-radius:12px;overflow:hidden;font-size:14px;text-align:center;box-shadow:0 4px 0 #f1d2b0}.sw div{height:46px}
.notes{font-size:22px;line-height:1.7}</style></head><body><div class="w">
<div class="top">${cell(char('smile','cross'),'70 30 460 720',420,657,'Main pose')}
<div><h1>Your Toon · آپ کا کارٹون</h1><div class="sub">Original chibi mascot — based on your own photo</div>
<div class="notes">• Signature tall quiff swept to the right<br>• Mustache + goatee, thick eyebrows<br>• Grey zip polo with striped collar, silver watch<br>• Big head + small body = cute and clear on mobile<br>• Same drawing every time → same look in every video</div>
<h2>Palette</h2><div class="pal">${[['skin','Skin'],['hair','Hair'],['shirt','Shirt'],['stripe','Collar'],['jean','Jeans'],['watch','Watch']].map(([k,n])=>`<div class="sw"><div style="background:${C[k]}"></div>${n}<br>${C[k]}</div>`).join('')}</div>
<h2>Poses</h2><div class="row">${poses.map(([p,e,l])=>cell(char(e,p),'70 30 520 720',200,277,l)).join('')}</div>
</div></div>
<h2>Expressions · تاثرات</h2><div class="row">${ex.map(([e,l])=>cell(head(e),'150 40 300 420',218,305,e+' · '+l)).join('')}</div>
</div></body></html>`;
fs.writeFileSync('sheet.html',html);
for(const [p,e] of poses) fs.writeFileSync(`pose_${p}.svg`,svg(char(e,p),'70 30 520 720',1040,1440));
for(const [e] of ex) fs.writeFileSync(`face_${e}.svg`,svg(head(e),'150 40 300 420',900,1260));
