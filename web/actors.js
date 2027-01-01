// How residents look on the map and what their recorded action looks like.
(() => {
  const POSES = {
    dedicate:'vote', housing:"hammer", garden:"pick", pot:"care", water:"care", cultivate:"pick", reap:"pick", hunt:"scout", adopt:"care", tame:"care", feed_animal:"care", play:"care", haul:"chop", release_animal:"stand", pickpocket:"talk", court_motion:"vote", defend:"talk", uphold:"vote", dismiss:"vote",
    harvest: 'pick', forage: 'pick', tend: 'pick', restore: 'pick', fish: 'fish', log: 'chop', mine: 'mine',
    build: 'hammer', develop: 'hammer', found: 'hammer', craft: 'hammer', apply: 'hammer', smelt: 'hammer',
    fabricate: 'hammer', assemble: 'hammer', generate: 'hammer', launch: 'hammer',
    talk: 'talk', seek: 'talk', visit: 'talk', call: 'talk', share: 'talk', trade: 'talk', steal: 'talk',
    vote: 'vote', propose: 'vote', support: 'vote', oppose: 'vote', rename: 'vote',
    study: 'read', explore: 'read', learn: 'read', survey: 'scout',
    rest: 'rest', raise: 'care', migrate: 'stand', arrival: 'stand', birth: 'stand',
  };
  // Which ground suits the work. Everything else happens in the open.
  const WORK = {harvest: 'harvest', forage: 'harvest', restore: 'harvest', tend: 'harvest', fish: 'fish', log: 'log', mine: 'mine',
    build: 'build', develop: 'build', found: 'build', apply: 'build', assemble: 'build'};
  const ICONS = {harvest: 'fruit', forage: 'fruit', tend: 'fruit', restore: 'leaf', fish: 'fish', log: 'axe', mine: 'pick',
    build: 'hammer', develop: 'hammer', found: 'flag', craft: 'hammer', apply: 'gear', smelt: 'gear', fabricate: 'gear',
    assemble: 'gear', generate: 'gear', launch: 'gear', talk: 'speech', seek: 'speech', visit: 'boot', call: 'bowl', share: 'gift',
    trade: 'coin', steal: 'mask', vote: 'ballot', propose: 'ballot', support: 'ballot', oppose: 'ballot', rename: 'ballot',
    study: 'book', explore: 'book', learn: 'book', survey: 'glass', migrate: 'boot', rest: 'sleep', raise: 'heart'};
  const pose = (action, worked = true) => worked ? POSES[action] || 'stand' : 'wait';

  // The effect text is the record of what happened. An applicant for a town job may
  // have been turned away, or may have done their named fallback instead.
  function outcome({action, effect}) {
    const text = String(effect || ''), fallback = /Fallback ([a-z]+): /.exec(text);
    if (fallback) action = fallback[1];
    const worked = !(action === 'tend' && text && !/\bProduced \d/.test(text));
    const partner = /^(?:.*?: )?.+? spoke to (.+?)\. /.exec(text + ' ');
    return {action, worked, partner: partner && POSES[action] === 'talk' ? partner[1] : null};
  }

  const mix = (a, b, t) => '#' + [16, 8, 0].map(s => {
    const u = (Pixels.rgb(a) >> s) & 255, v = (Pixels.rgb(b) >> s) & 255;
    return Math.round(u + (v - u) * t).toString(16).padStart(2, '0');
  }).join('');
  const INK = '#1a1a26', WHITE = '#fff1ce', GOLD = '#ffcf59', WOOD = '#6b3f28', IRON = '#c7d3d8';
  const TROUSERS = [['#2c2d47', '#454a6b'], ['#4a3528', '#6b4d37'], ['#2c4038', '#456150'], ['#40303f', '#604a5a']];
  const FRAMES = {walk: 4, pick: 2, fish: 2, chop: 3, mine: 3, hammer: 2, talk: 2, vote: 2, read: 2, scout: 2, rest: 2, care: 2, wait: 2, stand: 1, cradle: 2};

  // Feet stand on 0,0 and the person faces right.
  function figure(p, person, pose, frame) {
    if (pose === 'cradle') return cradle(p, person, frame);
    const {skin, hair, cloth, cut, beard, hat, cap, long, id} = look(person);
    const pale = person.condition === 'Critical' ? .5 : person.condition === 'Ill' ? .32 : 0;
    const [, s1, s2, s3] = pale ? skin.map(c => mix(c, '#c2d0b4', pale)) : skin;
    const suit = person.town === 'Orbit' && ['#33425e', '#7f95b3', '#c5d3e2', '#ffffff'];
    const [, h1, h2, h3] = hair, [c0, c1, c2, c3] = suit ? suit : pale ? cloth.map(c => mix(c, '#7d8890', pale * .6)) : cloth;
    const [t0, t1] = TROUSERS[id % 4], child = person.age !== undefined && person.age < 13;
    const r = (c, x, y, w = 1, h = 1) => p.box(x, y, w, h, c);
    const step = pose === 'walk' ? [0, 1, 0, -1][frame] : 0, sitting = pose === 'rest';
    const bend = pose === 'pick' && frame ? 2 : 0, legs = child ? 3 : 6;
    const up = (sitting ? 4 : 0) - (step ? 1 : 0) + bend;     // how far the body drops
    const T = -legs - 8 + up, Y = T - 9;                      // shoulder line, top of the head
    // Legs and boots.
    if (sitting) {
      r(INK, -4, -4, 11, 4); r(t0, -3, -3, 8, 2); r(t1, -3, -3, 7); r(INK, 6, -5, 3, 5); r('#8a5a3c', 6, -4, 2, 3);
    } else {
      const a = step * 2;
      r(INK, -4 + a, -legs - 1, 4, legs + 1); r(INK, 1 - a, -legs - 1, 4, legs + 1);
      r(t0, -3 + a, -legs - 1, 2, legs - 1); r(t1, 2 - a, -legs - 1, 2, legs - 1);
      r('#8a5a3c', -3 + a, -2, 3); r('#8a5a3c', 2 - a, -2, 3);
    }
    if (long) { r(INK, -7, Y + 5, 4, 11); r(h1, -6, Y + 5, 3, 9); r(h2, -6, Y + 6, 1, 6); }
    // Tunic, collar and belt.
    r(INK, -6, T, 12, 9); r(INK, -5, T - 1, 10, 11);
    r(c1, -5, T, 10, 8); r(c2, -3, T, 7, 7); r(c3, -1, T, 4, 2); r(c1, -5, T + 5, 10); r(GOLD, 0, T + 5, 2);
    if (id % 3 === 0) r(c3, -3, T + 3, 6); else if (id % 3 === 1) { r(WHITE, -1, T + 1, 1, 4); }
    r(c0, -5, T + 7, 10);
    // The far arm, then the near arm with whatever it holds.
    const hand = (x, y) => { r(INK, x - 1, y - 1, 4, 4); r(s2, x, y, 2, 2); };
    const sleeve = (x, y, u, v) => { p.line(x, y, u, v, INK, 4); p.line(x, y, u, v, c1, 2); };
    const swing = pose === 'walk' ? step : 0;
    if (!['talk', 'vote', 'read', 'scout'].includes(pose)) { sleeve(-6 - swing, T + 2, -7 - swing, T + 5); hand(-7 - swing, T + 6); }
    if (pose === 'stand' || pose === 'walk' || pose === 'care') { sleeve(4 + swing, T + 2, 5 + swing, T + 5); hand(5 + swing, T + 6); }
    if (pose === 'wait') { r(INK, -4, T + 2, 10, 4); r(c2, -3, T + 3, 8, 2); r(s2, 4, T + 3, 2, 2); }
    if (pose === 'rest') { sleeve(3, T + 3, 5, T + 6); hand(6, T + 6); }
    if (pose === 'pick') {
      sleeve(4, T + 2, 7, T + (frame ? 7 : 0)); hand(8, T + (frame ? 8 : -1));
      r(INK, 8, -6, 9, 6); r('#b5793c', 9, -5, 7, 4); r('#e6ab5b', 9, -5, 7); r('#8a5228', 9, -3, 7);
      if (frame) { r('#d8402c', 10, -7, 2, 2); r('#e9b23c', 13, -7, 2, 2); } else r('#d8402c', 10, T - 3, 2, 2);
    }
    if (pose === 'fish') {
      sleeve(4, T + 2, 7, T + 4); hand(8, T + 4);
      p.line(8, T + 5, 19, T - 5 - frame, INK, 2); p.line(8, T + 4, 19, T - 5 - frame, '#c78b4c');
      p.line(19, T - 5 - frame, 20, 2 + frame, '#e8f3ee99'); r('#e2462e', 19, 2 + frame, 2, 2);
    }
    const tool = (raised, head) => {
      const [x, y, u, v] = raised ? [6, T + 1, 3, T - 9] : [8, T + 5, 17, T + 7];
      sleeve(4, T + 2, x - 1, y + 1);
      p.line(x, y, u, v, INK, 3); p.line(x, y, u, v, '#b5793c', 1);
      if (head === 'axe') { r(INK, u - 1, v - 2, 7, 6); r(IRON, u, v - 1, 5, 4); r('#ffffff', u + 4, v - 1, 1, 4); }
      else if (head === 'pick') { if (raised) { p.line(u - 6, v + 2, u + 1, v - 2, INK, 3); p.line(u, v - 2, u + 6, v + 1, INK, 3); p.line(u - 5, v + 2, u + 1, v - 1, IRON); p.line(u + 1, v - 1, u + 6, v + 2, IRON); }
        else { p.line(u, v - 7, u + 2, v, INK, 3); p.line(u + 2, v, u, v + 6, INK, 3); p.line(u + 1, v - 6, u + 3, v, IRON); p.line(u + 3, v, u + 1, v + 6, IRON); } }
      else { r(INK, u - 2, v - 2, 7, 6); r('#8b98a0', u - 1, v - 1, 5, 4); r(IRON, u - 1, v - 1, 5); }
      hand(x, y);
    };
    if (pose === 'chop' || pose === 'mine') tool(frame < 2, pose === 'chop' ? 'axe' : 'pick');
    if (pose === 'hammer') tool(!frame, 'hammer');
    if (pose === 'talk') {
      sleeve(-6, T + 2, -7, T + 5); hand(-7, T + 6);
      sleeve(4, T + 3, 8, T + (frame ? 2 : 4)); hand(8, T + (frame ? 0 : 3));
    }
    if (pose === 'vote') {
      sleeve(-6, T + 2, -7, T + 5); hand(-7, T + 6);
      sleeve(5, T + 1, 7, T - 5); hand(7, T - 7 - frame);
      r(INK, 5, T - 15 - frame, 8, 8); r('#fff8e4', 6, T - 14 - frame, 6, 6); r('#d8402c', 7, T - 12 - frame, 4); r('#8d8b86', 7, T - 10 - frame, 3);
    }
    if (pose === 'read') {
      sleeve(-6, T + 2, -2, T + 5); sleeve(5, T + 2, 5, T + 5);
      r(INK, -3, T + 1, 12, 8); r('#9c3a2b', -2, T + 2, 10, 6); r('#fff8e4', -1, T + 2, 4, 5); r('#fff8e4', 4, T + 2, 3 + frame % 2, 5);
      r('#a9a08d', 0, T + 3, 2); r('#a9a08d', 0, T + 5, 2); r('#a9a08d', 5, T + 3, 2);
    }
    if (pose === 'scout') { sleeve(-6, T + 2, -7, T + 5); hand(-7, T + 6); sleeve(5, T + 1, 7, T - 2); }
    // Head, face, hair and hat.
    r(INK, -5, Y, 11, 10); r(INK, -6, Y + 2, 13, 6);
    r(s1, -4, Y + 3, 10, 6); r(s2, -2, Y + 3, 8, 5); r(s3, 1, Y + 4, 4, 2); r(s2, -5, Y + 5, 1, 2);
    const shut = sitting && frame || pose === 'rest';
    for (const x of [0, 4]) if (shut) r(INK, x, Y + 6, 2); else r(INK, x, Y + 5, 1, 2);
    if (pale) { r('#7f8f86', 0, Y + 7); r('#7f8f86', 4, Y + 7); } else r(mix(s1, '#e0593f', .35), 5, Y + 7);
    if (beard && !child) { r(h1, -2, Y + 7, 8, 3); r(h2, 0, Y + 8, 5); } else r(s1, 2, Y + 8, 2);
    r(h1, -5, Y + 1, 11, 3); r(h1, -5, Y + 3, 3, 4); r(h2, -4, Y, 9, 3); r(h3, -2, Y, 5); r(h3, -3, Y + 1, 2);
    if (cut % 3 === 0) r(h2, 0, Y + 3, 4); else if (cut % 3 === 1) { r(h1, 4, Y + 3, 2, 2); r(h2, -2, Y + 3, 3); }
    if (cut === 7) { r(INK, -5, Y - 3, 6, 4); r(h2, -4, Y - 2, 4, 3); r(h3, -3, Y - 2, 2); }
    if ([2, 5].includes(cut)) for (const x of [-5, -1, 3]) { r(INK, x, Y - 1, 3); r(h2, x, Y, 3); }
    if (hat) {
      r(INK, -4, Y - 3, 9, 4); r('#f2ae45', -3, Y - 2, 7, 3); r('#ffe081', -2, Y - 2, 4); r(c1, -3, Y, 7);
      r(INK, -8, Y + 1, 17, 3); r('#f2ae45', -7, Y + 1, 15, 2); r('#ffe081', -5, Y + 1, 9);
    } else if (cap) { r(INK, -5, Y - 2, 11, 4); r(c2, -4, Y - 1, 9, 3); r(c3, -3, Y - 1, 5); r(INK, 5, Y + 1, 4, 2); r(c1, 5, Y + 1, 3); }
    if (suit) { // A clear helmet.
      r('#8fdcf0aa', -6, Y - 2, 13); r('#8fdcf0aa', -7, Y - 1, 1, 10); r('#8fdcf0aa', 7, Y - 1, 1, 10); r('#ffffffcc', 4, Y, 2, 2); r('#c5d3e2', -6, Y + 9, 13, 2);
    }
    if (pose === 'scout') { r(INK, 5, Y + 3, 9, 5); r('#b5793c', 6, Y + 4, 4, 3); r(GOLD, 10, Y + 4, 3, 3); hand(7, Y + 7); }
    if (pose === 'care') { // A small child stands alongside.
      const k = 9;
      r(INK, k - 1, -12 - frame, 7, 12 + frame); r(s2, k, -11 - frame, 5, 5); r(h2, k, -12 - frame, 5, 2); r(INK, k + 1, -8 - frame); r(INK, k + 3, -8 - frame);
      r(c3, k, -6 - frame, 5, 4); r(t0, k, -2, 2, 2); r(t0, k + 3, -2, 2, 2);
    }
    p.oval(0, 0, child ? 5 : 7, 2, Pixels.SHADOW);
  }

  // 9 by 9 bitmaps. Letters pick from one small palette.
  const TONES = {i: INK, w: '#fff8e4', r: '#e2462e', o: '#f0912f', y: '#ffcf59', g: '#5fa345', d: '#2f6b3b', b: '#5da2d8', n: '#2f5f95', t: '#b5793c', s: '#c7d3d8', a: '#7c8a93', p: '#d9739a'};
  const ART = {
    fruit: '....g....|...gt....|..rrtrr..|.rrrrrrr.|.rwrrrrr.|.rwrrrrr.|.rrrrrrr.|..rrrrr..|...r.r...',
    leaf: '......gg.|...gggdg.|..gggdgg.|.gggdggg.|.ggdgggg.|.gdgggg..|.dgggg...|.t.......|t........',
    fish: '.........|...bbb...|..bbbbb.b|.bibbbbbb|.bbbbbbbb|.bbbbbb.b|..nnnn...|.........|.........',
    axe: '...ss....|..sssst..|..sssst..|...sstt..|.....tt..|....tt...|...tt....|..tt.....|.tt......',
    pick: '..ssss...|.s..tss..|....tt.s.|....tt..s|...tt...s|...tt....|..tt.....|..tt.....|.tt......',
    hammer: '.aaaaaa..|.assssa..|.aaaaaa..|...tt....|...tt....|...tt....|...tt....|...tt....|...tt....',
    flag: '.trrr....|.trrrrrr.|.trrrrrr.|.trrrrr..|.t...rrr.|.t.......|.t.......|.t.......|ttt......',
    gear: '...aa....|.a.ss.a..|..ssss...|assiiss.a|asi..isa.|assiiss.a|..ssss...|.a.ss.a..|...aa....',
    speech: '.........|.........|.........|.ii.ii.ii|.ii.ii.ii|.........|.........|.........|.........',
    boot: '..ttt....|..ttt....|..ttt....|..ttt....|..tttt...|..ttttttt|..ttttttt|..iiiiiii|.........',
    bowl: '.........|.........|.........|wwwwwwwww|.bbbbbbb.|.nbbbbbn.|..nnnnn..|...nnn...|.........',
    gift: '..rr.rr..|...rrr...|yyyyryyyy|yyyyryyyy|.yyyryyy.|.oyyryyo.|.oyyryyo.|.ooorooo.|.........',
    coin: '...yyy...|..yyyyy..|.yywyyyo.|.ywyooyo.|.yyyoyyo.|.yyyoyyo.|..yooyo..|...ooo...|.........',
    mask: '.........|iiiiiiiii|iiiiiiiii|iwwiiiwwi|iiwiiiwii|iiiiiiiii|.iii.iii.|.........|.........',
    ballot: '..wwwww..|..wrrrw..|..wwwww..|..waaaw..|ttttttttt|tiiiiiiit|ttttttttt|ttttttttt|.........',
    book: '.........|.www.www.|rwwwiwwwr|rwaaiaawr|rwwwiwwwr|rwaaiaawr|rwwwiwwwr|rrrrirrrr|.........',
    glass: '......yy.|.....yyyy|....ttyy.|...ttt...|..ttt....|.yyt.....|yyy......|.y.......|.........',
    sleep: '.wwwww...|....w....|...w.....|..wwwww..|.......ww|..www.w..|....w.ww.|...w.....|..www....',
    heart: '.pp...pp.|pwpp.pppp|pwppppppp|ppppppppp|.ppppppp.|..ppppp..|...ppp...|....p....|.........',
    hungry: '.........|.........|ooooooooo|oiiiiiiio|.oiiiiio.|.toooot..|..tttt...|.........|.........',
    ill: '....b....|....b....|...bbb...|...bbb...|..bbwbb..|..bwbbb..|..bbbbb..|...nnn...|.........',
    critical: '.rr...rr.|rrrr.rrrr|rrrwiwrrr|rrrwwwrrr|.rrrwrrr.|..rrwrr..|...rrr...|....r....|.........',
    star: '....y....|....y....|...ywy...|yyywwyyyy|.yywyyyo.|..yyyyo..|..yyoyy..|.yo...oy.|.........',
  };
  const NEEDS = {Hungry: 'hungry', Malnourished: 'hungry', Ill: 'ill', Critical: 'critical'};
  // A newborn's first turn: a rocking cradle with a ribbon on the hood.
  function cradle(p, person, frame) {
    const {skin, cloth} = look(person), tilt = frame ? 1 : 0, r = (c, x, y, w = 1, h = 1) => p.box(x, y, w, h, c);
    r(INK, -10, -2, 20, 2); r(WOOD, -9 + tilt, -2, 17, 1);
    r(INK, -10, -9, 20, 8); r(WOOD, -9, -8, 18, 6); r('#a06a42', -9, -8, 18, 2); for (let x = -7; x < 8; x += 4) r('#8a5a3c', x, -6, 1, 4);
    r(INK, -10, -15, 8, 7); r('#a06a42', -9, -14, 6, 6); r('#c98d58', -9, -14, 6, 1);
    r(skin[2], -4, -11, 4, 3); r(skin[3], -4, -11, 4, 1); r(INK, -2, -10);
    r(WHITE, 0, -10, 8, 3); r(cloth[2], 0, -9, 8, 2); r(cloth[3], 0, -9, 8);
    r('#f28ba8', -9, -18, 3, 3); r('#f28ba8', -5, -18, 3, 3); r('#ffd0dc', -9, -18); r('#ffd0dc', -5, -18); r('#d9587d', -6, -17, 1, 2); r('#d9587d', -7, -15, 1, 3); r('#d9587d', -5, -15, 1, 3);
  }
  function badge(p, name, bubble) {
    if (bubble) {
      p.box(-7, -16, 15, 14, INK); p.box(-6, -17, 13, 16, INK); p.box(-6, -15, 13, 12, name === 'speech' ? '#fff8e4' : '#33404f'); p.box(-1, -2, 3, 2, INK);
    }
    const rows = ART[name].split('|');
    for (let pass = bubble ? 1 : 0; pass < 2; pass++) rows.forEach((row, y) => [...row].forEach((c, x) => {
      if (c === '.') return;
      if (!pass) p.box(x - 5, y - 15, 3, 3, INK); else p.box(x - 4, y - 14, 1, 1, TONES[c]);
    }));
  }
  globalThis.Actors = {POSES, WORK, ICONS, NEEDS, FRAMES, ART, pose, outcome, figure, badge};
})();
