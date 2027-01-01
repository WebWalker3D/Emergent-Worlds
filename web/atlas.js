// The regional map has its own scale. The place names serve as stable simulation
// identifiers, while the observer is free to show the residents' chosen names.
(() => {
  const W=560, H=320;
  const pins=[[48,43],[30,69],[17,31],[65,17],[86,39],[35,13],[67,68]];
  const sites=pins.map(([x,y])=>[Math.round(x*W/100),Math.round((y+11)*H/100)]);
  const ink='#152b36', cream='#fff1c7', amber='#ffcc5f';
  const random=(seed)=>{
    return ()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  };
  function pen(canvas,seed) {
    canvas.width=W;canvas.height=H;
    const ctx=canvas.getContext('2d',{alpha:false}),rng=random(seed);
    const int=(a,b)=>Math.floor(rng()*(b-a+1))+a;
    const pick=a=>a[int(0,a.length-1)];
    function box(x,y,w,h,c) {
      ctx.fillStyle=c;
      ctx.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h));
    }
    function line(x,y,u,v,c,w=1) {
      const n=Math.max(Math.abs(u-x),Math.abs(v-y),1);
      for(let j=0;j<=n;j++) box(x+(u-x)*j/n,y+(v-y)*j/n,w,w,c);
    }
    function oval(x,y,w,h,c) {
      h=Math.ceil(h);
      for(let t=-h;t<=h;t++) {
        const a=Math.round(Math.sqrt(1-t*t/((h+.2)*(h+.2)))*w);
        box(x-a,y+t,a*2+1,1,c);
      }
    }
    return {ctx,rng,int,pick,box,line,oval};
  }

  const table=Float32Array.from({length:65536},random(2026));
  function noise(x,y,n) {
    const u=x/n,v=y/n,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j;
    const p=(i+j*181)&65535;
    return (table[p]*(1-a)+table[(p+1)&65535]*a)*(1-b)
      +(table[(p+181)&65535]*(1-a)+table[(p+182)&65535]*a)*b;
  }
  const rgb=hex=>parseInt(hex,16);
  const palettes=[
    ['0c496f','105482','136190','166e9a','15789b','1689a2','23aaa9','6dcfbb','e4e6af'],
    ['20573e','367645','508e44','6ca644','8cb346','9dc352','bed66f'],
    ['163e39','194d3c','255c40','2b7041','3c8544','4f9144','72a84a'],
    ['9f7336','b78c3e','ce9d42','eab85b','f4ca69','f5d477','ffde8e'],
    ['3b393c','524349','674840','7a5340','995439','a76132','c77939'],
    ['496f88','638da1','8fb2bd','adcad1','ccdedf','dce9e6','eaf3ee'],
    ['736a50','978554','a0a550','b2b84c','bec559','cad06a','e0d284'],
    ['414849','535b54','696f58','808267','918f71','a49a78','afa484']
  ].map(p=>p.map(rgb));
  const continents=[
    [183,109,172,116],[212,180,139,128],[320,102,121,116],
    [351,210,78,67],[113,232,99,56],[179,267,68,47],
    [130,20,105,78],[245,-6,119,83],[109,145,87,57],
    [333,228,63,77],[396,246,41,28],[491,136,53,51],
    [519,187,23,18],[465,204,15,11],[465,82,18,10],[520,58,14,12],
    [24,235,23,16],[57,288,18,15],[278,299,14,9],[442,285,12,9]
  ];
  function terrain() {
    const canvas=document.createElement('canvas');
    const {ctx,rng,int,pick,box,line,oval}=pen(canvas,7464);
    const count=W*H, image=ctx.createImageData(W,H);
    const biomes=new Uint8Array(count),fog=new Uint8Array(count);
    const ranges=sites.map(()=>new Uint16Array(count));
    const heightField=new Float32Array(count);
    // Layered value noise displaces the coasts and the borders of neighboring
    // biomes. Keep this geometry fixed while visibility and towns change.
    for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
      const i=y*W+x;
      const coarse=noise(x,y,29),fine=noise(x,y,8),grain=noise(x,y,3);
      const a=x+(coarse-.5)*31+(fine-.5)*12+(grain-.5)*5;
      const b=y+(noise(x+290,y,19)-.5)*25+(noise(x+105,y,7)-.5)*9+(grain-.5)*4;
      let level=-200;
      for(let j=0;j<continents.length;j++) {
        const land=continents[j];
        const dx=(a-land[0])/land[2],dy=(b-land[1])/land[3];
        level=Math.max(level,(1-dx*dx-dy*dy)*land[3]*.5);
      }
      // A river, two tributaries, and an inland lake.
      const river=291+Math.sin(y/14)*10+Math.cos(y/24)*15+Math.sin(y/6)*2.5;
      if (y>=22) level=Math.min(level,Math.abs(x-river)-(2+y*y/5900)-(fine-.5)*3);
      if (x>158&&x<river) level=Math.min(level,Math.abs(y-(131+Math.sin(x/16)*9+Math.cos(x/8)*2))-2.8);
      if (x<river&&x>90) level=Math.min(level,Math.abs(y-(210+Math.sin(x/14)*9+Math.sin(x/6)*2))-2.3);
      level=Math.min(level,(Math.hypot((a-161)*.66,b-132)-14)*.8);
      level=Math.min(level,Math.hypot(a-251,b-48)-16);
      level=Math.min(level,Math.hypot(a-92,b-216)-8);
      // Keep landing sites clear at all scales.
      for(let j=0;j<sites.length;j++) {
        const u=sites[j][0],v=sites[j][1];
        level=Math.max(level,Math.min(11,25-Math.hypot((x-u)*.78,y-v)));
        ranges[j][i]=Math.max(0,Math.hypot((x-u)*.82,y-v+8)+8*(grain-.5)+21*(fine-.5)+37*(coarse-.5));
      }
      heightField[i]=level;
      let biome=0,col;
      if(level>2) {
        biome=a>445?4:b<97-a*.13&&a<314?5:
          a>309&&b<157?7:a>305&&b>172?3:a<188&&b<187?2:b>220&&a<266?6:1;
        if (a<40&&b>200) biome=6;
        const d=Math.floor(coarse*3.1+fine*2.2+grain*1.6+int(-3,3)*.1);
        col=level<4?rgb(biome===5?'d4ede9':biome===4?'724441':'dfc075'):
          level<6?palettes[biome][1]:palettes[biome][Math.min(6,Math.max(0,d))];
      } else {
        const z=level>1?8:level>0?7:level>-3?6:level>-6?5:level>-11?4:level>-17?3:level>-27?2:level>-40?1:0;
        col=palettes[0][z];
      }
      biomes[i]=biome;
      fog[i]=Math.floor(22*coarse+15*fine+8*grain);
      image.data[4*i]=col>>16;image.data[4*i+1]=(col>>8)&255;
      image.data[4*i+2]=col&255;image.data[4*i+3]=255;
    }
    ctx.putImageData(image,0,0);
    for(let j=0;j<7400;j++) {
      const x=int(0,W-1),y=int(0,H-1),i=x+y*W;
      if (!biomes[i]) {
        box(x,y,int(1,6),1,pick(['#95e6de44','#77e8e644','#0b3c6c62','#c7f8eb55']));
        if(heightField[i]>-5&&rng()>.6) box(x,y,int(1,3),1,'#e2fae1cf');
      } else if(biomes[i]===3) {
        box(x,y,int(1,5),1,pick(['#b67d3977','#fff49c88']));
      } else {
        box(x,y,int(1,3),1,pick(['#0d493c33','#fff6964f']));
      }
    }
    function tree(x,y,r,pine,snow) {
      oval(x+1,y,r+1,1,'#0c333655');box(x,y-4,1,4,'#523428');
      const p=snow?['#263f4c','#417179','#bfd4d5','#e5f5e9']:
        pine?['#123830','#18513a','#307145','#589b4c']:['#184a30','#316c31','#519135','#90b333'];
      if (pine) {
        for(let j=0;j<r*2.5;j++) {
          const w=Math.floor((r*2.5-j)/2.7);
          box(x-w,y-2-j,w*2+1,1,p[j%4===0?0:1]);box(x-w,y-2-j,w,1,p[j%4===0?1:2]);
        }
        line(x,y-r*2.5-1,x-1,y-r*2.5+1,p[3]);
      } else {
        oval(x,y-r-1,r,r,p[0]);oval(x-1,y-r-2,r-1,r-1,p[1]);
        oval(x-1,y-r-3,r-1,1,p[2]);box(x-r+1,y-r-4,2,1,p[3]);
      }
    }
    function peak(x,y,r,snow,lava=false) {
      const h=Math.round(r*(lava?1.18:1.5));
      oval(x+2,y,r+2,Math.ceil(r*.15),'#15293655');
      const rock=lava?['#292732','#433039','#69403b','#935038','#c46336']:
        ['#373d42','#535659','#78716a','#978979','#c1ab87'];
      const ice=['#3e647d','#668a9e','#94b4bf','#d5e5e5','#fff9e9'];
      for(let i=0;i<h;i++) {
        const w=Math.floor(i*r/h)+int(0,1)+(lava?5:0);
        const edge=y-h+i, k=Math.sin((i+x)*.5)*1.6;
        for(let j=-w;j<=w;j++) {
          const a=j+k;
          const z=noise(x+j,edge,4);
          let shade=a<-w*.82?4:a<-w*.37?3:a<0?2:a<w*.35?0:1;
          if (Math.abs(a+w*.58)<1||Math.abs(a-w*.6)<1) shade++;
          if(i>h-5&&z<.4) shade--;
          const iced=snow&&i/h<(snow===2?.6:.28)+Math.sin(a*.58)*.09+z*.08;
          box(x+j,edge,1,1,(iced?ice:rock)[Math.max(0,Math.min(4,shade))]);
        }
        if(lava&&i<h*.86) {
          const x0=x+Math.sin(i*.43)*1.2;
          box(x0-i*.25,edge,2,1,'#ff992f');box(x0+i*.42,edge,2,1,'#d74620');
        }
      }
      if(lava) {
        oval(x,y-h,7,2,'#bc3021');oval(x,y-h-1,5,1,'#ffb22d');
        for(let i=0;i<9;i++) oval(x+i+Math.sin(i)*2,y-h-4-i*3,2+i*.65,2+i*.4,'#d8d8be77');
      }
    }
    const queue=[];
    for(let i=0;i<5900;i++) {
      const x=int(2,557),y=int(5,318),index=x+y*W;
      if(heightField[index]<7) continue;
      const biome=biomes[index];
      const dense=biome===2||biome===5;
      if(biome===3||biome===4||rng()>(dense?.86:biome===1?.27:.11)) continue;
      const r=int(2,4),pine=dense||rng()<.35;
      queue.push([y,()=>tree(x,y,r,pine,biome===5)]);
    }
    function peaks(x0,y0,w,h,n,r,snow) {
      for(let j=0;j<n;j++) {
        const x=int(x0,x0+w),y=int(y0,y0+h),size=int(7,r);
        if(heightField[x+y*W]>4) queue.push([y,()=>peak(x,y,size,snow)]);
      }
    }
    peaks(45,16,172,31,20,19,2);peaks(197,7,133,36,24,21,2);
    peaks(307,47,106,69,26,22,1);peaks(360,121,45,26,9,15,0);
    peaks(36,147,32,26,5,12,0);peaks(176,151,40,41,6,12,0);
    peaks(466,90,44,53,12,12,0);
    queue.push([134,()=>peak(491,134,30,0,true)]);
    // Open savanna dotted with gold grass and limestone outcrops.
    for(let i=0;i<290;i++) {
      const x=int(40,240),y=int(205,319);
      if(biomes[y*W+x]!==6||heightField[y*W+x]<7) continue;
      box(x,y,3,1,'#a58337');box(x+2,y-1,2,1,'#e3d174');box(x,y-2,1,2,'#f6d061');
    }
    for(let i=0;i<76;i++) {
      const x=int(308,425),y=int(181,272);
      if(biomes[x+y*W]!==3||heightField[x+y*W]<7) continue;
      queue.push([y,()=>{
        const d=int(4,9);
        for(let j=0;j<d;j++) {
          box(x-j,y-d+j,j,1,'#ffda80');box(x,y-d+j,j,1,'#bc833a');
        }
      }]);
    }
    queue.sort((a,b)=>a[0]-b[0]);
    for(const [,draw] of queue) draw();
    return {image:ctx.getImageData(0,0,W,H),ranges,fog,biomes};
  }
  function atlasTown(p,i,level,era) {
    const {box,oval,line}=p;
    const [x,y]=sites[i];
    const roof=['#dc643a','#ef9c44','#37877a','#7387a8','#ba4035','#4274a6','#d58246'][i];
    const wall=['#ffdba5','#ffe898','#e6be86','#dfdfcc','#c7ac9f','#ecf9ff','#ffefcb'][i];
    const scale=Math.max(1,Math.min(6,level));
    const r=12+scale*4+(i===0?3:0);
    oval(x+2,y+2,r+3,6+scale,'#13213885');
    oval(x,y,r,5+scale,'#9a6c46');
    oval(x,y-1,r,5+scale,'#e1bd76');
    function house(u,v,w,h,pole=false) {
      box(u-w-1,v-h,w*2+3,h+1,ink);box(u-w,v-h,w*2+1,h,wall);
      box(u+2,v-h,w-2,h,'#b78965');box(u-1,v-4,3,4,ink);
      for(let k=0;k<w+3;k++) {
        box(u-k-1,v-h-w-2+k,2*k+3,1,ink);
        box(u-k,v-h-w-2+k,k+1,1,roof);
        if(k>0) box(u+1,v-h-w-2+k,k,1,i===2?'#205353':i===5||i===3?'#284469':'#843a29');
      }
      line(u-w,v-h-2,u,v-h-w-2,cream);
      if(pole) {
        const t=v-h-w-10;
        box(u,t,1,9,ink);box(u,t,7,4,'#ef4729');box(u+1,t,6,1,'#ffb243');box(u+1,t+1,2,2,cream);
      }
      if(w>=6) {
        for(let dx of [-4,3]) {box(u+dx,v-6,2,3,ink);box(u+dx,v-5,1,1,amber);}
      }
    }
    function highrise(u,v,n) {
      box(u-5,v-n,11,n,ink);box(u-4,v-n,9,n-1,'#5186a8');box(u-5,v-n,11,1,cream);
      for(let k=3;k<n-3;k+=4) {
        box(u-3,v-n+k,3,2,amber);box(u+1,v-n+k,3,2,'#79e4f5');
      }
      box(u,v-n-5,1,5,ink);box(u,v-n-6,2,2,'#ff705c');
    }
    if(scale>=3||i===0) {
      if(era>=4) {highrise(x-12,y-3,21);highrise(x+11,y-4,27);}
      else {house(x-10,y-2,5,13);house(x+11,y-3,5,10);}
    }
    if(scale>=4||i===0&&scale===2) {
      house(x-22,y+1,4,7);house(x+22,y+1,4,7);
    }
    house(x,y,scale>=2?7:5,6+scale,true);
    if(scale>=2||i===0) {
      house(x-11,y+4,4,6);house(x+11,y+4,4,6);
    }
    if(scale>=3) {
      box(x-19,y+4,39,3,ink);box(x-19,y+4,39,2,'#e6d8b7');
      for(let j=-18;j<=18;j+=4) box(x+j,y+2,2,3,cream);
      box(x-2,y+3,5,4,ink);
      for(let u of [-11,11]) box(x+u-1,y,3,4,ink);
    }
    if(scale>=5) {
      if(era>=4) {highrise(x-22,y+4,16);highrise(x+22,y+5,17);}
      else {house(x-22,y+4,5,14);house(x+22,y+4,5,14);}
    }
    if(scale>=6) {
      box(x-32,y+7,65,4,ink);box(x-32,y+7,65,2,'#dec8a5');
      for(let k=-32;k<32;k+=5) box(x+k,y+5,3,3,cream);
      box(x-2,y+6,5,5,ink);
    }
  }

  let region,cache;
  window.drawAtlas=(canvas,w)=>{
    const lands=Object.values(w.lands||{}).slice(0,pins.length);
    const era=w.civ?.era||0;
    const key=JSON.stringify([era,...lands.map(l=>[l.founded,l.level,l.survey,l.goal])]);
    if(cache?.key===key) {
      canvas.width=W;canvas.height=H;
      canvas.getContext('2d',{alpha:false}).putImageData(cache.frame,0,0);
      return cache.view;
    }
    if(!region) region=terrain();
    const p=pen(canvas,42018);
    const {ctx,box,line,oval}=p;
    const {image,ranges,fog,biomes}=region;
    const frame=ctx.createImageData(W,H);
    const reach=lands.map((l,i)=>i===0?121:l.founded!=null?157:l.survey?22+Math.min(1,l.survey/Math.max(1,l.goal))*112:-100);
    const open=new Uint8Array(W*H);
    const explored=reach.length===pins.length&&reach.every(r=>r>120);
    // The unexplored coast is a faint silhouette. Survey work clears a halo
    // around each new site until the whole region has been mapped.
    for(let i=0;i<W*H;i++) {
      let d=-100;
      for(let j=0;j<reach.length;j++) d=Math.max(d,reach[j]-ranges[j][i]);
      const alpha=explored?1:Math.min(1,Math.max(.15,(d+34)/41));
      if(!biomes[i]&&alpha>.8&&Math.hypot(i%W-504,Math.floor(i/W)-252)>38) open[i]=1;
      const q=(Math.floor(fog[i]/5)*4)+(biomes[i]?7:-3);
      frame.data[i*4]=image.data[i*4]*alpha+(32+q)*(1-alpha);
      frame.data[i*4+1]=image.data[i*4+1]*alpha+(48+q)*(1-alpha);
      frame.data[i*4+2]=image.data[i*4+2]*alpha+(67+q)*(1-alpha);
      frame.data[i*4+3]=255;
    }
    ctx.putImageData(frame,0,0);
    const paths=[[],[[235,199],[193,227]],[[228,169],[193,143],[149,165]],
      [[302,150],[316,118],[347,114]],[[314,187],[372,172],[431,159]],
      [[248,143],[233,101]],[[293,200],[346,220]]];
    for(let i=1;i<lands.length;i++) {
      const l=lands[i],founded=l.founded!=null;
      if(!founded&&!l.survey) continue;
      const pts=[sites[0],...paths[i],sites[i]];
      for(let j=1;j<pts.length;j++) {
        const [x,y]=pts[j-1],[u,v]=pts[j],n=Math.floor(Math.hypot(x-u,y-v));
        for(let t=0;t<=n;t++) {
          const a=t/n,px=Math.round(x+(u-x)*a),py=Math.round(y+(v-y)*a+Math.sin(a*Math.PI*2)*1.7);
          const sea=biomes[py*W+px]===0;
          if(!founded||sea) {
            if(t%7===1) {oval(px,py,1,1,'#0d344ba8');box(px,py,2,1,cream);}
          } else {
            box(px-1,py-1,3,4,'#5c3f31a0');box(px-1,py-1,3,2,'#f7cf84');
          }
        }
      }
    }
    lands.forEach((l,i)=>{
      if(l.founded!=null) atlasTown(p,i,l.level||1,era);
      else if(l.survey) {
        const [x,y]=sites[i];
        box(x-1,y-11,2,12,ink);line(x,y-11,x+7,y-9,amber,2);
      }
    });
    // A compass rose remains visible in the open sea in unexplored areas.
    const x=504,y=254;
    for(let a=0;a<160;a++) {
      const r=a%5===0?20:17;
      box(x+Math.cos(a*Math.PI/80)*r,y+Math.sin(a*Math.PI/80)*r,1,1,'#f3d89b9c');
    }
    for(let j=0;j<8;j++) {
      const a=j*Math.PI/4,dx=Math.cos(a),dy=Math.sin(a),n=j%2?11:21;
      for(let k=0;k<n;k++) {
        const thickness=Math.round((n-k)/5);
        for(let t=-thickness;t<=thickness;t++)
          box(x+k*dx+t*dy,y+k*dy-t*dx,1,1,t<0?'#b78145':cream);
      }
    }
    oval(x,y,3,3,ink);oval(x,y,2,2,amber);
    box(x-2,y-31,1,7,cream);box(x+2,y-31,1,7,cream);line(x-2,y-31,x+2,y-25,cream);
    // Label positions, and the charted water that can sparkle.
    cache={key,frame:ctx.getImageData(0,0,W,H),view:{pins,open}};
    return cache.view;
  };

  drawAtlas.pins=pins;

  // The orbital settlement is viewed above the planet's limb. Additional
  // pressure modules and berths appear as residents enlarge the outpost.
  window.drawOutpost=(canvas,level=1)=>{
    const {ctx,rng,int,box,line,oval}=pen(canvas,31919);
    const white='#e6f4fa',blue='#839ebc',steel='#405782',navy='#182a4d',aqua='#68f1fb',red='#fa7843';
    const image=ctx.createImageData(W,H);
    const sea=['#102f6c','#11438e','#155bb0','#1976b9','#2196c1','#35bdcf'];
    const land=['#265675','#33776e','#589475','#85a371','#abb276','#cfc48e'];
    const air=['#bdedff','#8adfff','#58bbff','#3c97fc','#2c80f5','#1f62ca','#184a9a','#153973','#112e61','#0f264f'];
    const colors=[...sea,...land,...air].map(c=>rgb(c.slice(1)));
    for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
      const i=(y*W+x)*4;
      const q=noise(x,y,27),f=noise(x,y,7),n=noise(x,y,3);
      const d=684-Math.hypot(x-214,y-888);
      let c;
      if(d>0) {
        const lat=2*y+Math.floor((x-217)*(x-217)/590)+14*Math.sin(x/40);
        const rough=noise(x,lat,30)*.55+noise(x,lat,110)*.33+f*.12;
        const z=Math.floor(q*3+f*2+n);
        c=colors[(rough>.55?6:0)+Math.min(z,5)];
        const clouds=noise(x+lat*.35,lat+q*35,24)*.7+noise(x,lat,6)*.3;
        if (clouds>.66) c=0xd2eeff;
        else if (clouds>.61) c=0x86c4de;
      } else if(d>-10) c=colors[12+Math.floor(-d)];
      else {
        const intensity=Math.floor((q*.57+f*.28+n*.15)*18+Math.max(0,28-Math.abs(y-x*.59+60)*.45)*q);
        c=((4+intensity*.42)<<16)|((10+intensity*.55)<<8)|(23+intensity*2);
      }
      image.data[i]=c>>16;image.data[i+1]=(c>>8)&255;image.data[i+2]=c&255;image.data[i+3]=255;
    }
    ctx.putImageData(image,0,0);
    for(let i=0;i<870;i++) {
      const x=int(0,W),y=int(0,208);
      box(x,y,1,1,rng()<.15?white:'#557aa0');
      if(i%65===0) {box(x-2,y,5,1,blue);box(x,y-2,1,5,blue);box(x,y,1,1,white);}
    }
    oval(478,39,24,24,blue);oval(474,37,20,21,'#d6dfdc');
    for(let i=0;i<24;i++) {
      const u=int(-20,20),v=int(-20,20);
      if(u*u+v*v<360) oval(475+u,36+v,int(1,3),int(1,3),'#abbac5');
    }
    oval(487,44,21,23,'#101e47cc');
    function panel(x,y,w,h) {
      box(x-2,y-2,w+4,h+4,navy);box(x-1,y-1,w+2,h+2,'#f4ba63');
      box(x,y,w,h,'#70432c');
      for(let i=0;i<w-2;i+=5) for(let j=0;j<h-3;j+=6) {
        box(x+i,y+j,4,5,(j+i)%5?'#193e86':'#2457a3');
        box(x+i,y+j,4,1,(i+j)%4?'#497aca':'#69b6dc');
      }
      box(x+Math.floor(w/2)-1,y,2,h,'#e7aa52');
    }
    function module(x,y,width) {
      const l=x-width/2;
      box(l-3,y-11,width+6,23,navy);
      box(l,y-14,width,29,steel);box(l,y-13,width,22,blue);
      box(l,y-12,width,16,white);box(l,y-9,width,2,'#ffffff');
      box(l,y-3,width,5,'#a6bfda');
      for(let u of [l+3,l+width-7]) {
        box(u,y-14,4,29,steel);box(u+1,y-13,2,24,blue);
      }
      for(let i=9;i<width-11;i+=6) {
        box(l+i,y-5,5,6,navy);box(l+i+1,y-4,3,3,aqua);
      }
      box(l+9,y+6,width-18,2,red);box(l+10,y-11,3,2,amber);
    }
    function beam(x,y,w) {
      box(x,y,w,10,steel);
      for(let i=0;i<w-8;i+=9) {
        line(x+i,y,x+i+8,y+9,blue);line(x+i,y+9,x+i+8,y,white);
      }
      box(x,y,w,1,white);box(x,y+9,w,1,blue);
    }
    const x=280,y=144;
    if(level>=4) {
      for(const r of [98,105]) for(let u=0;u<980;u++) {
        const t=u*.0065;
        box(x+Math.cos(t)*r,y+Math.sin(t)*r*.68,4,4,u%16<3?aqua:u%32<8?steel:blue);
      }
      for(let j=0;j<8;j++) {
        const u=x+Math.cos(j*.785)*101,v=y+Math.sin(j*.785)*69;
        line(x,y,u,v,steel,4);line(x,y,u,v,white);
        oval(u,v,6,6,steel);oval(u,v,4,4,white);
      }
    }
    beam(109,y-4,342);
    for(let i of [116,374]) {
      panel(i,93,70,42);panel(i,155,70,42);
      box(i+34,133,3,25,amber);
    }
    module(x,y,84);
    if(level>=2) {
      box(x-6,68,13,158,steel);box(x-4,68,6,158,blue);
      module(x,78,52);module(x,214,58);
    }
    if(level>=3) {
      for(let dx of [-68,68]) {
        module(x+dx,y,40);box(x+dx-1,y-36,3,23,white);
        box(x+dx-9,y-36,19,2,blue);box(x+dx-1,y-39,3,3,red);
      }
    }
    if(level>=5) {
      for(const u of [48,462]) {
        panel(u,62,50,72);panel(u,155,50,72);beam(u,140,50);
        box(u+24,131,2,26,amber);
      }
      module(107,y,42);module(452,y,42);
    }
    if(level>=6) {
      beam(205,39,150);box(279,46,4,21,amber);
      module(280,43,70);panel(186,27,55,30);panel(319,27,55,30);
    }
    oval(x,y,25,25,navy);oval(x,y,23,23,white);oval(x,y,20,20,blue);oval(x,y,15,15,steel);
    for(let i=0;i<8;i++) box(x+Math.cos(i*.785)*18-1,y+Math.sin(i*.785)*18-1,3,3,amber);
    oval(x,y,11,11,'#247caa');oval(x-2,y-2,8,8,aqua);oval(x-4,y-5,4,3,white);
  };
})();
