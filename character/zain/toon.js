// Original chibi mascot based on the user's own photo. node toon.js -> SVGs
const fs = require('fs');
const C = { ink:'#2a1c16', skin:'#c48a5c', skinD:'#a66e45', skinL:'#d9a578', hair:'#1b1412', hairL:'#3a2a25',
  shirt:'#3b3f4a', shirtD:'#2c2f38', stripe:'#cfd3da', jean:'#2f4a73', jeanD:'#243a5c', shoe:'#ffffff', sole:'#d9dde3',
  watch:'#c9ced6', watchD:'#8d949e', blush:'#e9876f', eyeW:'#ffffff', iris:'#4a2a18' };
const S = 'stroke="'+C.ink+'" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"';

function face(expr){
  let brows, eyes, mouth, extra='';
  const eye=(x,ry=30,look=0)=>`<ellipse cx="${x}" cy="300" rx="22" ry="${ry}" fill="${C.eyeW}" ${S}/>
     <ellipse cx="${x+look}" cy="${304}" rx="15" ry="${Math.min(20,ry-6)}" fill="${C.iris}"/>
     <ellipse cx="${x+look}" cy="${306}" rx="8" ry="${Math.min(12,ry-10)}" fill="#120a06"/>
     <circle cx="${x+look+6}" cy="294" r="6" fill="#fff"/><circle cx="${x+look-6}" cy="314" r="3" fill="#fff"/>`;
  switch(expr){
    case 'smile': default:
      brows=`<path d="M216 250 Q240 238 266 248" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M334 248 Q360 238 384 250" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      eyes=eye(244)+eye(356);
      mouth=`<path d="M276 376 Q300 392 324 376" stroke="${C.ink}" stroke-width="5" fill="none" stroke-linecap="round"/>`; break;
    case 'happy':
      brows=`<path d="M216 244 Q240 230 266 242" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M334 242 Q360 230 384 244" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      eyes=`<path d="M222 306 Q244 282 266 306" stroke="${C.ink}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M334 306 Q356 282 378 306" stroke="${C.ink}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
      mouth=`<path d="M268 372 Q300 412 332 372 Z" fill="#7a2b22" ${S}/><path d="M282 392 Q300 404 318 392 Q300 384 282 392Z" fill="#e86a6a"/>`; break;
    case 'surprised':
      brows=`<path d="M214 236 Q240 220 266 234" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M334 234 Q360 220 386 236" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      eyes=eye(244,34)+eye(356,34);
      mouth=`<ellipse cx="300" cy="386" rx="13" ry="17" fill="#7a2b22" ${S}/>`; break;
    case 'thinking':
      brows=`<path d="M216 254 L266 252" stroke="${C.hair}" stroke-width="11" stroke-linecap="round"/><path d="M334 240 Q360 226 384 242" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      eyes=eye(244,26,8)+eye(356,30,8);
      mouth=`<path d="M282 382 Q304 374 324 384" stroke="${C.ink}" stroke-width="5" fill="none" stroke-linecap="round"/>`; break;
    case 'sad':
      brows=`<path d="M218 252 Q244 248 266 236" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M334 236 Q356 248 382 252" stroke="${C.hair}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      eyes=eye(244,26)+eye(356,26);
      mouth=`<path d="M280 390 Q300 376 320 390" stroke="${C.ink}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
      extra=`<path d="M378 330 q8 16 0 22 q-8 -6 0 -22z" fill="#6cc6ff" stroke="${C.ink}" stroke-width="3"/>`; break;
    case 'angry':
      brows=`<path d="M214 240 L268 262" stroke="${C.hair}" stroke-width="12" stroke-linecap="round"/><path d="M332 262 L386 240" stroke="${C.hair}" stroke-width="12" stroke-linecap="round"/>`;
      eyes=eye(244,24)+eye(356,24);
      mouth=`<path d="M276 388 Q300 374 324 388" stroke="${C.ink}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
      extra=`<path d="M398 180 l12 14 l-16 -2 l14 14" stroke="#e5413a" stroke-width="6" fill="none" stroke-linecap="round"/>`; break;
  }
  const blush=`<ellipse cx="222" cy="348" rx="17" ry="9" fill="${C.blush}" opacity=".55"/><ellipse cx="378" cy="348" rx="17" ry="9" fill="${C.blush}" opacity=".55"/>`;
  const nose=`<path d="M298 330 Q306 346 296 350" stroke="${C.skinD}" stroke-width="5" fill="none" stroke-linecap="round"/>`;
  // mustache + goatee
  const beard=`<path d="M264 366 Q282 352 300 360 Q318 352 336 366 Q318 362 300 368 Q282 362 264 366Z" fill="${C.hair}"/>
    <path d="M284 394 Q300 390 316 394 Q320 418 300 428 Q280 418 284 394Z" fill="${C.hair}"/>`;
  return blush+nose+beard+brows+eyes+mouth+extra;
}

function head(expr){
  return `
  <!-- ears -->
  <ellipse cx="180" cy="300" rx="20" ry="28" fill="${C.skin}" ${S}/><ellipse cx="420" cy="300" rx="20" ry="28" fill="${C.skin}" ${S}/>
  <path d="M178 290 q8 10 0 22" stroke="${C.skinD}" stroke-width="4" fill="none"/><path d="M422 290 q-8 10 0 22" stroke="${C.skinD}" stroke-width="4" fill="none"/>
  <!-- face: round with soft pointed chin -->
  <path d="M184 262 Q182 352 232 402 Q268 434 300 436 Q332 434 368 402 Q418 352 416 262 Q414 176 300 172 Q186 176 184 262Z" fill="${C.skin}" ${S}/>
  <path d="M196 292 Q202 368 250 412 Q220 376 214 300Z" fill="${C.skinD}" opacity=".35"/>
  ${face(expr)}
  <!-- hair: rounded full pompadour swept up and right, short faded sides -->
  <path d="M186 284 Q178 236 192 204 L206 208 Q204 246 196 284Z" fill="${C.hairL}" ${S}/>
  <path d="M414 284 Q422 236 408 204 L394 208 Q396 246 404 284Z" fill="${C.hairL}" ${S}/>
  <path d="M194 236 Q190 186 222 160 Q240 116 296 102 Q364 88 404 118 Q438 144 428 188 Q424 214 410 236
           Q400 216 380 210 Q362 226 330 222 Q304 212 278 222 Q248 218 228 230 Q210 238 194 236 Z" fill="${C.hair}" ${S}/>
  <path d="M228 232 Q238 198 286 190 Q312 188 330 198 Q296 196 268 210 Q248 220 240 240 Z" fill="${C.hair}" ${S}/>
  <path d="M250 150 Q300 116 372 120 M232 190 Q290 150 398 160 M300 206 Q350 186 412 196" stroke="${C.hairL}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
}

function body(pose){
  const legs=`
   <path d="M246 600 L240 700 L290 700 L298 640 L306 640 L312 700 L362 700 L356 600 Z" fill="${C.jean}" ${S}/>
   <path d="M300 612 L300 640" stroke="${C.jeanD}" stroke-width="5"/>
   <path d="M228 696 Q228 724 252 726 L298 726 Q306 712 292 698 Z" fill="${C.shoe}" ${S}/><path d="M232 718 L296 718" stroke="${C.sole}" stroke-width="6"/>
   <path d="M372 696 Q372 724 348 726 L304 726 Q296 712 310 698 Z" fill="${C.shoe}" ${S}/><path d="M368 718 L304 718" stroke="${C.sole}" stroke-width="6"/>`;
  const torso=`
   <path d="M232 470 Q300 448 368 470 Q392 540 368 616 L232 616 Q208 540 232 470Z" fill="${C.shirt}" ${S}/>
   <path d="M262 456 L300 492 L338 456 L326 446 L300 470 L274 446 Z" fill="${C.shirt}" ${S}/>
   <path d="M268 452 L300 482 M332 452 L300 482" stroke="${C.stripe}" stroke-width="3"/>
   <path d="M300 482 L300 540" stroke="#15161a" stroke-width="5"/><rect x="295" y="530" width="10" height="16" rx="3" fill="#15161a"/>
   <path d="M330 520 l8 -4 l8 4 l-8 2z" fill="${C.stripe}"/>`;
  let arms;
  if(pose==='cross'){
    arms=`
   <path d="M236 478 Q206 520 222 572 L262 566 Q252 530 262 500Z" fill="${C.shirtD}" ${S}/>
   <path d="M364 478 Q394 520 378 572 L338 566 Q348 530 338 500Z" fill="${C.shirtD}" ${S}/>
   <path d="M214 556 Q300 520 386 556 Q392 580 380 590 Q300 562 220 590 Q206 578 214 556Z" fill="${C.shirt}" ${S}/>
   <ellipse cx="226" cy="566" rx="20" ry="17" fill="${C.skin}" ${S}/>
   <ellipse cx="374" cy="566" rx="20" ry="17" fill="${C.skin}" ${S}/>
   <rect x="246" y="548" width="26" height="30" rx="6" fill="${C.watch}" stroke="${C.ink}" stroke-width="4" transform="rotate(-18 259 563)"/>
   <circle cx="259" cy="563" r="8" fill="#fff" stroke="${C.watchD}" stroke-width="3"/>`;
  } else if(pose==='wave'){
    arms=`
   <path d="M238 478 Q206 530 216 590 L246 590 Q244 540 262 500Z" fill="${C.shirtD}" ${S}/>
   <ellipse cx="231" cy="598" rx="18" ry="17" fill="${C.skin}" ${S}/>
   <path d="M362 480 Q410 470 428 410 L456 420 Q440 492 372 520Z" fill="${C.shirtD}" ${S}/>
   <rect x="428" y="398" width="28" height="22" rx="6" fill="${C.watch}" stroke="${C.ink}" stroke-width="4" transform="rotate(18 442 409)"/>
   <path d="M432 404 Q426 376 438 360 Q446 352 452 362 L454 348 Q462 340 468 350 L470 346 Q478 340 482 352 L480 372 Q486 362 492 368 Q492 392 470 408Z" fill="${C.skin}" ${S}/>`;
  } else { // point
    arms=`
   <path d="M238 478 Q206 530 216 590 L246 590 Q244 540 262 500Z" fill="${C.shirtD}" ${S}/>
   <ellipse cx="231" cy="598" rx="18" ry="17" fill="${C.skin}" ${S}/>
   <path d="M362 480 Q420 500 470 486 L474 516 Q414 534 366 520Z" fill="${C.shirtD}" ${S}/>
   <path d="M470 484 Q492 478 506 490 L540 486 Q550 492 540 500 L506 506 Q500 520 476 518Z" fill="${C.skin}" ${S}/>`;
  }
  return legs+torso+arms;
}

const char=(expr='smile',pose='cross')=>`<g>${body(pose)}<rect x="282" y="420" width="36" height="40" fill="${C.skinD}" ${S}/>${head(expr)}</g>`;
const svg=(inner,vb='70 30 460 720',w=920,h=1440)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}" width="${w}" height="${h}">${inner}</svg>`;
module.exports={char,head,svg,C};
if(require.main===module){
  fs.writeFileSync('main.svg',svg(char('smile','cross')));
}
