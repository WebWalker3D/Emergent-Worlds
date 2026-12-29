// Small hand-drawn pixel layers shared by the portrait and map views.
(() => {
  const palette = lines => lines.map(line => line.split(' ').map(c => '#' + c));
  const skin = palette([
    '974639 d88159 f9b67f ffda98', '623037 a64f39 c1774e ea9b67',
    'ae5448 e68d6c ffc59a ffe0b1', '743734 b96041 e79452 ffc277',
    '482434 763733 97503d c87752', '91423e d17555 f4a374 ffd285',
    '512734 873d36 b65c40 d98d59', '804039 bb6445 da8355 f6b26f'
  ]);
  const hair = palette([
    '311f30 4c2c34 723937 a8563c', '402134 893735 d66037 ff9250',
    '141628 272239 433651 645275', '653636 ac6239 f9ae49 ffdf83',
    '211628 352032 4a2d36 7a443a', '112234 1e3347 2e4a5c 557281',
    '4b2c37 7c4038 a8603a d88b4b', '231728 361d2c 562935 87443f',
    '36314b 756779 aba1a1 e4d9c9', '4e4659 837e8e c7bfbd fff6da'
  ]);
  const cloth = palette([
    '163444 236760 49ae85 93d97b','372541 733d77 b06191 e890a8',
    '34293e 664237 b16b40 efa855','1c2c4c 345387 5396c1 90d9d6',
    '481f35 942d3d db5046 ff9564','2d284d 4e4584 8479be b0a1e9',
    '253343 456347 759c46 b5ce61','43223b 973d43 dc7938 ffb450'
  ]);
  const back = palette([
    '395184 637cb2','386874 63a6a5','814552 ba6a68','3c5a51 739764',
    '985844 cf8e4f','5b4778 8a6da0','375578 5b87a2','94664e e8af72'
  ]);
  const ink = '#161521', white = '#fff1ce', gold = '#ffcf59';
  const cache = new Map();
  function render({id, age, role}, small) {
    const key = [id,age,role,small].join('/');
    if(cache.has(key)) return cache.get(key);
    let seed = id | 0;
    function pick(n) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return (seed >>> 8) % n;
    }
    const [s0,s1,s2,s3] = skin[pick(skin.length)];
    const [h0,h1,h2,h3] = hair[age >= 58 ? 8+pick(2) : pick(8)];
    const [c0,c1,c2,c3] = cloth[pick(cloth.length)];
    const [b0,b1] = back[pick(back.length)];
    const cut = pick(9), beard = pick(5) === 0 && age >= 25;
    const long = [1,4,5].includes(cut);
    const glasses = role === 'Teacher' || pick(9) === 0;
    const hat = /Grower|Beekeeper/.test(role) && pick(4);
    const cap = /Fisher|Sailor|Miner/.test(role) && pick(3);
    const size = small ? 10 : 24, height = small ? 15 : 24;
    const canvas = typeof document === 'undefined' ? new OffscreenCanvas(size, height) : document.createElement('canvas');
    canvas.width = size;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    const rect = (color,x,y,w=1,h=1) => {
      ctx.fillStyle = color;
      ctx.fillRect(x,y,w,h);
    };
    if (small) {
      // Back of head, face, fringe, tunic and boots.
      rect(ink,3,0,4); rect(ink,2,1,6,7); rect(ink,1,2,8,4);
      rect(h1,2,2,6,4); rect(h2,3,1,4,3); rect(h3,3,2,2);
      rect(s1,3,4,5,2); rect(s2,4,4,4,3); rect(s3,5,3,2);
      rect(ink,4,4,1,2); rect(ink,7,4,1,2); rect(h2,3,3,2);
      rect(s2,2,5);
      if (long) {
        rect(ink,1,6,2,4);rect(h2,2,6,1,3);
      }
      if (beard) rect(h2,4,6,4);
      if (cut===7) {rect(ink,1,0,3,2);rect(h2,2,0,2,2);}
      if(hat) {
        rect('#bf6e39',2,1,6,2);rect(gold,3,0,4,2);rect(ink,0,2,10,2);
        rect(gold,0,2,10);
      } else if(cap) {
        rect(c2,3,1,4,2);rect(c3,2,2,6);
      }
      rect(ink,2,8,6,5);rect(ink,1,9,8,3);rect(ink,2,13,3,2);rect(ink,6,13,2,2);
      rect(c1,2,9,6,2);rect(c2,3,8,4,4);rect(c3,4,8,2,2);
      rect(s2,2,11);rect(s2,7,11);rect(gold,5,12);rect(c1,3,13);rect(c1,6,13);
      rect([gold,white,c3,h2][id % 4],3+(id % 3),9);
    } else {
      // Background, directional light and shoulder line.
      rect(b0,0,0,24,24);rect(b1,0,0,24,14);
      for(let x=0;x<24;x+=2) rect(b1,x,14);
      if(long) {
        rect(ink,3,8,17,12);rect(ink,2,14,19,7);
        rect(h1,4,8,15,12);rect(h2,4,14,1,5);rect(h2,18,13,1,4);
      }
      rect(ink,2,20,20,4);rect(ink,1,22,22,2);rect(ink,4,19,16);rect(ink,7,18,10);rect(ink,3,19,18);rect(c1,5,19,13);rect(c3,5,19,2);
      rect(c1,3,21,18,3);rect(c2,4,20,13,4);rect(c3,4,20,5);rect(c3,3,21,2);
      rect(c2,2,22,2,2);rect(c1,20,22,2,2);rect(c0,17,20,2,4);
      rect(c0,6,20,12,2);rect(c0,8,22,8,2);rect(s0,9,17,6,6);
      rect(s1,11,20,4,2);
      if(/Mason|Carpenter|Miner|Forester/.test(role)) {
        for(const x of [6,16]) {rect('#6d3934',x,20,2,4);rect('#b26539',x,21,1,3);rect(gold,x,22);}
      } else {
        rect(c1,7,20,3,2);rect(c3,7,20,3);rect(c1,9,22,3,2);rect(c2,9,22,2);
        rect(c1,14,21,3,2);rect(c3,15,20,2);rect(c2,13,23,2);
        rect(gold,12,22,2,2);rect(white,12,22);
      }
      // Face and ears.
      rect(ink,5,6,14,10);rect(ink,6,15,12,3);rect(ink,8,17,9,2);rect(ink,9,19,7);
      rect(ink,3,11,17,4);rect(ink,4,15,3);
      rect(s1,6,7,12,9);rect(s1,7,15,10,2);rect(s1,8,17,8);rect(s1,10,18,5);
      rect(s2,8,8,10,7);rect(s2,9,14,8,3);rect(s2,10,17,6);
      rect(s3,11,8,5,2);rect(s3,12,10,2);
      rect(s2,4,12,2,3);rect(s0,5,13,1,2);rect(s1,18,12,1,2);
      rect(s0,6,14,1,2);rect(s0,7,16);
      if(pick(3)===0 || role==='Merchant') {rect(gold,5,15,1,2);rect(white,5,15);}
      if(beard) {
        rect(h1,7,14,1,3);rect(h1,8,15,10,3);rect(h1,9,18,8);rect(h1,10,19,5);
        rect(h2,10,14,6);rect(h2,10,16,1,2);rect(h2,11,17,4);rect(h2,13,18,3);
        rect(s1,11,15,4,2);
      }
      // Eyes, brows, nose and expression.
      const smile = pick(3);
      const iris = [ink,'#215560','#513147','#495e43'][pick(4)];
      for(const x of [9,15]) {
        rect(h0,x-1,9,3);rect(white,x-1,11,3,2);rect(ink,x,11,2,2);
        rect(iris,x,12);
        rect(s1,x-1,13,3);
        if(!glasses && smile===0) rect(h0,x+(x===9?2:-2),10);
        if(glasses) {
          rect(h0,x-2,10,5);rect(h0,x-2,11,1,2);rect(h0,x+2,11,1,2);
          rect(h0,x-1,13,3);rect('#b6eded',x-1,11);
        } else if(pick(4)===0) rect(s0,x-1,13);
      }
      if(glasses) {rect(h0,5,11,2);rect(h0,12,11);}
      rect(s1,12,14,2);rect(s3,12,13);
      rect(s0,11,16,3);if(smile!==0) rect(s0,14,15);
      if(!beard) rect(s3,12,17,2);
      // Hair volume, edge lighting, and asymmetrical bangs.
      rect(ink,4,5,16,3);rect(ink,4,8,1,3);rect(ink,19,8,1,3);rect(ink,5,4,14);rect(ink,6,3,12);rect(ink,8,2,8);
      rect(h1,5,5,14,3);rect(h1,5,8,2,4);rect(h1,18,8,1,3);
      rect(h2,6,4,11,3);rect(h2,8,3,8);rect(h3,8,4,5);rect(h3,6,5,3);
      rect(s1,8,8,9);rect(s2,12,8,4);rect(h0,6,10,1,2);
      switch(cut) {
        case 0: case 4:
          rect(h2,6,7,5);rect(h2,7,8,2);rect(h1,14,6,3,3);rect(h2,15,6,3,2);
          rect(h1,7,9);rect(h3,12,5,2);break;
        case 1: case 7:
          if(cut===7) {
            rect(ink,5,1,7,4);rect(ink,6,0,5);rect(h2,6,1,5,3);rect(h3,7,1,2);
          }
          rect(h1,6,7,4,2);rect(h1,7,9,1,3);rect(h1,9,7,4);
          rect(h2,7,6,5,2);rect(h2,5,7,2,3);rect(h3,5,7,2);rect(h3,6,6,3);
          rect(h1,17,7,2,3);break;
        case 2: case 5:
          for(const [x,y] of [[3,7],[4,4],[7,2],[11,1],[15,3],[17,6]]) {
            rect(ink,x,y,4,3);rect(h1,x+1,y,2,4);rect(h2,x,y+1,3,2);rect(h3,x+1,y+1);
          }
          rect(h1,9,7,3,2);rect(h2,8,7,3);rect(h2,14,6,2,2);break;
        case 3:
          rect(h1,9,5,8,2);rect(h2,11,5,5);rect(h0,7,7,2);rect(h2,7,6,2);
          rect(s1,10,7,5);break;
        case 6:
          rect(h2,8,5,8,3);rect(h2,12,8,2);rect(h1,12,9);
          rect(h2,15,7,3,2);rect(h3,14,5,2);break;
        default:
          rect(c1,4,6,15,2);rect(c2,5,6,12);rect(c3,8,6,5);
          rect(h2,6,5,5,2);rect(h3,7,5,3);rect(h1,6,7,3,2);rect(gold,16,6,2,2);
      }
      if(hat || cap) {
        const top = hat ? '#f2ae45' : c2, light = hat ? '#ffe081' : c3;
        rect(ink,4,4,16,3);rect(ink,5,2,14,3);rect(ink,7,1,10);
        rect(top,6,3,12,3);rect(top,7,2,10);rect(light,7,3,5);rect(light,6,4,3);
        rect(c1,5,5,14,2);rect(c2,6,5,8);
        if(hat) {
          rect(ink,1,6,22,3);rect(ink,3,5,2);rect(ink,19,5,2);
          rect(top,2,7,20);rect(top,3,6,18);rect(light,4,6,11);
        } else {
          rect(c2,5,6,14);rect(c3,6,6,8);rect(gold,15,5,2,2);
        }
      } else if(role === 'Healer') {
        rect('#539156',5,5,1,4);rect('#94c153',4,5);rect('#94c153',8,7);
        rect(white,5,8,4,2);rect(white,6,7,2,4);rect(gold,6,8,2,2);
      }
    }
    // A worker can draw the sprite directly without encoding or decoding a PNG.
    if (typeof document === 'undefined') return canvas;
    const url = canvas.toDataURL();
    cache.set(key,url);
    return url;
  }
  globalThis.portrait = person => render(person,false);
  globalThis.sprite = person => render(person,true);
})();
