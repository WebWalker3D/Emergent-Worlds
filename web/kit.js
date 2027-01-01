// Every building, plant and object, drawn around its own base point.
(() => {
  const {SHADOW, noise} = Pixels;
  globalThis.Kit = (p, {era = 0, biome = 'River', season = 'spring', winter = false, has = () => false}) => {
    const {box, dot, oval, line, poly, int, pick, rand} = p;
    const autumn = season === 'autumn' || season === 'fall', summer = season === 'summer';
    let t = 0; // frame number for things that move
    const ink='#243333', wood='#5e3827', plank='#aa6534', gold='#ffc655', ivory='#ffe4a3';
    const stone='#d0bb98', cream='#fff1cb', steel='#415071', pearl='#e1edf1', cyan='#56e3eb';
    const grass=winter ? ['#d0dedb','#bdced0','#e2e7dd','#a5bac0','#eff5ed'] : ({
      Forest:['#57934b','#568440','#6b9f47','#3d7640','#a4c655'],
      Volcano:['#7a5148','#6d433b','#8a5840','#57362f','#b9764c'],
      Mountains:['#9f9f71','#949768','#abab79','#7d865a','#c6be82'],
      Coast:['#dfb35c','#d3a556','#eeba65','#ba8546','#ffdf7f'],
      Plains:['#babb52','#a9ad4b','#cdca5f','#97a13e','#eed663'],
    })[biome] || (autumn ? ['#a0a44e','#919339','#b0aa55','#807f39','#d7b758'] :
      summer ? ['#94b34f','#82a349','#a1be51','#738e43','#c3cd56'] : ['#77a949','#6ca044','#8ab74d','#608f3e','#bbd862']);
    const leaves=winter ? ['#193c43','#355962','#608081','#97aead','#deeae7'] :
      autumn ? ['#4e3a32','#893f26','#bf5f20','#e58529','#ffc54d'] : ['#153934','#185a43','#357d3f','#64a239','#a5ca41'];
    const fir=winter ? leaves : ['#102e33','#104033','#175b42','#287449','#5da34d'];
    const earth = era>=4 ? ['#748589','#d4d0b5','#9ea6a0','#596274','#7c8592'] :
      era>=3 ? ['#8d7969','#a59680','#bdb19d','#b5a48e','#dbccb3'] :
      era>=1 ? ['#a28b68','#bc9565','#e4c48e','#efd19d','#f8e3b5'] : ['#9e7e47','#bf9956','#dcb568','#eac57e','#f1d397'];
    const slate = biome==='Volcano'?['#251f2a','#3a2c33','#523d3f','#6d4c44','#94664f']:['#343739','#535153','#7b7370','#998e80','#caba9c'];
    const smoke = (x,y,size=1) => p.smoke(x,y,size);

    // Homes. The door and windows are sized for the people who use them.
    const ROOFS={red:['#522923','#8f3622','#bd4826','#de672a','#ff9950'],blue:['#182638','#29435a','#396084','#5486a1','#93bfd2'],
      green:['#182d38','#21524d','#23685a','#458668','#7fa565'],thatch:['#523229','#864123','#ab612b','#cf8633','#f5b549']};
    function shingles(x,y,w,h,name) {
      const c=ROOFS[name];
      poly(c[0],x-1,y-h-1,x+w+1,y-h-1,x+w+h*.69+2,y+2,x+h*.69-1,y+2);
      for(let a=0;a<h;a++) {
        const px=x+Math.round(a*.69),py=y-h+a,row=Math.floor(a/4);
        box(px,py,w+1,1,c[a%4===3?1:2]);
        if(a%4!==3) for(let i=1+(row%2)*3;i<w;i+=6)
          box(px+i,py,Math.min(5,w-i),1,a%4===0?(rand()<.4?c[4]:c[3]):rand()<.55?c[3]:c[2]);
      }
      box(x-1,y-h,w+3,2,c[1]);box(x-1,y-h,w+3,1,c[4]);
      box(x+h*.69,y,w+1,2,c[0]);
      if(winter) {
        for(let a=0;a<h;a++) if(a<h*.62) box(x+Math.round(a*.69)+1,y-h+a,w-1-int(0,3),1,a<2?'#ffffff':a%4===3?'#c6d6da':'#e9f2f0');
        for(let i=2;i<w-3;i+=5) box(x+i+h*.69-3,y-h*.38,int(2,4),int(1,4),'#e9f2f0');
        for(let i=2;i<w;i+=7) box(x+i+h*.69,y+1,1,int(2,4),'#dff1f5');
      }
    }
    function pane(x,y,lit,tall=8) {
      box(x-1,y-1,8,tall+2,wood);box(x,y,6,tall,ink);
      box(x,y,2,tall-3,lit?gold:'#5d8c8c');box(x+3,y,3,tall-3,lit?ivory:'#8ab9b4');box(x,y+tall-2,6,2,lit?'#e58d35':'#3f6a70');
      box(x+2,y,1,tall,wood);box(x-2,y+tall+1,10,1,'#e2a65e');
      if(lit) p.lamp(x+3,y+3,13);
    }
    function house(w,h,roof='red',chimney=false,id=0) {
      roof=({Coast:'blue',Mountains:'blue',Forest:'green',Plains:'thatch'})[biome]&&id%4?{Coast:'blue',Mountains:'blue',Forest:'green',Plains:'thatch'}[biome]:roof;
      const r=Math.round(h*.77)+2,hw=Math.round(r*.69),x=-Math.round(w/2),y=0,e=y-h,f=x-hw,u=x+hw,c=ROOFS[roof];
      const tone=biome==='Coast'?['#fff3da','#e9d3ae','#c6a987']:roof==='thatch'?['#f0c280','#d59a59','#a4683c']:
        [['#f7d99b','#e3b877','#b5814f'],['#f3e2c0','#dcc199','#ab8661'],['#eec796','#cf9c68','#9a6844']][id%3];
      oval(2,-1,w/2+hw+4,6,SHADOW);
      box(f-1,e,2*hw+w+2,h+1,ink);
      // Side wall under the long roof.
      box(u,e+2,w,h-4,tone[1]);box(u,e+3,w,3,tone[2]);
      for(let i=0;i<w*h/22;i++) box(u+int(0,w-3),e+int(5,h-5),int(1,3),1,rand()<.5?tone[2]:tone[0]);
      for(let i=u;i<=u+w-2;i+=Math.max(9,Math.floor((w-2)/Math.max(1,Math.round(w/13))))) box(i,e+2,2,h-3,wood);
      box(u,e+Math.floor(h*.5),w,1,wood);
      // Gabled front.
      box(f,e,hw*2,h-2,tone[0]);poly(tone[0],f,e,x,e-r,u,e);
      for(let i=0;i<hw*h/16;i++) box(f+int(1,hw*2-4),e+int(0,h-5),int(1,3),1,tone[1]);
      box(f,e,2,h,wood);box(u-1,e,2,h,wood);box(f,e+1,hw*2,2,wood);box(x-hw*.5,e-r*.45,hw,1,wood);box(x,e-r+2,1,r-7,wood);
      if(id%2) {line(f+2,e+3,f+5,e+8,wood);line(u-2,e+3,u-5,e+8,wood);}
      // Stone footing.
      box(f-1,y-3,hw*2+w+2,4,slate[1]);
      for(let i=0;i<hw*2+w-3;i+=5) box(f+i,y-3+(i%2),4,2,pick([slate[2],slate[3],slate[4]]));
      const lit=id%5!==3;
      if(w>20) for(let i=0,n=Math.floor((w-5)/13);i<n;i++) pane(u+4+i*13,e+6,lit&&(i+id)%3!==1);
      else pane(u+Math.floor(w/2)-3,e+6,lit);
      box(x-3,e-r*.5,7,7,wood);box(x-2,e-r*.5+1,5,5,lit?gold:'#5d8c8c');box(x,e-r*.5+1,1,5,wood);
      if(lit) p.lamp(x,e-r*.5+3,9);
      // Door with a small step and lantern.
      const door=[plank,'#7c3f2f','#3f6a63','#456a8c'][id%4];
      box(x-6,y-14,12,15,ink);box(x-5,y-15,10,1,ink);box(x-5,y-14,10,14,wood);box(x-4,y-13,8,13,door);
      box(x-4,y-13,1,13,ivory+'66');box(x,y-13,1,13,wood);box(x-4,y-9,8,1,wood);box(x+2,y-6,1,2,gold);box(x-7,y,14,2,slate[3]);box(x-7,y,14,1,slate[4]);
      box(x+7,y-14,1,4,wood);box(x+7,y-11,3,4,ink);box(x+8,y-10,1,2,gold);p.lamp(x+8,y-9,12);
      // Eaves over the front.
      line(f-3,e+3,x,e-r-1,ink,4);line(f-2,e+1,x,e-r-1,c[3],2);line(f-3,e+1,x-1,e-r-1,winter?'#f3f8f4':c[4]);
      shingles(x,e+1,w+3,r,roof);
      line(x,e-r,u+1,e+2,c[0],3);line(x,e-r-1,u+1,e+1,winter?'#f3f8f4':c[4],2);
      box(x-1,e-r-3,3,4,wood);dot(x,e-r-3,gold);
      if(w>28) { // Attic dormer.
        const a=x+Math.round(w*.5)+4,b=e-r*.32;
        poly(ink,a-8,b,a,b-11,a+8,b);poly(tone[0],a-6,b,a,b-8,a+6,b);box(a-6,b,12,6,ink);box(a-5,b,10,5,tone[0]);
        box(a-3,b-2,6,6,wood);box(a-2,b-1,4,4,gold);box(a,b-1,1,4,wood);p.lamp(a,b,9);
        line(a-9,b,a,b-11,c[4],2);line(a,b-11,a+8,b,c[1],2);
      }
      if(chimney) {
        const a=x+w-7,b=e-r-8;
        box(a,b,9,16,ink);box(a+1,b,7,15,slate[2]);for(let i=1;i<14;i+=3) box(a+1+(i%2)*2,b+i,4,2,i%2?'#a9583c':slate[3]);
        box(a-1,b-2,11,4,ink);box(a-1,b-2,11,2,slate[4]);if(winter) box(a-1,b-3,11,1,'#fff');smoke(a+4,b-4,1.1);
      }
      // One lived-in detail each.
      const k=u+w-3;
      if(id%6===0) barrel(k-2,y+3);
      else if(id%6===1) {for(let i=0;i<3;i++) for(let j=0;j<4-i;j++) {oval(k-14+j*5+i*2,y+1-i*4,2,2,wood);dot(k-14+j*5+i*2,y+1-i*4,'#eab066');}}
      else if(id%6===2&&!winter) for(let i=0;i<16;i++) box(f+int(0,5),e+int(0,h-3),2,2,pick(['#2f6b3b','#4c8c3f','#79ae48']));
      else if(id%6===3) {box(k-16,y-4,14,2,plank);box(k-16,y-4,14,1,ivory);box(k-15,y-2,2,4,wood);box(k-5,y-2,2,4,wood);}
      else if(id%6===4) crate(k-10,y+3);
      if(!winter&&w>20) for(let i=0;i<Math.floor((w-5)/13);i++) for(let j=0;j<4;j++) {box(u+3+i*13+j*2,e+15,2,2,'#477230');dot(u+3+i*13+j*2,e+14,pick(['#ff7f5c','#fff7ce','#ffa841','#f5a3c0']));}
    }

    // Town halls for a small settlement and the first era.
    function cottageHall(tier) {
      if(tier===2) tower(30,-1,10,32);
      house(38,24,'red',true,8);
      if(tier<2) pennant(-34,-44,40);
    }
    function hall() {
      box(-56,-9,116,14,slate[1]);box(-56,-9,116,2,slate[4]);
      for(let i=-55;i<58;i+=8) box(i,-6+(i%3),7,3,pick([slate[2],slate[3]]));
      tower(38,-3,16,64);house(46,34,'red',true,8);
      for(const x of [-46,-4]) {box(x,-30,8,20,'#9e3224');box(x+1,-30,6,17,'#d94424');box(x+2,-25,4,4,gold);}
      box(-37,2,30,3,ivory);box(-40,5,36,3,slate[3]);box(-43,8,42,3,slate[4]);
    }
    function fountain() {
      const f=[0,1,2,1][t%4];
      oval(0,-2,24,10,slate[1]);oval(0,-4,24,9,slate[4]);oval(0,-4,20,7,'#247d93');oval(0,-3,17,5,'#3a9cab');
      for(let i=0;i<5;i++) box(-14+i*7+f,-6+(i*3+f)%6,3,1,'#c8f2ec');
      box(-3,-17,7,15,slate[2]);box(-3,-17,3,15,ivory);oval(0,-17,11,4,slate[3]);oval(0,-18,11,3,ivory);oval(0,-18,8,2,'#499dae');
      box(-1,-29-f,3,11+f,'#bee8df');
      for(const d of [-1,1]) {line(0,-29-f,d*(5+f),-23,'#ecf6da',1);line(d*(5+f),-23,d*(8+f),-15,'#a9dfe2',1);line(d*9,-14,d*(12+f),-5,'#c8f2ec',1);}
      if(winter) {oval(0,-4,20,7,'#cfe6ea');oval(0,-4,15,4,'#e8f5f6');}
    }
    function windmill() {
      const a0=t/12*Math.PI/2;
      oval(6,0,28,6,SHADOW);
      poly(wood,-20,0,-12,-46,13,-46,21,0);poly('#ffe8a9',-18,-1,-10,-46,9,-46,14,-1);poly('#c0864b',7,-1,3,-46,10,-46,18,-1);
      for(let i=0;i<26;i++) box(int(-13,10),int(-43,-6),int(2,4),1,pick(['#e4b976','#fff4cc','#d8a866']));
      box(-6,-16,13,17,ink);box(-5,-15,11,15,wood);box(-4,-14,9,14,plank);box(0,-14,1,14,wood);box(-18,-3,37,3,slate[2]);box(-18,-3,37,1,slate[4]);
      for(const [x,y] of [[-4,-31],[7,-26]]) {box(x-2,y,7,9,wood);box(x-1,y+1,5,7,gold);box(x+1,y+1,1,7,wood);p.lamp(x+1,y+4,12);}
      poly(wood,-18,-42,0,-64,20,-42);poly('#d75328',-15,-43,0,-61,15,-43);poly('#a63c22',2,-43,0,-61,15,-43);line(-14,-43,0,-61,'#ffb050',2);
      if(winter) poly('#eef6f3',-13,-46,0,-62,10,-49);
      box(-15,-42,31,2,wood);
      for(let i=0;i<4;i++) {
        const a=a0+i*Math.PI/2+.35,c=Math.cos(a),s=Math.sin(a),R=36,X=q=>c*q,Y=q=>-40+s*q;
        poly('#fff0bc',X(9)-s*2,Y(9)+c*2,X(R)-s*2,Y(R)+c*2,X(R)-s*11,Y(R)+c*11,X(9)-s*9,Y(9)+c*9);
        for(let q=12;q<=R;q+=6) line(X(q),Y(q),X(q)-s*10,Y(q)+c*10,'#cc9755');
        line(X(9)-s*10,Y(9)+c*10,X(R)-s*11,Y(R)+c*11,'#cc9755');line(0,-40,X(R),Y(R),wood,2);
      }
      oval(0,-40,4,4,wood);oval(0,-40,2,2,gold);
    }
    function wheel(x,y,r,turn) {
      oval(x,y,r,r,ink);oval(x,y,r-2,r-2,'#956133');oval(x,y,r-4,r-4,'#3c6f7c');
      for(let j=0;j<10;j++) {
        const a=j*.6283+turn*.6283,c=Math.cos(a),s=Math.sin(a);
        line(x,y,x+c*(r-2),y+s*(r-2),wood,2);box(x+c*r-1,y+s*r-1,4,3,'#f1b369');
      }
      oval(x,y,3,3,ivory);dot(x,y,wood);
    }
    function watermill() {
      p.shift(-14,0,()=>house(20,18,'thatch',false,8));
      wheel(24,-8,17,t/6);
      box(12,8,24,2,'#bbebeb');for(let i=0;i<5;i++) box(12+(i*7+t*3)%24,6+i%3,3,1,'#fff');
    }
    function turbine(h) {
      oval(4,0,10,3,SHADOW);
      box(-3,-h,6,h+1,steel);box(-2,-h,4,h,pearl);box(1,-h,1,h,'#a9bcc7');
      const r=h*.6;
      for(let i=0;i<3;i++) {
        const a=i*2.0944+t/12*2.0944,c=Math.cos(a),s=Math.sin(a);
        poly(steel,s*2,-h-c*2,c*r,-h+s*r,c*r*.35-s*6,-h+s*r*.35+c*6);poly('#fffdf0',0,-h,c*r,-h+s*r,c*r*.35-s*4,-h+s*r*.35+c*4);line(0,-h,c*r,-h+s*r,pearl,1);
      }
      oval(0,-h,4,4,steel);oval(-1,-h,2,2,pearl);
    }

    // Growing things. Six versions of each are shared by the whole map.
    function broadleaf(r) {
      oval(4,0,r+3,r*.45,SHADOW);
      box(-3,-r,7,r+2,ink);box(-2,-r,3,r+1,plank);box(-4,-1,3,2,ink);box(3,-1,3,2,ink);
      cluster(0,-r-2,r,leaves);cluster(r*.6,-r-5,Math.ceil(r*.62),leaves);cluster(-r*.55,-r-4,Math.ceil(r*.64),leaves);
      cluster(-1,-r*1.65,Math.ceil(r*.74),leaves);
    }
    const tree=v=>broadleaf(11+v);
    function pine(v) {
      const r=10+v;
      oval(4,0,r+3,r*.42,SHADOW);box(-2,-6,6,7,ink);box(-1,-6,3,6,plank);
      for(let a=0;a<4;a++) {
        const cy=-4-a*r*.62,w=r+1-a*r*.21;
        poly(fir[0],-w-1,cy,0,cy-w*1.6-2,w+2,cy,1,cy+4);poly(fir[2],-w,cy-1,0,cy-w*1.6,w,cy-1,1,cy+2);poly(fir[3],-w,cy-1,0,cy-w*1.6,-1,cy,-4,cy+1);
        for(let i=0;i<w*1.3;i++) {
          const u=int(-w+1,w-1),q=int(0,Math.round((w-Math.abs(u))*1.3));
          box(u,cy-q,int(2,3),2,u<0?pick([fir[4],fir[3]]):pick([fir[1],fir[2]]));
        }
      }
    }
    function fruitTree(v,fruit) {
      broadleaf(10);
      if(winter) return;
      const red=summer||autumn;
      for(let i=0;i<fruit*3;i++) {
        const a=i*2.4+v,d=2+(i*3.7%8),x=Math.cos(a)*d,y=-15+Math.sin(a)*d*.85;
        box(x-1,y,3,3,red?'#8c2415':'#d8647a');box(x-1,y,2,2,red?'#e2452a':'#f59db0');dot(x-1,y,red?'#ffb060':'#fff0f0');
      }
    }
    function palm(v) {
      const h=22+v*2,lean=v%2?6:-5;
      oval(3,0,9,3,SHADOW);
      for(let i=0;i<h;i++) {const x=lean*(i/h)**1.6;box(x-2,-i,4,1,i%4?'#a56a35':wood);box(x-2,-i,1,1,'#d59a55');}
      for(let k=0;k<7;k++) {
        const a=k/7*Math.PI*2+v*.3,c=Math.cos(a)*14,s=Math.sin(a)*7;
        line(lean,-h,lean+c*.6,-h-6+s*.4,leaves[0],4);line(lean+c*.6,-h-6+s*.4,lean+c,-h+3+s,leaves[1],3);
        line(lean,-h-1,lean+c*.6,-h-7+s*.4,leaves[3],2);line(lean+c*.6,-h-7+s*.4,lean+c,-h+1+s,leaves[k%2?2:3],2);
      }
      for(const d of [-2,2]) {oval(lean+d,-h+1,2,2,wood);dot(lean+d-1,-h,'#d59a55');}
    }
    function deadTree(v) {
      oval(3,0,8,3,SHADOW);
      const h=16+v*2;
      line(0,0,1,-h,'#1d1518',4);line(0,0,1,-h,'#4a3230',2);
      for(let i=0;i<4;i++) {const y=-h*.35-i*h*.17,d=(i%2?1:-1)*(8-i);line(0,y,d,y-6,'#1d1518',2);line(d,y-6,d*1.4,y-11,'#4a3230',1);}
      if(v%3===0) for(let i=0;i<14;i++) box(int(-9,8),-h+int(-4,8),2,2,pick(['#7d3b22','#a54d24','#5c2d22']));
    }
    function cluster(x,y,r,c) {
      oval(x,y,r,r*.85,c[0]);oval(x-1,y-1,r-1,r*.73,c[1]);oval(x-1,y-2,r-1,r*.5,c[2]);
      for(let i=0;i<r*2;i++) {
        const a=int(-r+1,r-2),b=int(-r+1,1);
        if(a*a+b*b<r*r) box(x+a,y+b,int(1,3),int(1,2),c[b+a*.4<-r*.55?4:3]);
      }
    }
    function bush(v) {oval(2,0,6+v,2,SHADOW);cluster(0,-3,5+v,v%2?fir:leaves);if(v===2&&!winter) for(let i=0;i<5;i++) box(int(-5,4),int(-8,-2),2,2,'#e4567a');}
    function reeds() {for(let i=0;i<7;i++) {const x=int(-6,6),h=int(5,11);line(x,1,x+int(-1,1),-h,winter?'#a99a72':'#4d7a35');if(i%2) box(x,-h-2,2,4,'#7a4a2c');}}
    function rock(v) {
      const r=[5,7,9,4,11,6][v]||6;
      oval(1,0,r+1,r*.37,SHADOW);
      const pts=[-r,-1,-r+1,-r*.55,-r*.4,-r,r*.4,-r*1.2,r,-r*.55,r,0,r*.4,1];
      poly(slate[0],...pts);
      poly(slate[2],-r+1,-2,-r+2,-r*.55,-r*.4,-r,r*.4,-r*1.2,r-1,-r*.6,r*.3,0,-r*.5,-1);
      poly(slate[4],-r+1,-r*.48,-r*.35,-r,r*.4,-r*1.2,r*.14,-r*.69);poly(slate[1],r*.1,-1,r*.4,-r*1.1,r-1,-r*.6,r-1,0);
      if(winter) poly('#eef5f3',-r*.7,-r*.75,-r*.3,-r-1,r*.4,-r*1.2-1,r*.6,-r*.85,0,-r*.8);
      else if(v%3===0) box(-r*.5,-2,4,2,grass[3]);
    }
    function flowers(v) {
      const c=[['#f6bb49','#ffe9a1'],['#eb583d','#ffb27a'],['#f5a3c0','#fff0f4'],['#a98ce0','#e3d4ff']][v%4];
      if(winter||biome==='Volcano') {for(let i=0;i<5;i++) line(int(-6,6),0,int(-6,6),int(-5,-2),winter?'#9db1b3':'#3e2824');return;}
      for(let i=0;i<9;i++) {const x=int(-9,9),y=int(-5,4);box(x,y,1,3,grass[3]);if(v<6) {box(x-1,y-1,3,2,c[0]);dot(x,y-1,c[1]);} else box(x+1,y-1,1,3,grass[4]);}
    }

    function patch(v) {
      box(-17,-8,34,15,'#7d5230');box(-16,-7,32,13,'#95653a');
      for(let j=0;j<3;j++) {box(-15,-5+j*5,30,1,'#6b4327');for(let i=0;i<8;i++) {
        const x=-14+i*4,y=-6+j*5;
        if(winter) {box(x,y,3,2,'#e9f2f0');continue;}
        box(x,y,3,2,'#3f7a35');box(x,y-1,2,1,'#7db548');
        if((i+j+v)%3===0) box(x+1,y-2,2,2,[['#e2462e','#f0912f'],['#f0912f','#ffcf59'],['#8c62a8','#d9739a']][v%3][i%2]);
      }}
      for(let i=-17;i<18;i+=6) box(i,6,2,4,wood);box(-17,7,35,1,'#e8b969');
    }
    function tallGrass(v) {
      for(let i=0;i<16+v*2;i++) {const x=int(-12,12),y=int(-5,4),h=int(3,6);line(x,y,x+int(-1,1),y-h,grass[3]);if(i%3===0) dot(x,y-h,grass[4]);}
    }

    // Ground works, painted flat beneath everyone's feet.
    function cliff(w,h,gap=-999) {
      const rows=Math.max(3,Math.round(h/30));
      box(0,-4,w,h-14,slate[1]);
      for(let j=0;j<rows;j++) for(let x=-6+j*7;x<w+18;x+=int(12,27)) {
        const y=Math.round((j+1)*h/rows)+int(-8,2)+Math.round((x-w/2)*.03),pw=int(18,33),ph=int(38,72),glow=Math.abs(x-gap)<40;
        poly(slate[0],x-pw,y-9,x-pw+5,y-ph,x+4,y-ph-9,x+pw,y-ph+15,x+pw,y-5,x+2,y+5);
        poly(slate[2],x-pw+1,y-8,x-pw+5,y-ph,x+4,y-ph-9,x+pw-5,y-ph+15,x+pw-4,y-4,x+1,y+2);
        poly(slate[1],x+1,y+1,x+8,y-ph+1,x+pw-2,y-ph+15,x+pw-2,y-5);
        poly(glow?'#c25a2a':slate[4],x-pw+2,y-10,x-pw+5,y-ph,x+4,y-ph-9,x-5,y-ph+9);
        for(let i=0;i<pw;i++) {const d=int(-pw+5,pw-4);box(x+d,y-int(10,ph-10),int(1,4),int(1,8),d>4?slate[0]:pick(slate.slice(1,5)));}
        if(winter) poly('#eef5f3',x-pw+5,y-ph+2,x+4,y-ph-9,x+pw-4,y-ph+14,x+pw*.3,y-ph+int(7,14),x,y-ph+int(5,11));
        else if(biome!=='Volcano'&&rand()<.35) {box(x-pw*.4,y-ph-5,int(6,13),3,grass[1]);box(x-pw*.4,y-ph-6,int(4,9),1,grass[4]);}
      }
      for(let i=0;i<w/9;i++) {const x=int(4,w-4);p.shift(x,h+int(-4,8),()=>rock(int(0,5)));}
    }
    function cone() {
      for(let i=0;i<92;i++) {
        const w=24+i*1.15,y=-92+i;
        for(let x=-w;x<w;x+=3) box(x,y,3,1,slate[Math.max(0,Math.min(4,Math.floor(2-x/w*1.7+noise(x+300,y+300,6)*2-1)))]);
      }
      oval(0,-90,25,6,slate[0]);oval(0,-90,21,4,'#c33a1c');oval(0,-90,15,2,'#ffb02e');
      for(const [a,b] of [[-9,-7],[4,3],[13,16]]) for(let i=0;i<90;i++) {const x=a+(b-a)*i/90+Math.sin(i*.22+a)*3;box(x-2,-88+i,5,1,'#b7321a');box(x-1,-88+i,3,1,i%7<4?'#ff8a2a':'#ffce4d');}
      p.lamp(0,-88,60);p.smoke(-6,-94,4);p.smoke(8,-96,3.4);
    }
    function falls(w=48) {
      const half=w*.45;
      for(let x=-half;x<half;x+=2) for(let y=-74;y<6;y+=6) {
        const k=(y+74+t*5+x*x*.7+x*13)%24;
        box(x,y,2,6,k<6?'#f2fffb':k<12?'#a9e6e6':k<18?'#5dbfcb':'#3798b0');
      }
      for(let i=0;i<16;i++) oval(-half-2+i*(half*2+4)/15,4+(i*5+t*2)%5,4,2,i%2?'#e9fffb':'#bfeceb');
      box(-half-3,-76,3,78,slate[1]);box(half,-76,3,78,slate[0]);
    }
    function ledge(w,h,gaps) {
      for(let x=0;x<w;x++) {
        const gap=gaps.find(([g,s])=>Math.abs(x-g)<=s/2),top=Math.round((noise(x+w,h,17)-.5)*8+(noise(x,9,5)-.5)*3),end=Math.min(x,w-x,26)/26;
        if(gap) {
          const edge=Math.abs(x-gap[0])>gap[1]/2-3;
          for(let y=0;y<h+4;y++) box(x,y-1,1,1,edge?slate[y%3]:y%5===0?earth[4]:y%5===4?earth[0]:earth[2]);
          continue;
        }
        const drop=Math.round(h*Math.sqrt(end));
        for(let y=0;y<drop;y++) {const q=noise(x*1.4,y*2.2+w,5)*2.8+noise(x,y,2)*1.2-y/h*1.6;box(x,top+y,1,1,slate[Math.max(0,Math.min(4,Math.round(q+1)))]);}
        box(x,top-3,1,4+int(0,2),winter?'#f4f9f6':grass[int(0,2)]);box(x,top-3,1,1,winter?'#ffffff':grass[4]);box(x,top+drop,1,3,'#13283344');
      }
    }
    function mine() {
      oval(0,0,20,24,slate[0]);oval(0,2,16,20,'#12151b');box(-20,2,41,24,'#00000000');
      for(let i=0;i<11;i++) box(-13-i*1.4,6+i*3,26,2,wood);
      for(const x of [-8,8]) {line(x,2,x-14,38,ink,3);line(x,2,x-14,38,slate[4]);}
      for(const x of [-20,15]) {box(x,-24,7,30,ink);box(x+1,-24,5,29,plank);box(x+1,-23,1,26,ivory);}
      box(-24,-30,48,9,wood);box(-24,-30,48,3,'#eba754');line(-12,-26,-18,-17,plank,3);line(11,-26,17,-17,plank,3);
      box(-3,-19,6,8,ink);box(-2,-18,4,5,gold);p.lamp(0,-15,22);
      p.shift(28,20,()=>cart(0,0,true));
    }
    function bridge(w,stage) {
      box(-w,-9,w*2,30,'#0d324a66');
      if(stage<1) {
        box(-w,-14,w*2,28,wood);
        for(let i=-w;i<w;i+=4) {box(i,-13,3,26,pick(['#c98b4b','#bd8547','#d69e56']));box(i,-13,1,26,pick(['#e7b768','#ba7d40']));}
      } else {
        box(-w,-14,w*2,28,earth[3]);
        for(let j=-13;j<13;j+=4) for(let i=-w+(j&4?0:3);i<w-4;i+=7) box(i,j,6,3,pick(stage>=4?[earth[3],earth[4]]:[earth[2],earth[3],earth[4]]));
        if(stage>=4) for(let i=-w;i<w;i+=12) box(i,0,6,1,gold);
      }
      rail(w,-15,stage);
    }
    function rail(w,y,stage) {
      if(stage<1) {
        box(-w-2,y,w*2+4,4,wood);box(-w-2,y,w*2+4,1,'#efb364');
        for(let k=-w;k<=w;k+=12) {box(k-2,y-4,5,9,ink);box(k-1,y-3,3,7,plank);box(k-1,y-4,3,2,ivory);}
      } else if(stage<3) {
        box(-w-2,y-3,w*2+4,7,slate[1]);box(-w-2,y-3,w*2+4,2,cream);
        for(let k=-w;k<=w;k+=6) box(k,y,3,3,stone);
        for(let k=-w;k<=w;k+=w) {box(k-3,y-7,7,12,slate[2]);box(k-2,y-7,5,3,cream);}
      } else {
        box(-w-2,y,w*2+4,4,wood);box(-w-2,y,w*2+4,1,'#f78a55');
        for(let i=-w;i<w;i+=12) {const a=(i+w)%24?0:-16;line(i,y+a,i+12,y-16-a,ink,3);line(i,y+a,i+12,y-16-a,'#d87545');}
        box(-w-2,y-18,w*2+4,3,wood);box(-w-2,y-18,w*2+4,1,'#f78a55');
      }
    }
    function parapet(w,stage) {
      if(stage>=1&&stage<3) {
        box(-w-2,0,w*2+4,14,slate[2]);box(-w-2,0,w*2+4,2,cream);
        for(let k=-w;k<w;k+=9) for(let j=3;j<13;j+=4) box(k+(j&4),j,7,3,(k+j)%4?stone:slate[3]);
for(let k=-w+17;k<w-6;k+=Math.max(26,(w*2-34)/Math.max(1,Math.round((w*2-34)/34)))) for(let j=0;j<10;j++) {
          const r=Math.round(10*Math.sqrt(1-((9-j)/10)**2)); // Arches open onto the water.
          box(k-r-1,4+j,r*2+3,1,slate[1]);if(r>1) box(k-r,4+j,r*2+1,1,j<4?'#0e3346':'#135066');
        }
      } else box(-w,0,w*2,5,stage<1?wood:'#a75334');
      rail(w,-1,stage);
    }
    function deck(dx,dy,half,paved) {
      const n=Math.hypot(dx,dy),ux=dx/n,uy=dy/n,pad=half+2;
      const plot=(drop,shade)=>{
        for(let y=Math.min(0,dy)-pad;y<=Math.max(0,dy)+pad;y++) for(let x=Math.min(0,dx)-pad;x<=Math.max(0,dx)+pad;x++) {
          const s=x*ux+y*uy,q=Math.abs(-x*uy+y*ux);
          if(s<-1||s>n+1||q>half) continue;
          if(shade) {box(x,y+drop,1,1,shade);continue;}
          const row=Math.floor(s/4),edge=q>half-2;
          box(x,y,1,1,paved?(edge?earth[4]:earth[2+(row+Math.floor(q/4))%2]):edge?wood:s-row*4<1?'#7e4a29':['#c98b4b','#bd8547','#d69e56','#e0ab62'][(row*7)%4]);
        }
      };
      plot(8,'#0d324a55');plot(4,ink);plot(2,wood);plot(0);
      for(let s=2;s<=n;s+=24) for(const q of [-half,half]) {
        const x=ux*s-uy*q,y=uy*s+ux*q;
        box(x-2,y-7,5,12,ink);box(x-1,y-6,3,10,plank);box(x-1,y-7,3,2,winter?'#fff':ivory);
      }
    }
    function field(w,h,golden,soil) {
      const poor=soil<3,c=winter?['#9d9382','#beb6a2','#ebeada']:poor?['#8a6236','#a77a41','#c79a56']:golden?['#b3762e','#e9a938','#ffda59']:['#547633','#95ac35','#c5d645'];
      box(-2,-2,w+4,h+4,'#8f5c2d');box(0,0,w,h,'#b68538');
      for(let y=2;y<h-3;y+=8) {
        box(0,y+3,w,4,'#9a6a30');
        for(let x=2;x<w-2;x+=3) if(rand()<.35+soil*.17) {const q=int(4,7);box(x,y+5-q,2,q,c[0]);box(x+int(0,1),y+4-q,2,3,c[1]);if(rand()<.6) dot(x+1,y+3-q,c[2]);}
      }
      fence(0,h+3,w,h+3);fence(w+1,4,w+1,h+3);
      if(golden&&!winter&&w>90) p.shift(w*.55,h*.62,()=>{box(-1,-20,3,22,wood);box(-9,-15,19,3,wood);box(-7,-16,15,9,'#b9402c');box(-7,-12,15,2,'#e37b45');oval(0,-21,4,4,'#f0cd86');box(-7,-25,15,2,'#8a5228');box(-4,-29,9,4,'#8a5228');});
    }
    function tracks(n) {
      for(let i=0;i<n;i+=6) box(i,-1,3,14,wood);
      for(const y of [1,9]) {box(0,y,n,2,ink);box(0,y,n,1,slate[4]);}
    }
    function hole() {oval(0,0,7,4,'#8fb7c4');oval(0,0,5,3,'#123f58');box(-3,-1,4,1,'#2c6f8c');}
    function memorial(n) {
      const rows=Math.ceil(n/12);
      for(let i=0;i<110;i++) box(int(-50,48),int(-32,18),int(1,3),1,pick([grass[1],grass[3],grass[4]]));
      fence(-52,22,-8,22);fence(10,22,52,22);fence(-52,-34,-52,22);fence(52,-34,52,22);fence(-52,-34,52,-34);
      box(-3,-30,8,2,slate[1]);box(-2,-31,6,2,slate[3]);
      for(let i=0;i<n;i++) {
        const x=-46+(i%12)*8+(Math.floor(i/12)%2)*2,y=-17+Math.floor(i/12)*8+(rows<4?4:0);
        box(x,y,5,1,grass[3]);box(x,y-5,4,5,'#a3aaab');box(x+1,y-6,2,1,'#d3d7d0');box(x,y-5,1,4,'#d3d7d0');box(x+3,y-5,1,5,'#5f6770');
        if(winter) box(x,y-6,4,1,'#f4f9f6');else if(i%3===0) dot(x+4,y-1,i%2?'#ff8fa8':'#fff0c9');
      }
    }

    // Public works. The first argument is the size: 1, 2 at level three, 3 at level six.
    function irrigation(size) {
      const reachOf=[0,58,92,116][size];
      for(const [q,c] of [[9,wood],[7,'#34999c'],[3,'#85d4bf']]) {line(24,2,-58,2,c,q);line(-58,2,-58,14,c,q);line(-58,14,-58-reachOf*.3,14,c,q);}
      for(let i=0;i<5;i++) box(-54+(i*15+72-t*2.5)%74,3,5,1,'#d9fbf1');
      box(-49,-3,22,14,wood);for(let i=-48;i<-28;i+=5) box(i,-2,4,12,'#d69e56');
      wheel(32,0,[0,15,18,21][size],t/6);
      box(12,-18,3,26,wood);box(48,-18,3,26,wood);box(10,-20,44,4,wood);box(10,-20,44,1,'#eeab5d');
    }
    function nursery(size) {
      fence(-32,8,32,8);fence(32,8,32,-22);fence(-32,8,-32,-22);
      for(let j=0;j<size+1;j++) for(let i=0;i<5;i++) p.shift(-24+i*12,-16+j*10,()=>{poly(fir[0],-5,0,0,-11-size,6,0);poly(fir[3],-4,-1,0,-10-size,2,-1);box(-1,0,3,2,wood);});
      if(size>1) p.shift(44,4,()=>{box(-8,-13,17,14,ink);box(-7,-12,15,12,'#9fd4c9');box(-7,-12,15,2,'#e6fff8');for(let i=-7;i<8;i+=5) box(i,-12,1,12,pearl);});
    }
    function stoneworks(size) {
      p.shift(-8,-2,()=>house(size>1?26:20,18,'blue',true,8));
      for(let j=0;j<size+1;j++) for(let i=0;i<4;i++) {const x=-26+i*11+j*3,y=2+j*5;box(x,y,10,6,slate[0]);box(x,y,9,5,slate[2]);box(x,y,9,2,slate[4]);}
      if(size>1) {line(26,2,26,-34,wood,3);line(26,-32,44,-38,wood,2);line(44,-38,44,-16,ink);box(39,-16,10,7,slate[2]);box(39,-16,10,2,slate[4]);}
      if(size>2) {box(30,-9,18,12,ink);box(31,-8,16,10,'#7e4a29');smoke(39,-13);}
    }
    // The open side shows how much of the pantry is left.
    function granary(size,food) {
      const r=[0,15,18,21][size],h=[0,30,38,46][size];
      oval(3,0,r+7,6,SHADOW);
      for(const x of [-r+2,r-5]) box(x,-4,4,6,slate[1]);
      box(-r-1,-h,r*2+2,h-2,wood);
      for(let i=-r;i<r;i+=5) box(i,-h+1,4,h-4,i<0?'#d29045':'#b87a38');
      box(-r-1,-h+8,r*2+2,2,ink);box(-r-1,-10,r*2+2,2,ink);
      const w=r+3,H=h-17,x=-Math.floor(w/2);
      box(x-2,-h+10,w+4,H+2,ink);box(x,-h+11,w,H,'#3a2418');
      const full=Math.round(H*food/5);
      box(x,-h+11+H-full,w,full,'#d99b2d');
      for(let i=0;i<full*w/9;i++) box(x+int(0,w-2),-h+11+H-int(1,Math.max(1,full)),2,1,pick(['#ffd45e','#f0b63c','#b97a22']));
      if(full) box(x,-h+11+H-full,w,1,'#ffe48a');
      box(x+Math.floor(w/2),-h+11,1,H,wood);
      poly(wood,-r-7,-h+2,0,-h-r-3,r+8,-h+2);poly('#df582b',-r-4,-h+1,0,-h-r,r+5,-h+1);poly('#ff9743',-r-4,-h+1,0,-h-r,-4,-h+1);
      for(let i=3;i<r;i+=4) line(-i,-h-r+i,i,-h-r+i,'#a63c22');
      if(winter) poly('#eef5f3',-r+3,-h-4,0,-h-r-1,r-4,-h-5);
      if(food<=0) {box(r+4,-14,3,15,wood);box(r-1,-22,14,9,ink);box(r,-21,12,7,'#d8402c');box(r+5,-20,2,3,ivory);box(r+5,-16,2,1,ivory);}
      else for(let i=0;i<Math.min(food,4);i++) {const u=r+4+(i%2)*8,v=2-Math.floor(i/2)*6;oval(u,v-3,4,4,ink);oval(u,v-3,3,3,'#d9b173');box(u-1,v-8,3,2,plank);}
    }
    function bathhouse(size) {
      p.shift(-14,0,()=>house(size>2?32:24,20,'green',true,8));
      oval(24,2,19,7,slate[1]);oval(24,0,19,7,ivory);oval(24,0,16,5,'#55b9bc');for(let i=0;i<5;i++) box(14+i*4,-2+i%3,3,1,'#c9f4ee');
      if(size>1) for(const x of [8,38]) {box(x-1,-22,5,23,slate[1]);box(x,-22,3,22,cream);box(x-2,-24,7,3,cream);}
      if(size>1) box(5,-27,38,4,slate[4]);
      smoke(20,-6,1.4);smoke(29,-5,1.2);
    }
    function lighthouse(size) {
      if(size) for(let i=0;i<7+size*3;i++) p.shift(-10+i*6,14-i*3,()=>rock(2));
      const h=36+size*8;
      box(-8,-h,17,h+2,slate[0]);box(-7,-h,15,h,'#f4ead2');box(3,-h,5,h,'#cdbb9b');
      for(let i=6;i<h;i+=16) {box(-7,-i-6,15,7,'#c43826');box(3,-i-6,5,7,'#93261b');}
      box(-4,-11,8,12,ink);box(-3,-10,6,10,plank);box(-11,-h-2,23,3,ink);box(-10,-h-2,21,1,ivory);
      box(-7,-h-13,15,12,ink);box(-5,-h-12,11,9,gold);box(-1,-h-12,3,9,'#fff8e4');poly('#d24327',-10,-h-13,0,-h-24,11,-h-13);box(0,-h-28,1,5,ink);
      p.lamp(0,-h-7,54);
    }
    function site(done) {
      fence(-20,2,20,2);
      for(let i=0;i<=done;i++) box(-15+i*6,-4-i*2,5,5+i*2,i%2?slate[3]:slate[2]);
      for(const x of [-18,16]) {box(x,-26,3,28,wood);box(x,-26,1,28,'#eba754');}
      if(done>1) box(-18,-16,37,2,plank);if(done>3) box(-18,-25,37,2,plank);
      crate(-12,8);box(16,-36,1,12,wood);box(17,-36,9,6,gold);box(19,-34,4,2,'#d8402c');
    }
    function timber(n) {
      oval(4,2,18,4,SHADOW);
      for(let i=0;i<n;i++) for(let j=0;j<4-Math.min(3,i);j++) {
        const x=-13+j*8+i*4,y=-i*6;
        box(x,y-3,19,7,wood);box(x+4,y-3,15,2,'#d58a4b');box(x+4,y,15,1,'#7a4a2c');oval(x+1,y,4,3,wood);oval(x+1,y,3,2,'#e8a257');dot(x+1,y,'#8e4d2f');
      }
    }
    function stones(n) {
      oval(3,2,17,4,SHADOW);
      for(let i=0;i<n;i++) for(let j=0;j<4-Math.min(3,i);j++) {const x=-15+j*9+i*4,y=-i*6;box(x,y-5,9,7,slate[0]);box(x,y-5,8,6,slate[2+(i+j)%2]);box(x,y-5,8,2,slate[4]);}
    }
    function stall(color,shade,id) {
      oval(1,0,21,5,SHADOW);
      for(const x of [-16,14]) {box(x,-27,4,28,wood);box(x,-27,2,28,plank);}
      box(-18,-11,37,12,wood);box(-17,-10,35,10,plank);for(let i=-17;i<=17;i+=5) box(i,-9,1,9,wood);box(-18,-11,37,2,ivory);
      const goods=[['#92ae37','#dd4221','#ffd043'],['#d59a55','#f0c47d','#a5642f'],['#5da2d8','#9fd3ee','#3d7aa8'],['#d9739a','#8c62a8','#f5c3d6']][id%4];
      for(let i=-15;i<=13;i+=5) {box(i,-15,5,4,pick(goods));box(i,-15,3,1,'#fff3c4');}
      for(let i=0;i<8;i++) {
        const x=-20+i*5;
        poly(i%2?'#fff2c0':color,x+4,-33,x+9,-33,x+5,-21,x,-21);box(x,-21,5,3,i%2?'#e9b473':shade);box(x+1,-18,3,1,i%2?'#e9b473':shade);
      }
      box(-17,-34,40,2,wood);if(winter) box(-15,-36,37,2,'#f4f9f6');
      if(id%2) {box(23,-10,9,11,ink);box(24,-9,7,9,'#d9b173');box(24,-11,7,3,pick(goods));}
      p.lamp(0,-20,18);
    }
    function pavilion() {
      oval(0,2,24,9,'#0d324a55');box(-20,-6,41,8,wood);box(-19,-6,39,2,'#e0ab62');
      for(const x of [-18,-6,5,15]) {box(x,-26,4,22,ink);box(x+1,-26,2,22,plank);}
      poly(ink,-27,-24,0,-43,28,-24);poly('#23685a',-24,-25,0,-41,25,-25);poly('#7fa565',-24,-25,0,-41,-6,-25);box(-1,-47,3,5,gold);p.lamp(0,-18,26);
    }
    function hut() {
      oval(1,0,14,4,SHADOW);box(-10,-16,20,17,ink);box(-9,-15,18,15,plank);for(let i=-9;i<9;i+=4) box(i,-15,1,15,wood);
      box(-4,-11,8,12,ink);box(-3,-10,6,10,'#7c3f2f');poly(ink,-14,-15,0,-27,15,-15);poly('#eef5f3',-12,-16,0,-26,13,-16);poly('#c6d6da',2,-16,1,-25,12,-16);
      box(6,-13,3,4,gold);p.lamp(7,-11,14);smoke(5,-27,.8);
    }
    function boat(r,id) {
      const q=t%2,sail=id%3===1?['#e07a4b','#ffb27a']:['#e3ac67','#ffefb9'];
      oval(0,2,r+3,r*.24,'#0e4c6a');box(-r-3+q*2,4,r*2+4,1,'#8fdccf');
      poly(ink,-r,-r*.5,r,-r*.5,r*.68,1,-r*.6,1);poly('#9e582e',-r+2,-r*.45,r-2,-r*.45,r*.6,0,-r*.54,0);
      box(-r,-r*.5,r*2+1,3,wood);box(-r,-r*.5,r*2+1,1,'#ffbb6a');box(-1,-r*2.2,3,r*1.75,wood);
      poly(sail[0],3,-r*2.1,r*.92,-r*.62,3,-r*.62);poly(sail[1],3,-r*2.1,r*.74,-r*.68,3,-r*.68);poly('#ffdf9d',-2,-r*1.85,-r*.7,-r*.7,-2,-r*.74);
      if(r>16) {box(-1,-r*2.2-9,1,10,wood);poly('#ef5734',0,-r*2.2-9,11,-r*2.2-6+q,0,-r*2.2-3);}
    }
    function train(stage,steam) {
      if(stage<5&&steam) {
        for(const i of [-124,-84]) {
          box(i,-19,36,21,ink);box(i+1,-18,34,15,stage===3?'#9a3729':'#12858c');box(i+1,-21,34,4,slate[2]);box(i+1,-21,34,1,slate[4]);
          for(let j=4;j<32;j+=8) {box(i+j,-15,6,6,ivory);box(i+j,-15,6,2,'#fff8e4');} for(const j of [6,28]) {oval(i+j,2,3,3,ink);dot(i+j,2,slate[4]);} box(i+36,-3,5,2,ink);
        }
        box(-44,-28,19,30,ink);box(-45,-30,21,3,slate[2]);box(-41,-23,11,8,gold);box(-36,-23,1,8,ink);box(-26,-15,26,15,ink);box(-26,-14,25,4,slate[3]);
        box(-14,-27,8,13,ink);box(-16,-30,12,4,slate[1]);oval(-30,-1,5,5,ink);oval(-30,-1,3,3,'#ca352c');oval(-18,0,4,4,ink);oval(-8,0,4,4,ink);
        box(-34+t%2*3,-2,24,2,'#ca352c');poly('#ca352c',-1,-3,7,3,-1,3);p.lamp(0,-11,16);p.smoke(-10,-32,1.8);
      } else {
        poly(steel,-124,2,-124,-20,-22,-20,6,-5,6,2);poly(pearl,-123,-2,-123,-19,-23,-19,4,-5,4,-2);
        box(-123,-17,96,3,'#4dcddf');box(-123,-5,124,3,'#cf5238');for(let i=-119;i<-32;i+=10) box(i,-14,8,5,steel);
        for(const i of [-94,-60]) box(i,-19,1,19,steel);poly('#182945',-26,-15,-14,-15,0,-6,-20,-6);p.lamp(2,-4,20);
      }
    }
    function well() {
      oval(1,0,14,5,SHADOW);oval(0,-3,11,6,slate[0]);box(-11,-9,23,7,slate[2]);for(let i=-10;i<10;i+=6) box(i,-8+(i&2),5,3,pick([slate[3],slate[4]]));
      oval(0,-9,11,5,slate[4]);oval(0,-9,8,3,'#1b5a72');for(const x of [-11,9]) {box(x,-28,3,21,wood);box(x,-28,1,21,plank);}
      poly(ink,-17,-25,0,-37,18,-25);poly('#bd4826',-15,-26,0,-36,16,-26);poly('#ff9950',-15,-26,0,-36,-3,-26);box(-1,-25,2,12,'#d9b173');box(-3,-15,6,5,wood);
      if(winter) poly('#eef5f3',-10,-29,0,-37,8,-31);
    }
    function laundry(w,id) {
      const c=[['#d8402c','#fff3da','#5da2d8','#ffcf59'],['#8c62a8','#fff3da','#5fa345','#f0912f']][id%2];
      for(const x of [0,w]) {box(x-1,-22,3,23,wood);box(x-1,-22,1,23,plank);}
      line(0,-20,w,-20,'#f3e6c8');
      for(let i=0;i<Math.floor((w-4)/7);i++) {const s=[0,1,2][(t+i)%3];box(3+i*7,-19,6,9,c[i%4]);box(3+i*7+(s>1?1:0),-10,5,2+s%2,c[i%4]);box(3+i*7,-19,1,9,'#ffffff66');}
    }
    function sheep(id) {
      const eat=(t+id)%4<2;
      oval(0,0,8,2,SHADOW);for(const x of [-5,-2,2,5]) box(x,-4,2,5,ink);oval(0,-7,8,5,ink);oval(0,-7,7,4,'#efe7d2');for(let i=0;i<7;i++) box(int(-5,4),int(-10,-5),2,1,'#fffaf0');
      const y=eat?-3:-9;box(6,y-3,6,6,ink);box(7,y-2,4,4,'#4a3c3a');dot(9,y-1,'#fff');box(5,y-3,2,2,ink);
    }
    function hens(id) {
      for(let i=0;i<4;i++) {
        const x=-10+i*7,y=(i*5)%7-3,peck=(t+i+id)%4===0,c=i%2?'#fff3da':'#c77a3c';
        box(x-3,y-5,7,5,ink);box(x-2,y-4,5,3,c);box(x-3,y-6,2,3,c);box(x+2,y-(peck?3:7),3,4,ink);box(x+3,y-(peck?2:6),2,2,c);box(x+5,y-(peck?1:5),1,1,gold);box(x+3,y-(peck?3:7),1,1,'#d8402c');box(x,y,1,2,'#d99b2d');
      }
    }

    // Later eras: aqueducts, stone halls, mills, offices and the spaceport.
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

    function temple(x,y) {
      oval(x,y-2,37,7,SHADOW);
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
      for(const k of [-32,32]) {box(x+k-1,y-9,3,9,slate[1]);box(x+k-2,y-11,5,3,gold);p.lamp(x+k,y-10,20);}
      p.lamp(x,y-14,16);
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

    function tower(x,y,w,h) {
      const t=y-h,l=x-w,r=x+w;
      box(l,t,2*w+1,h,ink);box(l+1,t,2*w-1,h-2,'#ce9c63');
      box(l+1,t,w+2,h-2,'#f6d899');
      for(let i=0;i<h;i+=4) {
        box(l+int(1,w-3),t+i,3,1,'#e2b67a');box(x+int(2,w-3),t+i+1,2,1,'#b47d51');
      }
      box(l-1,t+11,w*2+3,3,wood);box(l-1,t+11,w*2+3,1,ivory);
      box(x-3,t+2,7,8,ink);box(x-2,t+3,5,6,'#966030');
      box(x-1,t+4,2,4,gold);box(x-2,t+7,4,1,gold);p.lamp(x,t+6,11);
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

    function factory(x,y,w) {
      oval(x+2,y,w/2+4,5,SHADOW);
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
      p.lamp(left+6,y-8,9);
    }

    function block(id,w,floors,glass=false) {
      const x=0,y=0;
      const l=x-Math.floor(w/2), h=floors*8+7, t=y-h;
      const light=glass?'#93d7e6':id%2?'#f5d4a4':'#d88556';
      const dark=glass?'#395679':id%2?'#bc8764':'#9e4636';
      const accent=['#a1d3e1','#7dafc5','#398eab','#93c2e8'][id%4];
      const glassShade=['#286cad','#327285','#317383','#485681'][id%4];
      oval(x+2,y,Math.ceil(w*.64),5,SHADOW);
      box(l-1,t,w+2,h+1,'#162942');box(l,t+1,w,h-2,dark);box(l,t,w-7,h-2,light);
      box(l-1,t-2,w+2,4,steel);box(l-1,t-2,w+2,2,pearl);
      if(glass&&id%2) {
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
          const lit=(id*3+i+j*3)%7<(glass?1:2);
          const pane=(i+j*2)%17<6?accent:glassShade;
          box(l+i,py,4,5,lit?'#ffbe59':glass?pane:'#334660');
          if(i>=w-9) box(l+i,py,4,5,'#0a173756');
          if(!glass) box(l+i+2,py,1,5,ink);
          box(l+i,py,4,1,lit?cream:glass?cyan:'#95b6cb');
          if(lit&&j%3===1) p.lamp(l+i+2,py+2,7);
        }
        if(glass) box(l,py+6,w,1,id%2?pearl:accent);
        else box(l+1,py+6,w-3,1,light);
      }
      box(l+w-6,t,6,h,'#21314766');box(l+w-7,t,1,h,steel);
      box(l,y-6,w,6,steel);
      box(x-4,y-7,9,7,ink);box(x-3,y-6,3,6,cyan);box(x+1,y-6,3,6,'#5591ad');
      box(x-6,y-9,13,2,glass?pearl:gold);
      if(floors>4&&id%3) {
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
      p.shift(-17,0,()=>block(1,25,4,true));p.shift(17,0,()=>block(1,25,4,true));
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
      p.lamp(x,y-33,13);
    }

    function solar(x,y) {
      poly(ink,x-1,y+1,x+3,y-10,x+21,y-10,x+18,y+1);
      for(let j=0;j<2;j++) for(let i=0;i<4;i++) {
        const u=x+3+i*4-j*2, v=y-9+j*4;
        box(u,v,4,4,'#6997bf');box(u,v+1,3,3,'#213f85');
      }
    }

    function utility(x,y) {
      box(x-1,y-21,3,22,ink);box(x,y-21,1,18,slate[3]);
      box(x-5,y-21,11,2,steel);box(x-5,y-21,11,1,slate[3]);
      box(x+3,y-19,4,3,ivory);box(x+4,y-17,2,2,gold);
      p.lamp(x+5,y-17,14);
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
      oval(x+1,y,11,2,SHADOW);box(x-9,y-6,19,6,ink);box(x-8,y-6,17,4,color);
      box(x-5,y-10,11,5,color);box(x-4,y-9,4,3,steel);box(x+1,y-9,4,3,steel);
      box(x+7,y-5,2,2,ivory);
      for(let i of [-5,5]) {oval(x+i,y-1,2,2,ink);dot(x+i,y-1,slate[4]);}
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
      oval(x,y,15,3,SHADOW);
      box(x-8,y-3,17,4,steel);box(x-6,y-8,12,6,slate[3]);box(x-3,y-15,6,10,steel);
      poly(steel,x-12,y-28,x+15,y-14,x+5,y-8,x-6,y-9,x-11,y-14);
      poly('#b0d2dc',x-12,y-28,x+13,y-14,x+4,y-10,x-6,y-11,x-10,y-15);
      line(x-12,y-28,x+13,y-14,pearl,2);
      line(x-11,y-28,x+7,y-31,steel);line(x+13,y-14,x+7,y-31,steel);
      line(x+1,y-20,x+7,y-31,steel);oval(x+7,y-31,2,2,pearl);
    }

    function spaceport(pads,flights) {
      const x=0,y=0;
      const red='#cf4633', navy='#182e49';
      oval(x,y,40,12,SHADOW);oval(x,y-2,39,12,steel);oval(x,y-4,37,11,'#9db7bb');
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
      p.lamp(x+23,y-105,9);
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
      // Gantry lights count finished sections. Runway lights count flights.
      box(33,-86,4,82,'#1b3542');for(let i=0;i<16;i++) box(34,-9-i*5,2,3,i<pads?'#62f2bf':'#688797');
      box(-25,5,50,6,steel);box(-25,5,50,1,pearl);for(let i=0;i<8;i++) box(-23+i*6,7,4,2,i<flights?cyan:'#19314c');
    }


    function fence(x,y,u,v) {
      const n=Math.ceil(Math.hypot(u-x,v-y)/7);
      line(x,y-3,u,v-3,wood,2);line(x,y-3,u,v-3,'#e8b969');
      for(let i=0;i<=n;i++) {
        const px=x+(u-x)*i/n,py=y+(v-y)*i/n;
        box(px-1,py-5,3,7,wood);box(px-1,py-4,1,5,plank);
        box(px-1,py-5,2,1,ivory);
      }
    }


    function pennant(x,y,n=10) {
      box(x,y,1,n,wood);dot(x,y-1,ivory);
      poly('#ac3225',x+1,y,x+7,y+1,x+12,y,x+10,y+3,x+12,y+6,x+6,y+5,x+1,y+6);
      box(x+1,y,5,3,'#ef5734');box(x+3,y+1,2,2,ivory);
    }

    function crate(x,y) {
      box(x,y-8,10,9,wood);box(x+1,y-7,8,6,'#be7739');
      line(x+1,y-1,x+7,y-7,wood);box(x+1,y-7,8,1,'#eca452');
      box(x+1,y-7,1,6,'#eca452');
    }

    function barrel(x,y) {
      oval(x+2,y,5,2,SHADOW);
      box(x-4,y-7,9,7,ink);box(x-3,y-8,7,9,wood);
      box(x-2,y-7,4,7,plank);box(x-3,y-5,7,1,slate[1]);box(x-3,y-2,7,1,slate[1]);
      oval(x,y-8,3,1,'#e7a352');box(x-1,y-8,3,1,wood);
    }

    function cart(x,y,ore=false) {
      oval(x,y+1,11,2,SHADOW);
      line(x,y-4,x+15,y-2,wood,2);
      if (ore) {
        p.shift(x,y-6,()=>rock(0));p.shift(x-5,y-6,()=>rock(3));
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
    const kit = {house,cottageHall,hall,temple:()=>temple(0,0),keep:()=>keep(0,0),cityHall:()=>cityHall(0,0),fountain,windmill,watermill,turbine,
      factory:w=>factory(0,0,w),block:(w,floors,glass,id)=>block(id,w,floors,glass),tree,pine,fruitTree,palm,deadTree,bush,reeds,rock,flowers,patch,tallGrass,
      cliff,cone,falls,ledge,mine,bridge,parapet,deck,field,tracks,hole,memorial,irrigation,nursery,stoneworks,granary,bathhouse,lighthouse,
      site,timber,stones,stall,pavilion,hut,boat,steamship:()=>steamship(0,0),train,arches:(n,h)=>arches(0,0,n,h),
      rampart:(w,h,side)=>{wall(side<0?-w:0,0,w,h);tower(side>0?w-6:side<0?-w+8:-7,0,8,h+10);},
      dish:()=>dish(0,0),powerGrid:q=>powerGrid(...q),car:c=>car(0,0,c),solar:()=>solar(0,0),spaceport,well,laundry,sheep,hens};
    kit.grass=grass;kit.earth=earth;kit.slate=slate;
    kit.frame=n=>{t=n;};
    return kit;
  };
})();
