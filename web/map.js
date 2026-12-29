// A seeded pixel-art atlas. Locations remain fixed between observations.
(() => {
  let cacheKey, drawScene;
  globalThis.drawVillage = (canvas, world = {}, townKey='Alderfall') => {
    const town=world.lands?.[townKey], level=town?.level??1;
    const biome=town?.biome||'River';
    if(townKey==='Orbit') return globalThis.drawOutpost(canvas,level);
    const season = (world.season || 'spring').toLowerCase();
    const era = Math.min(world.civ?.era??0, townKey==='Alderfall'?6:Math.max(0,level-1));
    const known=world.civ?.known;
    const key=[season,era,biome,level,known?'explicit':'default',...Object.keys(known??{}).sort()].join('/');
    if (cacheKey!==key) {
      drawScene=paintSeason(season,era,known,biome,level);
      cacheKey=key;
    }
    drawScene(canvas, world);
  };
  // Retain only one season and era's background, even when switching between pages.
  function paintSeason(season,era,known,biome,level) {
    const capital=biome==='River', tier=capital?6:level;
    const has=(tech,stage)=>tier>=stage&&(known ? Object.hasOwn(known,tech) : era>=stage);
    const base = typeof document === 'undefined' ? new OffscreenCanvas(560, 320) : document.createElement('canvas');
    const lamps=[];
    const W = base.width = 560, H = base.height = 320;
    let ctx = base.getContext('2d', { alpha: false });
    const autumn = season === 'autumn' || season === 'fall', winter = biome==='Snow'||season==='winter'&&biome!=='Volcano'&&biome!=='Coast', summer = season==='summer';
    let seed = capital ? 3191 : 3791*biome.charCodeAt(0)+biome.length;
    const rand = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
    const int = (a,b) => Math.floor(rand() * (b-a+1)) + a;
    const pick = a => a[int(0,a.length-1)];
    const box = (x,y,w,h,c) => {
      ctx.fillStyle = c;
      ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
    };
    const dot = (x,y,c) => box(x,y,1,1,c);
    const oval = (x,y,w,h,c) => {
      h = Math.ceil(h);
      for(let t = -h; t<=h; t++) {
        const r = Math.round(w * Math.sqrt(1 - t*t/((h+.25)*(h+.25))));
        box(x-r,y+t,r*2+1,1,c);
      }
    };
    const line = (x,y,u,v,c,w=1) => {
      const n = Math.max(Math.abs(u-x),Math.abs(v-y),1);
      for(let i=0;i<=n;i++) box(x+(u-x)*i/n,y+(v-y)*i/n,w,w,c);
    };
    // Pixel-perfect polygon scan conversion avoids anti-aliased seams.
    function poly(c,...p) {
      let top = H, bottom = 0;
      for (let i=1;i<p.length;i+=2) {
        top=Math.min(top,p[i]); bottom=Math.max(bottom,p[i]);
      }
      for(let y=Math.round(top);y<bottom;y++) {
        const xs = [];
        for(let i=0,j=p.length-2;i<p.length;j=i,i+=2) {
          if((p[i+1] > y) !== (p[j+1] > y))
            xs.push(Math.round(p[i]+(p[j]-p[i])*(y-p[i+1])/(p[j+1]-p[i+1])));
        }
        xs.sort((a,b)=>a-b);
        for(let i=0;i+1<xs.length;i+=2) box(xs[i],y,xs[i+1]-xs[i],1,c);
      }
    }
    const ink='#243333', wood='#5e3827', plank='#aa6534', gold='#ffc655', ivory='#ffe4a3';
    const shadow='#13283366';
    const colors={
      Forest:['#57934b','#568440','#6b9f47','#3d7640','#a4c655'],
      Volcano:['#855247','#764742','#995e42','#603f3a','#d79755'],
      Mountains:['#9f9f71','#949768','#abab79','#7d865a','#c6be82'],
      Coast:['#dfb35c','#d3a556','#eeba65','#ba8546','#ffdf7f'],
      Plains:['#babb52','#a9ad4b','#cdca5f','#97a13e','#eed663'],
    };
    const grass=winter ? ['#d0dedb','#bdced0','#e2e7dd','#a5bac0','#eff5ed'] :
      colors[biome]|| (autumn ? ['#a0a44e','#919339','#b0aa55','#807f39','#d7b758'] :
      summer ? ['#94b34f','#82a349','#a1be51','#738e43','#c3cd56'] :
      ['#77a949','#6ca044','#8ab74d','#608f3e','#bbd862']);
    const leaves=winter ? ['#193c43','#355962','#608081','#97aead','#deeae7'] :
      autumn ? ['#4e3a32','#893f26','#bf5f20','#e58529','#ffc54d'] :
      ['#153934','#185a43','#357d3f','#64a239','#a5ca41'];
    const fir=winter ? leaves : ['#102e33','#104033','#175b42','#287449','#5da34d'];
    const earth = era>=4 ? ['#748589','#d4d0b5','#9ea6a0','#596274','#7c8592'] :
      era>=3 ? ['#8d7969','#a59680','#bdb19d','#b5a48e','#dbccb3'] :
      era>=1 ? ['#a28b68','#bc9565','#e4c48e','#efd19d','#f8e3b5'] :
      ['#9e7e47','#bf9956','#dcb568','#eac57e','#f1d397'];
    const slate = biome==='Volcano'?['#312634','#493038','#694141','#a53922','#ed7e30']:['#343739','#535153','#7b7370','#998e80','#caba9c'];

    // Stone aqueducts, paved crossings and civic buildings.
    const stone='#d0bb98', cream='#fff1cb', steel='#415071', pearl='#e1edf1', cyan='#56e3eb';
    function arches(x,y,n,h) {
      box(x,y-h,n*16+5,6,slate[1]);box(x,y-h,n*16+5,4,stone);box(x,y-h,n*16+5,1,cream);
      for (let j=0;j<=n;j++) {
        const u=x+j*16;
        box(u,y-h+4,5,h-3,slate[1]);box(u,y-h+4,3,h-4,stone);
        for(let i=6;i<h;i+=4) box(u,y-h+i,3,1,slate[3]);
        box(u-1,y-2,7,2,slate[2]);box(u-1,y-3,7,1,cream);
        for(let a=1;a<=4;a++) {
          if(j<n) box(u+5,y-h+3+a,5-a,1,a<3?stone:slate[3]);
          if(j>0) box(u-5+a,y-h+3+a,5-a,1,a<3?stone:slate[3]);
        }
      }
    }
    function newBridge(x,y,w) {
      box(x-w,y-8,w*2,18,shadow);
      box(x-w,y-7,w*2,14,earth[3]);
      if(era<3) {
        for(let i=-w;i<w;i+=4) box(x+i,y-6,1,11,slate[3]);
        arches(x-w-2,y+16,3,11);
        for(let i of [-8,4]) {
          box(x-w,y+i,w*2,2,slate[1]);
          box(x-w,y+i,w*2,1,cream);
          for(let k=-w;k<=w;k+=8) {
            box(x+k-1,y+i-3,3,4,slate[2]);
            box(x+k-1,y+i-3,3,2,stone);
          }
        }
      } else {
        // Riveted iron truss.
        box(x-w-1,y+5,w*2+3,5,ink);box(x-w,y+6,w*2,2,'#a75334');
        for(let i=-w;i<w;i+=8) {
          const j=(i%16)?-8:-18;
          line(x+i,y+j,x+i+8,y-26-j,ink,2);
          line(x+i,y+j,x+i+8,y-26-j,'#d87545');
        }
        for(const dy of [-18,-8]) {
          box(x-w,y+dy,w*2+1,3,wood);box(x-w,y+dy,w*2+1,1,'#f78a55');
        }
        if(era>=4) for(let i=-w;i<w;i+=8) box(x+i,y,4,1,gold);
      }
    }
    function temple(x,y) {
      oval(x,y-2,37,7,shadow);
      box(x-29,y-34,58,33,slate[1]);
      box(x-26,y-29,53,24,'#ab7952');
      box(x-6,y-22,12,20,wood);
      for(let j=-25;j<=25;j+=10) {
        box(x+j-3,y-26,7,21,'#937658');box(x+j-2,y-26,5,20,stone);
        box(x+j-2,y-26,2,20,cream);box(x+j-4,y-27,9,3,cream);
        box(x+j-4,y-7,9,2,cream);
      }
      poly(wood,x-35,y-29,x,y-49,x+36,y-29);
      poly('#c55331',x-33,y-30,x,y-48,x+34,y-30);
      poly(cream,x-30,y-30,x,y-45,x+31,y-30);
      poly('#a96c3f',x-22,y-31,x,y-42,x+23,y-31);
      oval(x,y-35,4,4,gold);oval(x,y-35,2,2,ivory);
      for(let k=0;k<3;k++) {
        box(x-30-k*2,y-5+k*2,60+k*4,2,slate[2]);
        box(x-30-k*2,y-5+k*2,60+k*4,1,cream);
      }
      box(x-34,y-30,69,3,cream);box(x-34,y-30,69,1,wood);
      for(let j=-30;j<=30;j+=3) box(x+j,y-28,1,2,slate[3]);
      for(let k of [-18,18]) {
        box(x+k-2,y-24,5,13,'#b22c23');box(x+k-1,y-23,3,11,'#e54631');
        box(x+k-1,y-20,3,2,gold);
      }
    }
    function wall(x,y,n,h) {
      box(x,y-h,n,h,ink);box(x+1,y-h,n-2,h-2,'#a89480');
      for(let j=1;j<h-1;j+=4) {
        for(let i=(j%8)+1;i<n-6;i+=7) box(x+i,y-h+j,6,3,((i+j)%4)?stone:slate[3]);
      }
      box(x-1,y-h,n+2,3,slate[1]);box(x-1,y-h,n+2,1,cream);
      for(let i=0;i<n-3;i+=7) {
        box(x+i,y-h-4,5,4,slate[1]);box(x+i,y-h-4,4,3,stone);box(x+i,y-h-4,4,1,cream);
      }
    }
    function keep(x,y) {
      tower(x,y-12,12,40);
      wall(x-28,y-2,56,26);
      for(let i of [-25,25]) {
        tower(x+i,y,8,31);
        wall(x+i-9,y,18,10);
      }
      wall(x-15,y,30,18);
      oval(x,y-9,7,6,ink);box(x-7,y-9,15,10,ink);
      oval(x,y-9,5,5,wood);box(x-5,y-9,11,9,wood);
      for(let i=-4;i<=4;i+=2) box(x+i,y-10,1,9,plank);
      box(x-8,y-3,17,1,ink);box(x-8,y-8,17,1,ink);
    }

    // Brick mills, terraced homes, art-deco towers and glass office blocks.
    function factory(x,y,w) {
      oval(x+2,y,w/2+4,5,shadow);
      for(let i of [-8,4]) {
        const top=y-(i<0?48:38);
        box(x+i-3,top,7,y-top,ink);box(x+i-2,top,5,y-top,'#923f2d');
        box(x+i-2,top,2,y-top,'#df7640');
        box(x+i-4,top-2,9,4,ink);box(x+i-4,top-2,9,2,slate[2]);
        for(let j=0;j<2;j++) box(x+i-2,top+5+j*8,5,3,cream);
        if (has('steam',3)) {smoke(x+i,top-4);smoke(x+i+4,top-9);}
      }
      const left=x-w/2;
      box(left,y-18,w,19,ink);box(left+1,y-17,w-2,16,'#a94e34');
      for(let i=0;i<w-10;i+=11) {
        poly('#a94e34',left+i,y-17,left+i+10,y-25,left+i+10,y-17);
        line(left+i,y-18,left+i+10,y-26,ink,2);line(left+i,y-19,left+i+10,y-27,pearl);
        box(left+i+3,y-15,6,10,ink);
        for(let a=0;a<2;a++) for(let b=0;b<3;b++)
          box(left+i+4+2*a,y-14+3*b,1,2,b===2?gold:'#91b6c1');
      }
      box(left,y-3,w,2,slate[1]);box(x-4,y-10,9,10,ink);
      for(let i=0;i<3;i++) box(x-3,y-9+i*3,7,2,slate[2]);
      lamps.push([left+6,y-8,9]);
    }
    function block(x,y,w,floors,glass=false) {
      const l=x-Math.floor(w/2), h=floors*8+7, t=y-h;
      const light=glass?'#93d7e6':x%2?'#f5d4a4':'#d88556';
      const dark=glass?'#395679':x%2?'#bc8764':'#9e4636';
      const accent=['#a1d3e1','#7dafc5','#398eab','#93c2e8'][x%4];
      const glassShade=['#286cad','#327285','#317383','#485681'][x%4];
      oval(x+2,y,Math.ceil(w*.64),5,shadow);
      box(l-1,t,w+2,h+1,'#162942');box(l,t+1,w,h-2,dark);box(l,t,w-7,h-2,light);
      box(l-1,t-2,w+2,4,steel);box(l-1,t-2,w+2,2,pearl);
      if(glass&&x%2) {
        box(l+3,t-6,w-6,5,steel);box(l+4,t-6,w-9,3,pearl);
        box(l+7,t-9,w-14,4,accent);box(l+7,t-9,w-14,1,pearl);
      } else {
        box(l+3,t-5,8,4,steel);box(l+3,t-5,8,1,pearl);
      }
      if(glass&&floors>4) {
        box(l+5,t-17,1,14,ink);box(l+4,t-18,3,2,'#fa644a');
      }
      for(let j=0;j<floors;j++) {
        const py=t+3+j*8;
        box(l+1,py,w-2,6,glass?'#173656':dark);
        for(let i=2;i<w-4;i+=5) {
          const lit=(x+i+j*3)%7<(glass?1:2);
          const pane=(i+j*2)%17<6?accent:glassShade;
          box(l+i,py,4,5,lit?'#ffbe59':glass?pane:'#334660');
          if(i>=w-9) box(l+i,py,4,5,'#0a173756');
          if(!glass) box(l+i+2,py,1,5,ink);
          box(l+i,py,4,1,lit?cream:glass?cyan:'#95b6cb');
          if(lit&&j%3===1) lamps.push([l+i+2,py+2,5]);
        }
        if(glass) box(l,py+6,w,1,x%2?pearl:accent);
        else box(l+1,py+6,w-3,1,light);
      }
      box(l+w-6,t,6,h,'#21314766');box(l+w-7,t,1,h,steel);
      box(l,y-6,w,6,steel);
      box(x-4,y-7,9,7,ink);box(x-3,y-6,3,6,cyan);box(x+1,y-6,3,6,'#5591ad');
      box(x-6,y-9,13,2,glass?pearl:gold);
      if(floors>4&&x%3) {
        box(l+1,t+2,2,h-10,steel);box(l+1,t+2,1,h-10,pearl);
        box(l+w-7,t+2,1,h-10,pearl);
      }
      if (!glass) {
        box(l-1,t,w+2,1,ink);
        for(let j=0;j<w-2;j+=4) box(l+j,t,2,1,stone);
        for(let j=0;j<3;j++) box(x-6+j*4,y-9,2,3,'#c74533');
      }
    }
    function cityHall(x,y) {
      block(x-17,y,25,4,true);block(x+17,y,25,4,true);
      for(let i=0;i<3;i++) {
        const w=28-i*6;
        box(x-w/2-1,y-44-i*9,w+2,16,steel);
        box(x-w/2,y-43-i*9,w,13,pearl);
        box(x-w/2+4,y-42-i*9,w-8,13,'#d1ab6c');
      }
      box(x-1,y-79,2,19,steel);box(x-2,y-81,4,3,gold);
      for(let i=0;i<3;i++) {
        box(x-9-i*3,y-63+i*9,18+i*6,1,steel);
        box(x-3-i*2,y-61+i*9,2,6,'#955735');box(x+1+i*2,y-61+i*9,2,6,'#955735');
      }
      box(x-16,y-45,32,46,steel);box(x-15,y-44,30,43,ivory);
      for(let i=-12;i<=12;i+=4) box(x+i,y-40,2,38,'#a27246');
      oval(x,y-33,10,10,steel);oval(x,y-33,8,8,cream);
      line(x,y-33,x-4,y-37,ink,2);line(x,y-33,x+4,y-34,ink,2);
      box(x-7,y-15,15,15,steel);box(x-5,y-13,4,12,gold);box(x+2,y-13,4,12,gold);
      box(x-9,y-17,19,2,cream);
      lamps.push([x,y-33,13]);
    }
    function solar(x,y) {
      poly(ink,x-1,y+1,x+3,y-10,x+21,y-10,x+18,y+1);
      for(let j=0;j<2;j++) for(let i=0;i<4;i++) {
        const u=x+3+i*4-j*2, v=y-9+j*4;
        box(u,v,4,4,'#6997bf');box(u,v+1,3,3,'#213f85');
      }
    }
    function turbine(x,y,h) {
      oval(x+4,y,9,3,shadow);
      box(x-2,y-h,5,h,steel);box(x-2,y-h,3,h,pearl);
      const r=Math.floor(h*.57);
      for (const a of [-1.3,.79,2.88]) {
        const u=x+Math.cos(a)*r,v=y-h+Math.sin(a)*r;
        line(x,y-h,u,v,steel,2);
        poly('#fffdf0',x,y-h,u,v,x+(u-x)*.4+Math.sin(a)*4,y-h+(v-y+h)*.4-Math.cos(a)*4);
        line(x,y-h,u,v,pearl);
      }
      oval(x,y-h,3,3,steel);oval(x-1,y-h,2,2,pearl);
    }
    function utility(x,y) {
      box(x-1,y-21,3,22,ink);box(x,y-21,1,18,slate[3]);
      box(x-5,y-21,11,2,steel);box(x-5,y-21,11,1,slate[3]);
      box(x+3,y-19,4,3,ivory);box(x+4,y-17,2,2,gold);
      lamps.push([x+5,y-17,14]);
    }
    function powerGrid(...coords) {
      for(let i=0;i<coords.length;i+=2) {
        const [x,y,u,v]=coords.slice(i,i+4);
        if(u!==undefined) {
          const dx=Math.hypot(u-x,v-y);
          for(let j=0;j<=dx;j++) {
            const t=j/dx;
            dot(x+Math.round(t*(u-x)),y-20+Math.round(t*(v-y)+6*Math.sin(t*Math.PI)),ink);
          }
        }
        utility(x,y);
      }
    }
    function car(x,y,color) {
      oval(x+1,y,11,2,shadow);box(x-9,y-6,19,6,ink);box(x-8,y-6,17,4,color);
      box(x-5,y-10,11,5,color);box(x-4,y-9,4,3,steel);box(x+1,y-9,4,3,steel);
      box(x+7,y-5,2,2,ivory);
      for(let i of [-5,5]) {oval(x+i,y-1,2,2,ink);dot(x+i,y-1,slate[4]);}
    }
    function tracks() {
      // The southern crossing becomes the rail link from the bazaar to the harbor.
      for(let i=193;i<=295;i+=4) box(i,204,2,10,wood);
      for(const y of [205,211]) {box(193,y,103,2,ink);box(193,y,103,1,slate[4]);}
      if(era<5&&has('steam',3)) {
        for(let i of [209,236]) {
          box(i,197,26,14,ink);box(i+1,198,24,10,era===3?'#9a3729':'#12858c');
          box(i+1,196,24,2,slate[2]);
          for(let j=2;j<23;j+=5) box(i+j,200,4,4,ivory);
          for(let j of [4,20]) oval(i+j,211,2,2,ink);
        }
        box(261,192,13,19,ink);box(261,192,13,2,slate[2]);
        box(264,195,7,5,gold);box(267,195,1,5,ink);
        box(273,201,16,9,ink);box(273,201,16,2,slate[3]);box(281,193,5,11,ink);
        box(280,192,7,2,slate[1]);smoke(282,190);
        box(260,209,32,2,'#ca352c');
        for(let j=264;j<290;j+=7) {oval(j,210,3,3,ink);oval(j,210,2,2,slate[2]);}
      } else {
        poly(steel,211,211,211,198,269,198,291,207,291,212);
        poly(pearl,211,208,211,197,269,197,290,206,290,209);
        box(211,198,57,2,'#4dcddf');box(211,206,74,2,'#cf5238');
        for(let i=213;i<265;i+=6) box(i,201,5,3,steel);
        for(let i of [228,249]) box(i,197,2,12,steel);
        poly('#182945',266,200,274,200,285,205,270,205);
      }
    }
    function steamship(x,y) {
      oval(x,y+1,32,6,'#18587c');box(x-29,y+3,55,2,'#a8dfd6');
      poly(ink,x-31,y-10,x+30,y-10,x+22,y+1,x-23,y+1);
      poly('#c85837',x-28,y-5,x+26,y-5,x+23,y,x-23,y);
      box(x-31,y-10,61,2,pearl);
      box(x-21,y-25,12,15,ink);box(x-20,y-24,10,14,pearl);
      box(x-21,y-26,13,2,'#dd5c34');box(x-19,y-22,8,3,steel);
      if(era<5) {
        box(x-9,y-20,27,10,pearl);
        for(let j=-8;j<18;j+=5) box(x+j,y-18,3,4,steel);
        for(let j of [-6,7]) {
          box(x+j,y-33,7,13,ink);box(x+j+1,y-31,5,10,'#b43a31');
          box(x+j+1,y-28,5,3,ivory); smoke(x+j+3,y-35);
        }
        oval(x,y-8,8,8,ink);oval(x,y-8,6,6,plank);
        for(let j=0;j<8;j++) line(x,y-8,x+Math.cos(j*.79)*6,y-8+Math.sin(j*.79)*6,wood);
      } else {
        for(let j=0;j<2;j++) for(let i=0;i<3;i++) {
          const u=x-8+i*10,v=y-16-j*6;
          box(u,v,10,6,ink);box(u,v,9,5,['#cb5532','#438e9c','#e8ad39'][(i+j)%3]);
          for(let k=1;k<8;k+=3) box(u+k,v,1,5,'#ffffff59');
        }
      }
    }
    function dish(x,y) {
      oval(x,y,15,3,shadow);
      box(x-8,y-3,17,4,steel);box(x-6,y-8,12,6,slate[3]);box(x-3,y-15,6,10,steel);
      poly(steel,x-12,y-28,x+15,y-14,x+5,y-8,x-6,y-9,x-11,y-14);
      poly('#b0d2dc',x-12,y-28,x+13,y-14,x+4,y-10,x-6,y-11,x-10,y-15);
      line(x-12,y-28,x+13,y-14,pearl,2);
      line(x-11,y-28,x+7,y-31,steel);line(x+13,y-14,x+7,y-31,steel);
      line(x+1,y-20,x+7,y-31,steel);oval(x+7,y-31,2,2,pearl);
    }
    function spaceport() {
      // Launch complex between the civic square and the quarry.
      const x=376,y=138;
      const red='#cf4633', navy='#182e49';
      oval(x,y,40,12,shadow);oval(x,y-2,39,12,steel);oval(x,y-4,37,11,'#9db7bb');
      oval(x,y-4,27,8,pearl);oval(x,y-4,24,7,steel);
      for(let i=0;i<16;i++) box(x+Math.cos(i*.3927)*32,y-5+Math.sin(i*.3927)*8,3,2,cyan);
      // Gantry and service arms.
      box(x+17,y-87,13,81,navy);
      for(let i=0;i<7;i++) {
        const v=y-86+i*11;
        box(x+19,v,9,9,'#45677a');
        line(x+19,v,x+27,v+8,'#ef6944',2);line(x+19,v+8,x+27,v,'#cf442e',2);
        box(x+17,v+10,13,1,pearl);
      }
      for(let j of [25,55,77]) {
        box(x+5,y-j,24,5,navy);box(x+4,y-j,26,2,'#e45932');
        box(x+17,y-j-1,12,2,pearl);
      }
      box(x+16,y-90,15,5,pearl);box(x+23,y-105,1,15,steel);box(x+22,y-106,3,3,red);
      lamps.push([x+23,y-105,9]);
      // Twin side boosters and payload fairing.
      for(const dx of [-11,11]) {
        const u=x+dx;
        poly(navy,u-5,y-6,u-5,y-48,u,y-60,u+5,y-48,u+5,y-6);
        poly('#c5d9e2',u-4,y-10,u-4,y-48,u,y-58,u+4,y-48,u+4,y-10);
        box(u-3,y-48,3,36,pearl);box(u-4,y-44,8,5,red);box(u-4,y-18,8,4,red);
        box(u-4,y-10,8,4,steel);box(u-5,y-6,10,2,navy);
      }
      box(x-8,y-80,17,72,navy);box(x-7,y-81,15,70,'#a5c7d3');
      box(x-6,y-81,10,69,'#fcfcf2');box(x-7,y-82,2,69,'#d0e2e0');
      for(const j of [72,49,24]) {
        box(x-7,y-j,15,4,navy);box(x-7,y-j,15,1,steel);
      }
      poly(navy,x-9,y-77,x-8,y-87,x-4,y-96,x,y-101,x+5,y-95,x+9,y-86,x+9,y-77);
      poly('#fffdf2',x-8,y-78,x-7,y-87,x-3,y-95,x,y-99,x+4,y-94,x+8,y-85,x+8,y-78);
      poly('#c2dde4',x+1,y-97,x+7,y-86,x+8,y-78,x+4,y-78);
      box(x-7,y-78,15,3,red);
      oval(x,y-59,5,5,steel);oval(x,y-59,4,4,'#3097c1');box(x-2,y-61,3,2,pearl);
      box(x-4,y-40,9,8,'#e25433');box(x-2,y-38,5,4,gold);
      box(x-8,y-12,17,6,steel);box(x-7,y-10,15,4,navy);
      box(x-21,y-5,43,4,navy);box(x-20,y-5,41,1,gold);
      box(x-25,y-1,52,4,steel);
      for(let i=0;i<9;i++) box(x-23+i*6,y,3,2,gold);
    }

    // Grassland, small patches of meadow flowers, and thickets.
    box(0,0,W,H,grass[0]);
    for (let i=0;i<1200;i++) oval(int(0,W),int(0,H),int(4,21),int(2,8),pick([grass[1],grass[2],grass[0]]));
    for(let i=0;i<6400;i++) {
      const x=int(0,W),y=int(0,H);
      box(x,y,int(1,4),1,pick(grass));
      if (i%5===0) {
        line(x,y,x-1,y-2,grass[3]);
        box(x+2,y-1,1,2,grass[3]);
        if (i%25===0) dot(x+1,y-2,pick([gold,'#fff3d5','#fff3d5','#ef9251']));
      }
    }

    function road(r, ...pts) {
      r=Math.max(3,r-Math.max(0,4-tier));
      for(let j=0;j<3;j++) {
        for(let i=0;i<pts.length-2;i+=2) {
          const [x,y,u,v]=pts.slice(i,i+4);
          const n=Math.ceil(Math.hypot(u-x,v-y));
          for(let a=0;a<n;a+=2) {
            const xx=x+(u-x)*a/n,yy=y+(v-y)*a/n;
            const rr=r+int(-1,1)*(era>=4?0:1)-j+(era>=4?1:0);
            oval(xx,yy,rr,rr*.66,earth[j+1]);
            if (era>=4) continue;
            for(let t=0;t<4;t++) box(xx+int(-rr,rr),yy+int(-r,r)*.66,int(1,3),1,pick(earth));
          }
        }
      }
    }
    road(10,-10,129,38,128,108,114,147,134,213,133,310,163,355,147,400,115,465,97,570,106);
    road(7,50,-10,67,39,105,57,108,114,127,166,165,221,164,251,105,284,68,340);
    road(7,175,38,157,61,149,105,127,166,88,207,54,228,-10,224);
    road(9,45,335,54,282,102,250,160,220,223,208,275,208,305,164,304,100,284,63,328,2);
    road(6,293,54,354,76,368,93,355,147,370,203,427,235,469,249,505,217,564,192);
    road(7,468,94,458,124,471,164,446,191,427,235,386,233,358,252,312,238,278,206);
    road(5,150,222,193,253,239,267,259,330);
    road(5,335,148,422,154,471,164,505,217);
    road(5,264,206,239,153,238,117,282,87);
    road(6,162,227,172,193,195,174,221,175);
    road(6,94,107,53,76,27,14);
    road(5,358,250,369,287,410,303);

    if(era>=4) {
      function lane(...pts) {
        for(let i=0;i<pts.length-2;i+=2) {
          const [x,y,u,v]=pts.slice(i,i+4);
          const d=Math.hypot(u-x,v-y);
          for(let j=0;j<d-3;j+=8) line(x+(u-x)*j/d,y+(v-y)*j/d,x+(u-x)*(j+3)/d,y+(v-y)*(j+3)/d,ivory);
        }
      }
      lane(-10,129,38,128,108,114,147,134,213,133,310,163,355,147,400,115,465,97,570,106);
      lane(45,335,54,282,102,250,160,220,223,208,275,208,305,164,304,100,284,63);
      lane(468,94,458,124,471,164,446,191,427,235,386,233,358,252,312,238,278,206);
      lane(293,54,354,76,368,93,355,147,370,203,427,235,469,249,505,217,564,192);
    }
    for (const [x,y,w,h] of [[164,222,43,25],[310,163,42,26],[450,249,54,22],[470,94,36,17],[282,56,29,16]]) {
      oval(x,y,w,h,earth[2]);
      oval(x,y,w-2,h-1,era>=4?'#adb7b6':earth[3]);
      for(let i=0;i<230;i++) {
        const u=int(-w,w),v=int(-h,h);
        if(u*u/(w*w)+v*v/(h*h)<1) box(x+u,y+v,int(1,4),1,pick(earth.slice(1)));
      }
    }
    function curve(nodes,y) {
      for(let i=2;i<nodes.length;i+=2) if(y<=nodes[i]) {
        const t=(y-nodes[i-2])/(nodes[i]-nodes[i-2]);
        return nodes[i+1]*t+nodes[i-1]*(1-t);
      }
      return nodes[nodes.length-1];
    }
    const bend=[0,202,31,185,48,185,67,206,80,218,93,222,117,209,135,213,153,228,170,243,180,249,197,244,217,244,228,251,249,282,272,317,289,330,320,327];
    const east=[0,16,60,13,110,11,164,14,209,16,227,20,243,21,258,26,273,34,279,43,310,51,320,47];
    const left=[],right=[];
    for(let y=0;y<H;y++) {
      const x=curve(bend,y)+Math.sin(y*.15)*2+
        (capital?0:Math.sin((y-133)*Math.PI/75)*Math.sin((y+biome.length*21)/45)*10);
      left[y]=Math.round(x-curve(east,y)-Math.cos(y*.35)*1.5+int(-1,1));
      right[y]=Math.round(x+curve(east,y)+Math.sin(y*.27)*1.5+int(-1,1));
      if (y>277) right[y]=Math.round(curve([277,365,284,397,287,429],y)+int(-1,1));
    }
    // The river empties into a broad bay at the southeast tip.
    const seaEdge = y => Math.round(curve([0,620,192,560,210,545,233,529,254,514,268,495,278,466,283,432,287,421],y))+int(-1,1);
    function water(y,l,r) {
      box(l-4,y,r-l+9,1,grass[3]);
      box(l-3,y,r-l+7,1,pick(['#89562e','#765033','#b17b43']));
      box(l-2,y,r-l+5,1,'#4e4534');
      box(l-1,y,r-l+3,1,'#8ee0c6');
      box(l,y,r-l+1,1,'#39afaa');
      box(l+2,y,r-l-3,1,'#238fa4');
      box(l+5,y,r-l-9,1,'#207fa1');
      box(l+9,y,r-l-17,1,'#1b7198');
      for(let i=0;i<(Math.min(W,r)-l)/5;i++) {
        const px=int(l+1,r-3);
        box(px,y,Math.min(r-px,int(2,8)),1,pick(['#177593','#2187a0','#53b9bf','#268aab','#186990']));
        if(rand()<.1) box(px,y,int(1,3),1,'#c0f3d9');
      }
      if (rand()<.5) box(l,y,int(1,3),1,'#e4f0cc');
      if (rand()<.5) box(r-1,y,int(1,3),1,'#e4f0cc');
    }
    for(let y=0;y<H;y++) {
      const edge=seaEdge(y);
      if(y>286 || edge-right[y]<7) water(y,left[y],585);
      else {
        water(y,left[y],right[y]);
        if(edge<565) water(y,edge,585);
      }
    }
    function bridge(x,y,w) {
      if(era>=1) return newBridge(x,y,w);
      box(x-w,y-6,w*2,22,shadow);
      box(x-w,y-9,w*2,21,wood);
      box(x-w,y+11,w*2,3,ink);
      for(let i=x-w;i<x+w;i+=3) {
        box(i,y-8,2,17,pick(['#c98b4b','#bd8547','#d69e56']));
        box(i+1,y-7,1,14,pick(['#e7b768','#ba7d40']));
      }
      for(const j of [-11,6]) {
        box(x-w-1,y+j,w*2+3,3,wood);
        box(x-w-1,y+j,w*2+3,1,'#efb364');
        for(let k=-w;k<=w;k+=8) {
          box(x+k-1,y+j-2,4,7,ink);
          box(x+k-1,y+j-1,2,5,plank);
          box(x+k-1,y+j-2,3,2,ivory);
        }
      }
    }
    bridge(213,133,24);
    bridge(245,208,24);
    function rock(x,y,r) {
      oval(x+1,y,r+1,r*.37,shadow);
      const pts = [x-r,y-1,x-r+1,y-r*.55,x-r*.4,y-r,x+r*.4,y-r*1.2,x+r,y-r*.55,x+r,y,x+r*.4,y+1];
      poly(slate[0],...pts);
      poly(slate[2],x-r+1,y-2,x-r+2,y-r*.55,x-r*.4,y-r,x+r*.4,y-r*1.2,x+r-1,y-r*.6,x+r*.3,y,x-r*.5,y-1);
      poly(slate[4],x-r+1,y-r*.48,x-r*.35,y-r,x+r*.4,y-r*1.2,x+r*.14,y-r*.69);
      poly(slate[1],x+r*.1,y-1,x+r*.4,y-r*1.1,x+r-1,y-r*.6,x+r-1,y);
    }
    function cluster(x,y,r,pal) {
      oval(x,y,r,r*.85,pal[0]);
      oval(x-1,y-1,r-1,r*.73,pal[1]);
      oval(x-1,y-2,r-1,r*.5,pal[2]);
      for(let i=0;i<r*1.5;i++) {
        const a=int(-r+1,r-2),b=int(-r+1,1);
        if(a*a+b*b<r*r) box(x+a,y+b,int(1,3),int(1,2),pal[b+a*.4 < -r*.55 ? 4 : 3]);
      }
    }
    function tree(x,y,r=9,pine=false,fruit=false) {
      oval(x+3,y,r+2,r*.46,shadow);
      box(x-2,y-r,5,r+1,ink);
      box(x-1,y-r,2,r,plank);
      if (pine) {
        for(let a=0;a<3;a++) {
          const cy=y-4-a*r*.68,w=r-a*r*.2;
          poly(fir[0],x-w-1,cy,x,cy-w*1.7-2,x+w+1,cy,x+1,cy+3);
          poly(fir[2],x-w,cy-1,x,cy-w*1.7,x+w-1,cy-1,x+2,cy+2);
          poly(fir[3],x-w,cy-1,x,cy-w*1.7,x-1,cy,x-4,cy+1);
          for(let i=0;i<w;i++) {
            const u=int(-w+1,w-1),v=int(0,Math.round((w-Math.abs(u))*1.4));
            box(x+u,cy-v,2,2,u<0 ? pick([fir[4],fir[3]]) : pick([fir[1],fir[2]]));
          }
        }
      } else {
        const p=leaves;
        cluster(x,y-r-1,r,p);
        cluster(x+r*.6,y-r-3,Math.ceil(r*.6),p);
        cluster(x-r*.53,y-r-3,Math.ceil(r*.62),p);
        cluster(x-1,y-r*1.63,Math.ceil(r*.71),p);
        if (fruit&&!winter) for(const [a,b] of [[-4,-11],[2,-14],[4,-8],[-1,-7],[0,-18]]) {
          box(x+a,y+b,2,2,summer||autumn?'#9c2816':'#e67967'); dot(x+a,y+b,summer||autumn?'#ffaf56':'#ffefde');
        }
      }
    }

    const decor=[];
    function forest(x,y,w,h,n,pine=.6) {
      if(biome==='Forest') {n=Math.ceil(n*1.8);pine=.96;}
      if(biome==='Volcano'||biome==='Coast'||biome==='Plains') n=Math.ceil(n*.3);
      for(let i=0;i<n;i++) {
        const u=int(x,x+w),v=int(y,y+h),r=int(6,12),conifer=rand()<pine;
        if(biome==='Volcano'||biome==='Mountains'&&rand()<.5) {
          decor.push([v,()=>rock(u,v,r)]); continue;
        }
        if(biome==='Coast') {
          decor.push([v,()=>{
            oval(u,v,6,2,shadow);line(u,v,u+3,v-r*2,wood,3);
            line(u,v,u+3,v-r*2,'#c38235');
            for(let a of [-9,-5,3,8]) {
              const cy=v-r*2;
              line(u+3,cy,u+a,cy-4,leaves[1],3);line(u+a,cy-4,u+a*1.5,cy+2,leaves[2],3);
              line(u+3,cy,u+a,cy-4,leaves[4]);
            }
          }]); continue;
        }
        oval(u,v,r+3,r*.55,'#2c583e');
        decor.push([v,()=>tree(u,v,r,conifer)]);
      }
    }
    forest(-4,-2,49,69,29);
    forest(54,-4,119,31,32,.4);
    forest(132,0,30,55,12);
    forest(219,-4,190,31,57,.93);
    forest(212,22,29,23,15,.75);
    forest(322,20,56,45,21,.93);
    forest(231,103,8,12,8);
    forest(358,57,23,29,7,.78);
    forest(383,118,30,26,7);
    forest(530,124,32,26,9);
    forest(530,127,38,65,14);
    forest(0,251,30,78,29);
    forest(-4,273,71,61,28);
    forest(77,309,102,29,23);
    forest(102,148,9,11,5);
    forest(194,153,8,8,4);
    forest(2,74,31,36,7);
    forest(265,283,18,49,9);
    forest(185,295,19,40,11);
    forest(310,214,18,12,4);
    for(let y=6;y<305;y+=int(3,9)) {
      const x=rand()<.5 ? left[y]-5 : right[y]+6;
      if (Math.abs(y-133)<18 || Math.abs(y-208)<14 || y>278 && x>320) continue;
      if(rand()<.6) rock(x,y,int(2,5));
      else decor.push([y,()=>cluster(x,y,4,fir)]);
    }
    // Stepped cliffs and quarry.
    for(let j=0;j<3;j++) {
      for(let x=392+j*11;x<585;x+=int(9,21)) {
        const y=Math.round(j*19+(x-465)*.07)+int(2,10),w=int(13,26),h=int(24,57);
        poly(slate[0],x-w,y-9,x-w+4,y-h,x+3,y-h-7,x+w,y-h+12,x+w,y-4,x+2,y+4);
        poly(slate[2],x-w+1,y-8,x-w+4,y-h,x+3,y-h-7,x+w-4,y-h+12,x+w-3,y-4,x+1,y+2);
        poly(slate[1],x+1,y+1,x+6,y-h+1,x+w-2,y-h+12,x+w-2,y-4);
        poly(slate[4],x-w+2,y-10,x-w+4,y-h,x+3,y-h-7,x-4,y-h+7);
        for(let i=0;i<w;i++) {
          const dx=int(-w+4,w-3);
          box(x+dx,y-int(12,h-9),int(1,3),int(1,7),dx>3?slate[0]:pick(slate.slice(1,5)));
        }
      }
    }
    for(let i=0;i<29;i++) rock(int(404,565),int(42,58),int(5,11));
    for(let i=0;i<29;i++) rock(int(514,556),int(53,88),int(3,10));
    if(biome==='Volcano') {
      for(const x of [421,539]) {
        for(let i=0;i<61;i++) {
          const px=x+Math.sin(i*.3)*3;
          box(px-2,i,5,1,'#de341f');box(px-1,i,2,1,'#ffad32');
        }
        oval(x,61,10,3,'#ea4825');oval(x,61,6,1,gold);smoke(x,57);
      }
    }
    // Mine entrance and narrow-gauge track.
    oval(474,53,13,15,slate[0]); oval(474,54,10,12,'#191d24');
    for(let i=0;i<11;i++) box(466-i,55+i*2,17,1,wood);
    for(let x of [468,478]) {
      line(x,54,x-10,76,ink,2); line(x,54,x-10,76,slate[4]);
    }
    for(let x of [461,484]) {
      box(x,40,5,19,ink);box(x+1,40,3,18,plank);box(x+1,41,1,16,ivory);
    }
    box(459,37,31,6,wood);box(459,37,31,2,'#eba754');
    line(467,39,463,45,plank,2);line(478,39,485,46,plank,2);
    function fence(x,y,u,v) {
      const n=Math.ceil(Math.hypot(u-x,v-y)/7);
      line(x,y-3,u,v-3,wood,2);line(x,y-3,u,v-3,'#e8b969');
      for(let i=0;i<=n;i++) {
        const px=x+(u-x)*i/n,py=y+(v-y)*i/n;
        box(px-1,py-5,3,7,wood);box(px-1,py-4,1,5,plank);
        box(px-1,py-5,2,1,ivory);
      }
    }
    function field(x,y,w,h,golden) {
      if(tier<3&&biome!=='Plains'&&x>0) return;
      const colors=winter ? ['#9d9382','#beb6a2','#ebeada'] : golden ?
        ['#b3762e','#e9a938','#ffda59'] : ['#547633','#95ac35','#c5d645'];
      box(x-1,y-1,w+1,h+2,'#8f5c2d');box(x,y,w,h,'#b68538');
      for(let t=1;t<h;t+=5) {
        box(x,y+t,w,3,colors[0]);
        for(let j=1;j<w;j+=2) {
          box(x+j,y+t-int(0,1),int(1,2),3,colors[1]);
          box(x+j,y+t-int(0,1),int(1,2),1,colors[2]);
        }
      }
      fence(x,y+h,x+w,y+h);
      fence(x+w,y+4,x+w,y+h);
    }
    field(-5,142,54,36,true); field(56,142,34,26,false);
    field(-6,184,55,25,false); field(56,174,34,29,true);
    field(125,282,52,24,true); field(197,262,32,17,false);
    fence(28,105,82,105);fence(28,104,28,61);
    fence(102,101,120,101);
    for(let j=0;j<3;j++)
      for(let i=0;i<4;i++) {
        const px=42+18*i+j*3,py=53+j*18;
        decor.push([py,()=>tree(px,py,7,false,true)]);
      }

    function roof(x,y,w,h,blue=false) {
      const colors=blue==='thatch' ? ['#523229','#864123','#ab612b','#cf8633','#f5b549'] :
        blue==='green' ? ['#182d38','#21524d','#23685a','#458668','#7fa565'] :
        blue ? ['#182638','#29435a','#396084','#5486a1','#93bfd2'] :
        ['#522923','#8f3622','#bd4826','#de672a','#ff9950'];
      // Overlapping courses of tiled shingles.
      poly(colors[0],x-1,y-h-1,x+w+1,y-h-1,x+w+h*.69+2,y+2,x+h*.69-1,y+2);
      for(let a=0;a<h;a++) {
        const px=x+Math.round(a*.69), py=y-h+a;
        box(px,py,w+1,1,colors[a%4===3?1:2]);
        if(a%4!==3) {
          for(let i=1+(Math.floor(a/4)%2)*2;i<w;i+=4) {
            box(px+i,py,Math.min(3,w-i),1,pick(a%4===0?[colors[3],colors[3],colors[4]]:[colors[2],colors[3]]));
          }
        }
      }
      box(x-1,y-h,w+3,2,colors[1]); box(x-1,y-h,w+3,1,colors[4]);
      if (winter) {
        box(x-1,y-h-1,w+3,2,'#eef6ea');
        for(let i=1;i<=w-2;i++) box(x+i,y-h+1,1,(i*i)%3+1,'#ccded8');
        for(let i=2;i<w-4;i+=6) box(x+i+h*.69,y-2,4,1,'#dcebe4');
      }
    }
    function windowPane(x,y,highlight) {
      box(x-1,y-1,7,8,wood);
      box(x,y,5,6,ink); box(x,y,2,4,highlight?gold:'#55817c');
      box(x+3,y,1,4,highlight?ivory:'#82aba4');
      box(x-1,y+6,7,1,'#e2a65e');
      if (highlight) {
        const t=ctx.getTransform();
        lamps.push([Math.round(t.a*(x+2)+t.e),y+2+t.f,8]);
      }
    }
    function smoke(x,y) {
      for(let i=0;i<7;i++) {
        const u=x+i*1.24+Math.sin(i*1.2)*1.5;
        oval(u,y-i*2.6,1.3+i*.42,1+i*.14,'rgba(255,249,222,'+(.54-i*.06)+')');
      }
    }
    function house(x,y,w=18,h=13,blue=false,chimney=false) {
      blue=({Coast:true,Mountains:true,Forest:'green',Plains:'thatch'})[biome]??blue;
      const r=Math.round(h*.77)+2, hw=Math.round(r*.69);
      const e=y-h, f=x-hw, u=x+hw;
      oval(x+w/2+2,y-1,w/2+hw+4,5,shadow);
      box(f-1,e,2*hw+w+2,h+1,ink);
      box(u,e+2,w,h-4,blue==='thatch' ? '#914627' : blue==='green' ? '#977450':'#b57b4c');
      box(f,e,hw*2,h-2,blue==='thatch' ? '#e5ae66' : '#f1cb87');
      poly('#f7d99b',f,e,x,e-r,u,e);
      box(x,e-r,1,r+1,wood);
      for(let i=f;i<=u;i+=hw) box(i,e-1,2,h,wood);
      box(f,e+1,hw*2+w,2,wood);
      box(f,y-3,hw*2+w,2,wood);
      box(u+w-2,e+1,2,h-1,wood);
      for(let i=u+4;i<u+w-6;i+=9) windowPane(i,y-10,rand()<.72);
      if(h>21) {
        box(f,e+12,hw*2+w,2,wood);
        windowPane(x-7,e+4,true);windowPane(x+3,e+4,false);
        for(let i=u+4;i<u+w-6;i+=9) windowPane(i,e+4,true);
      }
      box(x-4,y-10,9,11,ink);box(x-3,y-9,6,9,wood);box(x-3,y-8,2,8,plank);
      dot(x+1,y-5,ivory); box(x-4,y,9,2,slate[3]);
      if (w>=16) {
        box(u+2,y-3,11,3,wood);box(u+2,y-3,11,1,plank);box(u+3,y-5,9,2,'#477230');
        for (let i=0;i<3;i++) dot(u+4+i*3,y-5-i%2,blue ? '#ffa841' : '#fff7ce');
      }
      if (w>=18) {
        box(x-8,y-8,2,7,wood);
        box(x-8,y-7,2,2,gold);
        dot(x-8,y-7,ivory);
      }
      line(x-1,e-4,f,e+1,wood);line(x+1,e-4,u,e+1,wood);box(x-2,e-5,5,5,wood);box(x-1,e-4,3,3,'#eca64c');
      line(f-3,e+2,x,e-r-1,ink,3);line(f-2,e+1,x,e-r,blue==='green'?'#6c9d72':blue===true?'#729bb2':'#e67335',2);
      roof(x,e,w+3,r,blue);
      line(x,e-r,u,e,wood,2);
      line(x-1,e-r-1,u-1,e,blue==='green'?'#bbbf76':blue===true?'#abc9cb':'#ffbe69');
      if (chimney) {
        const cx=x+w-5,cy=e-r-5;
        box(cx,cy,6,11,ink);box(cx+1,cy,4,10,slate[3]);box(cx+1,cy+4,2,1,slate[4]);
        box(cx-1,cy-1,8,3,wood);box(cx-1,cy-1,8,1,ivory);
        smoke(cx+3,cy-3);
      }
    }
    function homes(...coords) {
      for (const [x,y,w,h,color,chimney,mirror] of coords) {
        const district=[122,459,149,389,330,111,290,160,401,66,388,37,431,306,490,103,254,496,207,271,510,429,229];
        if(!capital&&district.indexOf(x)>=[0,3,6,10,14,18,23][tier]) continue;
        decor.push([y,()=>{
          const cx=x+Math.round(w/2);
          if(era>=6&&(x===389||x===388)) return;
          if(era>=3&&[149,389,207,510].includes(x)&&!(era>=5&&x!==207)) {
            factory(cx,y,34);
          } else if(era>=3&&[388,429,401,459,490,431,254,290,330,496,111,103,149,389,510].includes(x)) {
            const glass=era>=5&&![431,103,111].includes(x);
            const floors=glass ? ({388:8,429:6,401:4,389:6,459:5,149:6,510:5}[x]||3) :
              era===4&&[388,149,429].includes(x) ? 5 : 2;
            block(cx,y,w+8,floors,glass);
          } else if (mirror) {
            ctx.save();
            ctx.translate(x*2+w,y);
            ctx.scale(-1,1);
            house(x,0,w,h,color,chimney);
            ctx.restore();
          } else house(x,y,w,h,color,chimney);
        }]);
      }
    }
    homes([122,82,19,15,false,true],[37,118,14,13,'thatch',false,true],[160,120,15,13,true],
      [149,160,21,17,'thatch',true,true],[111,190,16,13,false,false,true],[66,269,16,13,true,true],
      [103,293,12,12,'green'],[207,316,17,14,false,true,true],[229,297,14,13],
      [389,101,19,15,'thatch',true,true],[431,139,16,13,true],[496,132,15,11,false,false,true],
      [388,181,18,15,false,true,true],[429,183,13,12,'thatch'],[401,209,14,12,true],
      [459,220,19,16,false,true],[490,199,17,14,'green',false,true],[510,177,13,12,true],
      [290,230,12,12,false,false,true],[330,237,16,14,false,true],
      [254,130,13,11,true],[271,28,15,12,'green',false,true],
      [306,38,12,12,'thatch',true,true]);
    function pennant(x,y,n=10) {
      box(x,y,1,n,wood);dot(x,y-1,ivory);
      poly('#ac3225',x+1,y,x+7,y+1,x+12,y,x+10,y+3,x+12,y+6,x+6,y+5,x+1,y+6);
      box(x+1,y,5,3,'#ef5734');box(x+3,y+1,2,2,ivory);
    }
    function tower(x,y,w,h) {
      const t=y-h,l=x-w,r=x+w;
      box(l,t,2*w+1,h,ink);box(l+1,t,2*w-1,h-2,'#ce9c63');
      box(l+1,t,w+2,h-2,'#f6d899');
      for(let i=0;i<h;i+=4) {
        box(l+int(1,w-3),t+i,3,1,'#e2b67a');box(x+int(2,w-3),t+i+1,2,1,'#b47d51');
      }
      box(l-1,t+11,w*2+3,3,wood);box(l-1,t+11,w*2+3,1,ivory);
      box(x-3,t+2,7,8,ink);box(x-2,t+3,5,6,'#966030');
      box(x-1,t+4,2,4,gold);box(x-2,t+7,4,1,gold);lamps.push([x,t+6,11]);
      for(let i=16;i<h-5;i+=9) box(x-1,t+i,3,5,ink);
      poly('#192b39',l-4,t+1,x,t-w*2.4,r+5,t+1);
      poly('#21456b',l-2,t,x,t-w*2.2,r+3,t);
      poly('#497e9d',l-2,t,x,t-w*2.2,x-2,t);
      for (let i=1;i<=4;i++) {
        const u=Math.round(i*2.5),v=Math.round(t-w*2.15+i*5);
        box(x-u,v,u,1,'#395f86');box(x,v,u,1,'#19344b');
      }
      line(l-2,t-1,x,t-w*2.2,'#a4cbd1');line(x,t-w*2.2,x-2,t,'#789fb3');
      box(l-4,t,w*2+9,2,wood);box(l-3,t,w*2+7,1,'#eaad65');
      pennant(x,t-w*2.3-9,12);
    }
    // Town hall, with a red tiled nave, blue watchtower and steps.
    decor.push([135,()=>{
      if(tier<3) {
        house(300,129,18,12,false,true);
        if(tier===2) tower(337,128,7,22);
        return;
      }
      if(era===1) return temple(311,132);
      if(era===2||era===3) return keep(311,132);
      if(era>=4) return cityHall(311,132);
      box(281,125,64,10,slate[1]);box(283,129,61,2,slate[4]);box(289,133,43,3,slate[3]);
      tower(333,127,11,42);
      house(295,130,21,23,false,true);
      box(286,130,19,2,ivory);box(284,132,23,2,slate[3]);box(282,134,27,2,slate[4]);
      for(const x of [282,308]) {
        box(x,110,5,13,'#9e3224');box(x+1,110,3,11,'#d94424');box(x+1,114,3,3,gold);
      }
    }]);
    if(tier>=3) decor.push([195,()=>{
      oval(315,191,15,6,slate[1]);oval(315,189,15,5,slate[4]);oval(315,189,12,4,'#247d93');
      oval(315,190,10,2,'#5cbfbb');box(313,181,5,10,slate[2]);box(313,181,2,10,ivory);
      oval(315,181,7,3,slate[3]);oval(315,180,7,2,ivory);oval(315,180,5,1,'#499dae');
      line(315,180,315,174,'#bee8df',2);line(311,175,313,173,'#ecf6da');line(317,173,320,175,'#ecf6da');
    }]);
    // Windmill overlooking the fields.
    if(tier>=3||biome==='Plains') decor.push([245,()=>{
      if(has('clean',5)) return turbine(31,240,52);
      const x=30,y=240;
      oval(x+6,y,19,4,shadow);
      poly(wood,x-13,y,x-7,y-30,x+8,y-30,x+14,y);
      poly('#ffe8a9',x-11,y-1,x-6,y-30,x+6,y-30,x+8,y-1);
      poly('#c0864b',x+4,y-1,x+2,y-30,x+6,y-30,x+12,y-1);
      box(x-4,y-11,9,11,ink);box(x-3,y-9,7,9,wood);box(x-3,y-8,2,8,plank);
      box(x-4,y-21,5,7,wood);box(x-3,y-20,2,5,gold);box(x+4,y-7,5,1,'#e4b976');box(x-9,y-13,3,1,'#e4b976');box(x-12,y-2,24,2,wood);
      poly(wood,x-12,y-27,x,y-42,x+13,y-27);
      poly('#d75328',x-10,y-28,x,y-40,x+10,y-28);
      line(x-9,y-28,x,y-40,'#ffb050',2);
      for (const [a,b] of [[-14,-19],[19,-14],[14,19],[-19,14]]) {
        const u=x+a,v=y-26+b;
        poly('#fff0bc',u,v,u+b*.23,v-a*.23,x+a*.32+b*.23,y-26+b*.32-a*.23,x+a*.32,y-26+b*.32);
        line(x,y-26,u,v,wood,2);
        for(let j=.4;j<1;j+=.22) line(x+a*j,y-26+b*j,x+a*j+b*.23,y-26+b*j-a*.23,'#cc9755');
      }
      oval(x,y-26,3,3,wood);oval(x,y-26,2,2,gold);
    }]);
    function stall(x,y,color,shade) {
      oval(x+1,y,14,4,shadow);
      for(let t of [-10,9]) { box(x+t,y-17,3,17,wood); box(x+t,y-17,1,17,plank); }
      box(x-11,y-5,23,6,wood);box(x-10,y-4,21,4,plank);for(let i=-10;i<=10;i+=3) box(x+i,y-4,1,4,wood);box(x-11,y-5,23,1,ivory);
      for(let i=-9;i<=9;i+=3) {
        box(x+i,y-7,3,2,pick(['#92ae37','#dd4221','#ffd043']));dot(x+i,y-7,'#ffd168');
      }
      for(let i=0;i<6;i++) {
        const xx=x-12+i*4;
        poly(i%2?'#fff2c0':color, xx+3,y-20,xx+7,y-20,xx+4,y-12,xx,y-12);
        box(xx,y-12,4,2,i%2?'#e9b473':shade);
        box(xx+1,y-10,2,1,i%2?'#e9b473':shade);
      }
      box(x-10,y-21,25,1,wood);
    }
    for(const [x,y,c,s] of [[150,198,'#f35430','#a63622'],[181,201,'#f4b12c','#b76225'],
      [208,243,'#339988','#1e635d'],[100,232,'#4594b7','#285373'],
      [142,270,'#f8b534','#b76225'],[174,268,'#ef4d31','#a63622']]) {
      if([150,181,208,100,142,174].indexOf(x)<tier) decor.push([y,()=>stall(x,y,c,s)]);
    }
    function timber(x,y) {
      for(let i=0;i<3;i++) {
        for(let j=0;j<3-i;j++) {
          const xx=x+i*3+j*6,yy=y-i*4;
          box(xx,yy-2,13,5,wood); box(xx+4,yy-2,9,1,'#d58a4b');
          oval(xx+1,yy,3,2,wood);oval(xx,yy,2,2,'#e8a257');dot(xx,yy,'#8e4d2f');
        }
      }
    }
    function crate(x,y) {
      box(x,y-8,10,9,wood);box(x+1,y-7,8,6,'#be7739');
      line(x+1,y-1,x+7,y-7,wood);box(x+1,y-7,8,1,'#eca452');
      box(x+1,y-7,1,6,'#eca452');
    }
    timber(247,45); timber(249,99); timber(333,45);
    crate(420,77);crate(432,76);crate(428,70);
    crate(211,249);crate(132,162);
    function pier(x,y,w,h) {
      box(x+1,y,w+2,h+3,'#16536b');box(x-1,y-2,w+2,h+2,wood);
      for(let j=0;j<h;j+=3) {
        box(x,y+j,w,2,pick(['#c18043','#e6a95d','#d79750']));
        box(x+1,y+j,int(3,w-3),1,'#ffc872');
      }
      for(let j=0;j<=h;j+=12) for(let i of [0,w-2]) {
        box(x+i-1,y+j-4,4,7,ink);box(x+i-1,y+j-4,2,6,plank);box(x+i-1,y+j-4,3,2,ivory);
      }
    }
    pier(385,275,13,36);
    if(tier>=2||biome==='Coast') pier(449,270,13,36);
    if(tier>=4||biome==='Coast') pier(494,259,13,24);
    crate(389,269);crate(397,274);crate(388,276);
    crate(446,275);crate(453,269);
    function boat(x,y,r) {
      oval(x,y+2,r+2,r*.24,'#125776');box(x-r-2,y+3,r*2+5,1,'#7bd1c4');
      poly(ink,x-r,y-r*.5,x+r,y-r*.5,x+r*.68,y,x-r*.51,y);
      poly('#9e582e',x-r+2,y-r*.47,x+r-1,y-r*.47,x+r*.62,y-1,x-r*.49,y-1);
      box(x-r,y-r*.5,r*2+1,2,wood);box(x-r,y-r*.5,r*2+1,1,'#ffbb6a');
      box(x,y-r*2,2,r*1.55,wood);
      poly('#e3ac67',x+2,y-r*1.93,x+r*.84,y-r*.62,x+2,y-r*.62);
      poly('#ffefb9',x+2,y-r*1.93,x+r*.7,y-r*.68,x+2,y-r*.68);
      poly('#ffdf9d',x-1,y-r*1.72,x-r*.65,y-r*.7,x-1,y-r*.78);
      if(r>13) pennant(x,y-r*2-6,10);
    }
    if(era>=5||has('steam',3)) steamship(525,305);
    else boat(534,300,19);
    if(tier>=2||biome==='Coast') boat(420,309,11);
    if(tier>=4||biome==='Coast') boat(365,304,12);
    if(capital) {
      // Additional homes appear on the outskirts of the existing capital.
      const outskirts=[[80,242],[144,42],[380,269],[97,202],[250,307]];
      for(const [x,y] of outskirts.slice(0,Math.max(0,level-1)))
        decor.push([y,()=>era>=4?block(x,y,19,3,true):house(x-7,y,13,12,true)]);
    }
    if(era>=1) {
      decor.push([38,()=>arches(0,38,8,17)],[296,()=>arches(271,296,5,23)]);
    }
    if(era>=2) {
      decor.push([266,()=>{wall(34,266,57,11);tower(27,266,7,19);}]);
      decor.push([60,()=>{wall(407,60,49,12);tower(415,60,8,22);}]);
      decor.push([118,()=>wall(499,118,58,11)]);
    }
    if(has('rail',3)) decor.push([212,tracks]);
    if(era>=3) decor.push([128,()=>utility(185,128)]);
    if(has('grid',4)) {
      decor.push([126,()=>powerGrid(3,121,42,120,82,113)]);
      decor.push([143,()=>powerGrid(251,151,278,154)]);
      decor.push([259,()=>powerGrid(312,239,351,257,382,243)]);
      decor.push([162,()=>powerGrid(449,163,482,163,512,180)]);
    }
    if(era>=4) {
      decor.push([134,()=>car(218,134,'#e64332')],[128,()=>car(20,128,'#45aade')],
        [237,()=>car(388,237,'#ee9642')],[116,()=>car(359,117,pearl)]);
    }
    if(has('clean',5)) {
      decor.push([50,()=>turbine(48,50,30)],[53,()=>turbine(80,53,35)]);
      decor.push([159,()=>{solar(6,158);solar(31,158);solar(6,169);solar(31,169);}]);
      decor.push([288,()=>{solar(124,288);solar(149,288);}]);
    }
    if(era>=5) decor.push([47,()=>dish(442,47)],[277,()=>dish(266,277)]);
    if(has('mill',2)) decor.push([185,()=>{
      house(203,178,12,12,'thatch');
      oval(225,174,11,11,ink);oval(225,174,9,9,'#956133');oval(225,174,8,8,'#417886');
      for(let j=0;j<10;j++) {
        const dx=Math.cos(j*.628),dy=Math.sin(j*.628);
        line(225,174,225+dx*9,174+dy*9,wood,2);
        box(225+dx*10,174+dy*10,2,2,'#f1b369');
      }
      oval(225,174,3,3,ivory);
      box(220,186,12,1,'#bbebeb');
    }]);
    if(era>=6) {
      decor.push([183,spaceport],[78,()=>dish(167,78)]);
    }
    for(const [x,y] of [[115,50],[101,138],[138,266],[72,316],[226,265],[70,83],[341,199],[372,127],[377,175],[297,202],[496,231],[424,224],[376,273],[526,213],[361,235],[483,179],[183,290],[110,258],[194,253]]) {
      decor.push([y,()=>tree(x,y,8)]);
    }
    decor.sort((a,b)=>a[0]-b[0]);
    for (const [,draw] of decor) draw();
    // Hand carts, barrels, flower boxes and intermittent festoon flags.
    function cart(x,y,ore=false) {
      oval(x,y+1,11,2,shadow);
      line(x,y-4,x+15,y-2,wood,2);
      if (ore) {
        rock(x,y-5,5);rock(x-4,y-5,3);
      } else {
        oval(x,y-7,6,4,'#da9436');
        box(x-3,y-10,5,1,gold);
        box(x-4,y-8,3,1,gold);
      }
      box(x-8,y-7,17,6,ink);box(x-7,y-6,15,4,ore ? slate[2] : plank);
      box(x-7,y-6,15,1,ore ? slate[4] : '#f0ab53');
      for(let i of [-5,6]) {
        oval(x+i,y-1,3,3,ink);oval(x+i,y-1,2,2,wood);dot(x+i,y-1,ivory);
      }
    }
    function barrel(x,y) {
      oval(x+2,y,5,2,shadow);
      box(x-4,y-7,9,7,ink);box(x-3,y-8,7,9,wood);
      box(x-2,y-7,4,7,plank);box(x-3,y-5,7,1,slate[1]);box(x-3,y-2,7,1,slate[1]);
      oval(x,y-8,3,1,'#e7a352');box(x-1,y-8,3,1,wood);
    }
    function bunting(x,y,w) {
      for(let k of [x,x+w]) {
        box(k,y,2,15,wood);box(k,y-1,2,2,ivory);dot(k,y-2,gold);
      }
      for(let j=0;j<w;j++) {
        const py=Math.round(y+Math.sin(j*Math.PI/w)*4);
        dot(x+j,py,wood);
        if (j%6===2) {
          const color=pick(['#c23925','#f69429','#2e7a80','#ed4a29','#ffd767']);
          box(x+j-1,py+1,4,2,color);box(x+j,py+3,2,2,color);dot(x+j,py+5,color);
        }
      }
    }
    cart(514,79,true);cart(117,162);
    barrel(383,279);barrel(404,280);barrel(395,284);barrel(468,268);
    barrel(439,186);barrel(355,239);barrel(208,256);barrel(216,257);
    barrel(422,63);barrel(277,96);
    bunting(161,171,35);bunting(99,252,31);
    fence(49,277,69,277);fence(130,279,149,279);
    if(era<3) {
      fence(335,208,348,208);fence(348,208,348,219);
      fence(414,138,414,150);fence(414,150,439,150);
      fence(488,152,514,152);
    }
    pennant(457,274,14);
    function garden(x,y,n) {
      for(let j=0;j<n;j++) {
        const px=x+int(-5,5),py=y+int(-3,3);
        box(px,py,1,2,'#42622e');
        box(px-1,py,2,1,grass[4]);
        box(px,py-1,2,1,pick(['#f6bb49','#ffe9a1','#eb583d','#f06564']));
      }
    }
    if (!winter) {
      for (let [x,y] of [[147,93],[142,113],[276,137],[344,134],[384,103],[417,147],[491,137],
        [128,196],[232,289],[533,110],[415,187],[299,235],[92,261],[490,155],[68,300],[99,78]]) if(era<3||x<264) garden(x,y,7);
    }
    // Construction sites appear as work begins. Completed projects become landmarks.
    const projectsAt = {
      Irrigation: [171,83,()=>{
        for (const [width,color] of [[7,wood],[5,'#34999c'],[2,'#85d4bf']]) {
          line(196,80,155,80,color,width);
          line(155,80,143,92,color,width);
          line(143,92,101,92,color,width);
        }
        for(let i=0;i<5;i++) {
          box(148+i*2,77,2,15,wood);
          box(148+i*2,77,1,15,'#eeab5d');
        }
        oval(186,80,9,9,wood);oval(186,80,7,7,'#28797b');
        for(let i=0;i<8;i++) {
          const a=i*Math.PI/4;
          line(186,80,186+Math.cos(a)*8,80+Math.sin(a)*8,plank,2);
        }
        oval(186,80,2,2,ivory);
      }],
      'Tree nursery': [269,27,()=>{
        fence(256,35,285,35);fence(285,35,285,23);
        for(let j=0;j<2;j++) for(let i=0;i<3;i++) tree(261+i*9,25+j*8,4,true);
      }],
      Stoneworks: [502,65,()=>{
        house(496,63,14,13,true,true);
        for (let j=0;j<2;j++) for (let i=0;i<3;i++) {
          const x=488+i*7+j*2,y=62+j*4;
          box(x,y,7,4,slate[0]);box(x,y,6,3,slate[2]);box(x,y,6,1,slate[4]);
        }
      }],
      Breakwater: [537,241,()=>{
        for(let i=0;i<11;i++) rock(534+i*3,250-i*2,6);
        box(531,234,7,16,slate[0]);box(532,234,5,15,slate[3]);box(532,239,5,4,'#c43826');
        box(530,227,9,8,ink);box(532,228,5,5,gold);box(533,229,2,3,ivory);
        poly('#d24327',529,227,534,222,540,227);
        lamps.push([534,230,18]);
      }],
      Granary: [71,241,()=>{
        ctx.save();ctx.translate(-16,-6);
        oval(87,247,12,4,shadow);box(77,228,20,19,wood);
        for (let i=0;i<6;i++) box(78+i*3,229,2,17,'#d29045');
        box(77,232,20,2,wood);box(77,242,20,2,wood);
        poly(wood,74,229,87,215,101,229);
        poly('#df582b',76,228,87,217,98,228);
        poly('#ff9743',76,228,87,217,84,228);
        box(83,238,8,9,ink);box(84,239,6,8,wood);
        box(85,229,4,4,ink);box(86,230,2,2,gold);
        ctx.restore();
      }],
      Bathhouse: [353,186,()=>{
        house(345,187,15,13,'green',true);
        oval(350,189,12,4,slate[1]);oval(350,187,12,4,ivory);oval(350,187,10,3,'#55b9bc');
        smoke(348,186);smoke(354,187);
      }]
    };
    const baseLampCount=lamps.length;
    return (canvas, {weather,phase,projects={},civ={}}) => {
      canvas.width=W; canvas.height=H;
      ctx=canvas.getContext('2d',{alpha:false});
      ctx.drawImage(base,0,0);
      lamps.length=baseLampCount;
      for(const [name,[x,y,draw]] of Object.entries(capital?projectsAt:{})) {
        seed=x*7919+y;
        if(projects[name]?.level>0||name==='Irrigation'&&has('canals',1)) draw();
        else if(projects[name]?.progress>0) {
          if (name==='Breakwater') {
            for(let i=0;i<6;i++) rock(x-15+i*5,y+2,5);
          }
          fence(x-9,y,x+9,y);
          crate(x-5,y+3);
          box(x+7,y-13,1,10,wood);
          box(x+8,y-13,6,4,gold);
        }
      }
      if (era>=6) {
        // Sixteen gantry indicators mirror the spacecraft assembly counter.
        box(406,52,4,82,'#1b3542');
        for(let i=0;i<16;i++) box(407,129-i*5,2,3,i<(civ.pads||0)?'#62f2bf':'#688797');
        // Runway lights mark the first eight successful flights.
        box(351,142,50,6,steel);box(351,142,50,1,pearl);
        for(let i=0;i<8;i++) box(353+i*6,144,4,2,i<civ.flights?cyan:'#19314c');
      }
      // Subtle shifts in lighting preserve legibility behind the resident sprites.
      const night=phase==='Night', dusk=phase==='Evening';
      if (night) {
        ctx.globalCompositeOperation='multiply';
        box(0,0,W,H,'#284db650');
        ctx.globalCompositeOperation='source-over';
        box(0,0,W,H,'#19366c14');
      }
      else if (dusk) box(0,0,W,H,'#dd6a251c');
      if (night||dusk) {
        ctx.globalCompositeOperation='lighter';
        for (const [x,y,r] of lamps) {
          const light=ctx.createRadialGradient(x,y,0,x,y,r);
          light.addColorStop(0,night ? '#ffb737bb':'#ff984573');
          light.addColorStop(1,'#ff660000');
          box(x-r,y-r,r*2,r*2,light);
        }
        ctx.globalCompositeOperation='source-over';
      }
      seed=3154;
      if (weather==='Cloudy') box(0,0,W,H,'#5262820d');
      if (weather==='Rain'||weather==='Storm') {
        box(0,0,W,H,weather==='Storm'?'#24376618':'#3458740c');
        for (let i=0;i<(weather==='Storm'?600:320);i++) {
          const x=int(0,W),y=int(0,H);
          line(x,y,x-1,y+int(1,4),'#bee9fa51');
        }
      } else if (weather==='Snow') {
        for(let i=0;i<470;i++) box(int(0,W),int(0,H),int(1,2),int(1,2),'#f6fcffad');
      }
      const shade=ctx.createRadialGradient(W/2,H/2,110,W/2,H/2,330);
      shade.addColorStop(0,'#06193500');
      shade.addColorStop(.7,'#0619350f');
      shade.addColorStop(1,'#06193538');
      box(0,0,W,H,shade);
      ctx=null;
    };
  }
})();
