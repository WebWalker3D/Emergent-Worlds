// Paints a town once, then draws the moving view over it. Works in a page or a worker.
(() => {
  const {random, noise, surface, pen, Sheet, finish, rgb} = Pixels;
  const LIGHT = {Morning: [255, 248, 236, 0], Afternoon: [255, 255, 255, 0], Evening: [255, 214, 180, .55], Night: [92, 112, 186, 1]};
  const WALKERS = {}; // residents' sprites by appearance, pose and frame

  function* paintTown(plan, world = {}) {
    const {w: W, h: H, water, road, lava, ice, era, biome, season, winter} = plan;
    const known = world.civ?.known, brush = pen();
    const has = (tech, stage) => plan.tier >= stage && (known ? Object.hasOwn(known, tech) : era >= stage);
    const kit = Kit(brush, {era, biome, season, winter, has});
    const backdrop = surface(W, H), ctx = backdrop.getContext('2d', {alpha: false});
    const image = ctx.createImageData(W, H), data = image.data;
    const tones = list => list.map(rgb);
    const grass = tones(kit.grass), earth = tones(kit.earth), rand = random(8821);
    const sea = tones(biome === 'Coast' ? ['#e9fbe0', '#8fe8d2', '#4fd0c4', '#2fb4bb', '#2397b2', '#1b7ba3', '#176a96'] :
      ['#dff3d2', '#7fd9c4', '#3fb3ad', '#2795a7', '#2180a1', '#1c7198', '#18648d']);
    const bank = tones(biome === 'Coast' ? ['#f3dc9c', '#e3bf73', '#cda25a'] : biome === 'Volcano' ? ['#1d181d', '#2b2329', '#3a2e31'] :
      winter ? ['#f2f8f6', '#b7cbd0', '#7d929c'] : ['#4e4534', '#89562e', '#b17b43']);
    const glow = tones(['#fff0a0', '#ffc23c', '#ff8a24', '#e2431c', '#9c2518', '#3a1c1e']), frost = tones(['#eef8f9', '#dcedf1', '#cbe2ea', '#b7d5e0', '#97bfd0']);
    if (plan.soil < 3) grass.splice(0, 5, ...tones(['#a99a55', '#9c8b4b', '#b8a861', '#85733d', '#cbbb74']));
    const paving = tones(['#c9cdbd', '#adb7b6', '#a3adad', '#bac2bc']), plaza = era >= 4 && new Uint8Array(W * H);
    if (plaza) for (const [cx, cy, rx, ry] of Object.values(plan.places))
      for (let y = Math.max(0, cy - ry); y < Math.min(H, cy + ry); y++) {
        const half = Math.round(rx * Math.sqrt(1 - ((y - cy) / ry) ** 2));
        for (let x = Math.max(0, cx - half); x < Math.min(W, cx + half); x++) plaza[y * W + x] = 1;
      }
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const i = y * W + x, d = water[i], r = road[i], fine = noise(x, y, 3) - .5;
        let c;
        if (lava && lava[i] > -5) {
          const k = lava[i] + fine * 4 + (noise(x, y * .6, 9) - .5) * 7;
          c = glow[k > 7 ? 0 : k > 4 ? 1 : k > 1.5 ? 2 : k > -.5 ? 3 : k > -2.5 ? 4 : 5];
        } else if (ice && ice[i] > -3) {
          const k = ice[i] + fine * 3, crack = Math.abs(noise(x + 40, y, 31) - noise(x, y + 90, 23));
          c = frost[k < 1 ? 0 : crack < .012 && k > 6 ? 4 : noise(x * .5, y, 13) > .56 ? 1 : noise(x, y, 7) > .62 ? 3 : 2];
        } else if (d > 0) {
          const k = d + fine * 5 + (noise(x, y * 2.2, 11) - .5) * 5;
          c = sea[d < 1.3 ? 0 : k < 3 ? 1 : k < 6.5 ? 2 : k < 12 ? 3 : k < 22 ? 4 : k < 40 ? 5 : 6];
        } else if (d > -5 - (biome === 'Coast' ? 9 : 0)) {
          c = bank[d > -1.6 ? 0 : d + fine * 4 > (biome === 'Coast' ? -8 : -3.4) ? 1 : 2];
        } else if (r > 0) {
          const k = noise(x, y, 5) * .55 + noise(x, y, 19) * .45 + fine * .3;
          if (plaza && plaza[i]) c = paving[y % 7 === 0 || (x + (Math.floor(y / 7) % 2) * 6) % 13 === 0 ? 2 : r < 3 ? 0 : k > .62 ? 3 : 1];
          else if (era >= 4) c = r < 1.6 ? earth[1] : earth[k > .62 ? 4 : 3];
          else c = r < 1.8 ? earth[1] : earth[k > .7 ? 4 : k > .38 ? 3 : k > .24 ? 2 : 1];
        } else if (r > -1.7 && era < 4) c = fine > 0 ? earth[0] : grass[3];
        else {
          const k = noise(x, y, 27) * .5 + noise(x + 500, y, 10) * .34 + fine * .26 + .13;
          c = grass[k > .64 ? 2 : k > .4 ? 0 : k > .27 ? 1 : 3];
        }
        const n = i * 4;
        data[n] = c >> 16; data[n + 1] = (c >> 8) & 255; data[n + 2] = c & 255; data[n + 3] = 255;
      }
      if (y % 20 === 19) yield;
    }
    // Tufts, pebbles and small flowers go straight into the pixels.
    const put = (x, y, c) => {
      if (x < 0 || y < 0 || x >= W || y >= H) return;
      const n = (y * W + x) * 4;
      data[n] = c >> 16; data[n + 1] = (c >> 8) & 255; data[n + 2] = c & 255;
    };
    const petals = tones(['#ffcf59', '#fff3d5', '#fff3d5', '#f39a63', '#f5a3c0']);
    for (let i = 0; i < 15000; i++) {
      const x = Math.floor(rand() * W), y = Math.floor(rand() * H), n = y * W + x;
      if (water[n] > -6 || lava?.[n] > -6 || ice?.[n] > -4) continue;
      if (road[n] > 1) {
        if (plaza) continue;
        const c = earth[Math.floor(rand() * 5)];
        for (let k = 0; k < 1 + rand() * 3; k++) put(x + k, y, c);
      } else if (road[n] < -2) {
        put(x, y, grass[3]); put(x - 1, y - 1, grass[3]); put(x - 1, y - 2, grass[4]); put(x + 1, y - 1, grass[3]);
        if (i % 23 === 0 && !winter && biome !== 'Volcano') { const c = petals[i % 5]; put(x + 1, y - 3, c); put(x, y - 3, c); }
      }
    }
    ctx.putImageData(image, 0, 0);
    yield;

    const smokes = [], lamps = [], sheet = new Sheet(), sprites = new Map(), props = [], movers = [], shades = [];
    const gather = (marks, x, y) => {
      for (const [u, v, r] of marks.lamps) lamps.push([Math.round(x + u), Math.round(y + v), r]);
      for (const [u, v, r] of marks.smokes) smokes.push([x + u, y + v, r]);
    };
    if (era >= 4) {
      brush.on(ctx);
      for (const [, ...q] of plan.layout.roads) for (let i = 0; i + 3 < q.length; i += 2) {
        const [x, y, u, v] = q.slice(i, i + 4), n = Math.hypot(u - x, v - y);
        for (let k = 0; k < n - 6; k += 13) {
          const a = x + (u - x) * k / n, b = y + (v - y) * k / n, m = Math.round(b) * W + Math.round(a);
          if (road[m] > 3 && water[m] < -6 && !plaza[m]) brush.line(a, b, x + (u - x) * (k + 6) / n, y + (v - y) * (k + 6) / n, '#ffe4a3');
        }
      }
    }
    for (const prop of plan.props) if (prop.floor) {
      brush.on(ctx, prop.x, prop.y, {seed: prop.seed || (prop.x * 31 + prop.y) % 9973, scale: prop.scale});
      kit[prop.k](...prop.a);
      for (const [x, y, w, h] of brush.marks().shades) shades.push([prop.x + x, prop.y + y, w, h]);
      gather(brush.marks(), prop.x, prop.y);
      if (!['flowers', 'tallGrass', 'patch'].includes(prop.k)) yield;
    }
    let painted = 0;
    const sprite = (prop, frame = 0, flip = !!prop.flip) => {
      const key = [prop.k, prop.a.join(), prop.scale || 1, flip, prop.seed || 0, frame].join('|');
      if (!sprites.has(key)) {
        kit.frame(frame);
        painted++;
        sprites.set(key, brush.stamp(sheet, () => kit[prop.k](...prop.a), {scale: prop.scale, flip, seed: prop.seed || 7 + prop.a.length * 13 + (+prop.a[0] || 0)}));
      }
      return sprites.get(key);
    };
    for (const prop of plan.props) if (!prop.floor) {
      const {x, y} = prop, frames = [], before = painted;
      for (let i = 0; i < (prop.moves || 1); i++) {
        frames.push(sprite(prop, i));
        if (painted % 3 === 2) yield;
      }
      const first = frames[0];
      if (!prop.drive && !prop.run) for (const [u, v, w, h] of first.shades) shades.push([x + u, y + v, w, h]);
      if (prop.moves) {
        const item = {...prop, frames, back: prop.drive && [sprite(prop, 0, true)]};
        if (prop.k === 'train') item.smoke = first.smokes, item.first = first;
        else gather(first, x, y);
        if (prop.drive) {
          item.length = 0; item.legs = [];
          for (let i = 1; i + 3 < prop.drive.length; i += 2) {
            const [a, b, c, d] = prop.drive.slice(i, i + 4), n = Math.hypot(c - a, d - b);
            item.legs.push([a, b, c, d, n]); item.length += n;
          }
        }
        movers.push(item);
      } else {
        gather(first, x, y);
        props.push({x: x + first.ox, y: y + first.oy, base: y, s: first, sway: prop.sway});
      }
      if (painted > before) yield;
    }
    // Every shadow is one even tone, however many overlap.
    const shade = surface(W, H), dark = shade.getContext('2d');
    brush.on(dark);
    for (const [x, y, w, h] of shades) brush.oval(x, y, w, h, '#12263a');
    ctx.globalAlpha = .33;
    ctx.drawImage(shade, 0, 0);
    ctx.globalAlpha = 1;
    yield;
    for (const p of props) ctx.drawImage(p.s.page, p.s.sx, p.s.sy, p.s.w, p.s.h, p.x, p.y, p.s.w, p.s.h);
    yield;

    // Water sparkles only where nothing was painted over it.
    const after = ctx.getImageData(0, 0, W, H).data, open = new Uint8Array(W * H);
    yield;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const i = y * W + x, n = i * 4;
        if (after[n] !== data[n] || after[n + 1] !== data[n + 1] || after[n + 2] !== data[n + 2]) continue;
        if (lava?.[i] > 1) open[i] = 2; else if (water[i] > .4) open[i] = 1;
      }
      if (y % 160 === 159) yield;
    }
    const glints = [], flow = (paths, hot) => {
      for (const q of paths || []) for (let i = 0; i + 5 < q.length; i += 3) {
        const [x0, y0, r0, x1, y1, r1] = q.slice(i, i + 6), n = Math.hypot(x1 - x0, y1 - y0);
        for (let k = 0; k < n * (r0 + r1) / (hot ? 210 : 120); k++)
          glints.push({x0, y0, x1, y1, r0, r1, n, at: rand() * n, side: rand() * 2 - 1, speed: (hot ? 5 : 15) + rand() * (hot ? 4 : 12), size: 2 + Math.floor(rand() * 7), tone: Math.floor(rand() * 4), hot});
      }
    };
    flow(plan.layout.rivers);
    flow(plan.layout.lava, true);
    for (let i = 0, n = 0; i < 26000 && n < 1500; i++) {
      const x = Math.floor(rand() * W), y = Math.floor(rand() * H), d = water[y * W + x];
      if (open[y * W + x] !== 1 || d < 1 || d > 4 && i % 3) continue;
      glints.push({x, y, phase: rand(), size: 2 + Math.floor(rand() * 7), tone: Math.floor(rand() * 4), pace: .1 + rand() * .16, shore: d < 5});
      n++;
    }
    glints.sort((a, b) => !!a.hot - !!b.hot || a.tone - b.tone); // Grouped by color, so it changes only a few times a frame.
    const columns = Array.from({length: Math.ceil(W / 64)}, () => []);
    for (const p of props) for (let c = Math.max(0, p.x >> 6); c <= Math.min(columns.length - 1, (p.x + p.s.w) >> 6); c++) columns[c].push(p);
    return {plan, w: W, h: H, backdrop, props, movers, smokes, lamps, open, glints, columns, trees: props.filter(p => p.sway), key: plan.key};
  }

  // Shared little stamps: smoke puffs, lamp glow and cloud shadow.
  let stamps;
  function extras() {
    if (stamps) return stamps;
    const puffs = [2, 3, 4, 5, 6].map(r => {
      const c = surface(r * 2 + 3, r * 2 + 3), g = c.getContext('2d'), p = pen().on(g, r + 1, r + 1);
      p.oval(0, 0, r, r - .5, '#b9b6ad'); p.oval(-1, -1, r - 1, r - 1, '#f3efe2');
      return c;
    });
    const glow = surface(64, 64), g = glow.getContext('2d'), light = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    light.addColorStop(0, '#ffc04ecc'); light.addColorStop(.35, '#ff9a3266'); light.addColorStop(1, '#ff660000');
    g.fillStyle = light; g.fillRect(0, 0, 64, 64);
    const cloud = surface(300, 150), k = cloud.getContext('2d');
    k.fillStyle = '#16263c';
    for (let y = 0; y < 150; y += 2) for (let x = 0; x < 300; x += 2) {
      const d = 1 - Math.hypot((x - 150) / 150, (y - 75) / 75);
      if (d * 1.5 + (noise(x, y, 34) - .5) * .8 + (noise(x, y, 12) - .5) * .25 > .54) k.fillRect(x, y, 2, 2);
    }
    return stamps = {puffs, glow, cloud};
  }

  let crowd = new Sheet(1024, 512);
  const crew = pen();
  let recent = new WeakMap(); // Skips building the long key for someone just drawn.
  function walker(person, pose, frame, flip) {
    let mine = recent.get(person);
    if (!mine) recent.set(person, mine = {});
    return mine[pose + frame + flip] ||= figure(person, pose, frame, flip);
  }
  function figure(person, pose, frame, flip) {
    const key = [person.id, person.age >= 58 ? 2 : person.age >= 25 ? 1 : person.age < 13 ? -1 : 0, person.role, person.town === 'Orbit', /Ill|Critical/.test(person.condition) ? person.condition : '', pose, frame, flip].join('|');
    if (crowd.pages.length > 8) { crowd = new Sheet(1024, 512); recent = new WeakMap(); for (const k in WALKERS) delete WALKERS[k]; }
    return WALKERS[key] ||= crew.stamp(crowd, () => Actors.figure(crew, person, pose, frame), {flip});
  }
  const badge = (name, bubble) => WALKERS['badge|' + name + '|' + bubble] ||= crew.stamp(crowd, () => Actors.badge(crew, name, bubble));

  const lerp = (a, b, t) => a + (b - a) * t;
  const hash = n => { const v = Math.sin(n * 127.1) * 43758.5453; return v - Math.floor(v); };

  // Draw the window {x, y, w, h} of the scene at one art pixel per canvas pixel.
  function drawFrame(ctx, scene, view, time, {people = [], weather = 'Clear', light = LIGHT.Afternoon, still = false, haze = 0} = {}) {
    const {x: vx, y: vy, w: vw, h: vh} = view, {puffs, glow, cloud} = extras();
    const right = vx + vw, bottom = vy + vh, seen = (x, y, w, h) => x < right && y < bottom && x + w > vx && y + h > vy;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(scene.backdrop, vx, vy, vw, vh, 0, 0, vw, vh);
    ctx.setTransform(1, 0, 0, 1, -vx, -vy);
    const {open} = scene, W = scene.w, gust = {Windy: 1, Storm: 1.3, Rain: .5}[weather] ?? .25;

    const cool = ['#bdf0e4', '#5fc4c8', '#8fdcd6', '#e9fff4'], hot = ['#fff3b0', '#ffd257', '#ff9b2e', '#7d1f18'];
    let ink;
    if (open) for (const s of scene.glints) {
      let x, y, size = s.size;
      if (s.n) {
        const at = (s.at + time * s.speed) % s.n, k = at / s.n;
        const r = lerp(s.r0, s.r1, k) * .82 * s.side, dx = (s.x1 - s.x0) / s.n, dy = (s.y1 - s.y0) / s.n;
        x = lerp(s.x0, s.x1, k) - dy * r; y = lerp(s.y0, s.y1, k) + dx * r;
      } else {
        const k = (s.phase + time * s.pace) % 1;
        if (k > .62) continue;
        size = Math.max(1, Math.round(s.size * Math.sin(k / .62 * Math.PI)));
        x = s.x + (s.shore ? 0 : k * 7) - size / 2; y = s.y;
      }
      x = Math.round(x); y = Math.round(y);
      if (x < vx || y < vy || x + size >= right || y >= bottom) continue;
      const kind = s.hot ? 2 : 1, n = y * W + x;
      if (open[n] !== kind || open[n + size] !== kind) continue;
      const color = (s.hot ? hot : cool)[s.tone];
      if (color !== ink) ctx.fillStyle = ink = color;
      ctx.fillRect(x, y, size, 1);
    }

    // Leaning crowns, a gust at a time.
    if (!still && scene.trees) {
      const front = time * (46 + gust * 40);
      for (const p of scene.trees) {
        if (!seen(p.x, p.y, p.s.w, p.s.h)) continue;
        if (Math.sin((p.x + p.base * .5 - front) * .021) + Math.sin((p.x - front * .7) * .053) * .5 < 1.25 - gust * .5) continue;
        const h = Math.floor(p.s.h * .72);
        ctx.drawImage(p.s.page, p.s.sx, p.s.sy, p.s.w, h, p.x + 1, p.y, p.s.w, h);
        cover(ctx, scene, p.x, p.y, p.s.w + 1, h, p.base);
      }
    }

    const actors = [], fumes = scene.smokes ? [...scene.smokes] : [];
    for (const m of scene.movers || []) {
      let {x, y, base = m.y} = m, s = m.frames[0];
      const n = m.frames.length, pace = {windmill: 7, turbine: 9, watermill: 5, irrigation: 5, fountain: 5, falls: 9, laundry: 1.4 + gust * 3, boat: .8, sheep: .7, hens: 1.6, steamship: 1, train: 5}[m.k] || 4;
      if (m.drive) {
        const back = m.turn % 2, travel = (time * 24 + m.turn * m.length / 4) % m.length;
        let at = back ? m.length - travel : travel, leg = m.legs[0];
        for (leg of m.legs) { if (at <= leg[4]) break; at -= leg[4]; }
        const k = Math.min(1, at / leg[4]);
        x = lerp(leg[0], leg[2], k); y = base = lerp(leg[1], leg[3], k) + (back ? -3 : 7);
        if (back) s = m.back[0];
      } else if (m.run) {
        const k = (time * .035) % 1, room = m.run - 122;
        x += 122 + room * (k < .4 ? k / .4 : k < .5 ? 1 : k < .9 ? 1 - (k - .5) / .4 : 0);
        s = m.frames[Math.floor(time * pace) % n];
        for (const [u, v, r] of m.smoke) fumes.push([x + u, y + v, r]);
      } else {
        s = m.frames[Math.floor(time * pace + (m.turn || 0) * 1.7) % n];
        if (m.bob !== undefined) { y += Math.round(Math.sin(time * 1.3 + m.bob * 2)); base = m.y; }
      }
      x = Math.round(x) + s.ox; y = Math.round(y) + s.oy;
      if (seen(x, y, s.w, s.h)) actors.push({x, y, base, s});
    }
    const tags = [];
    for (const a of people) {
      const {person, pose, face, x, y, fade = 1} = a, frames = Actors.FRAMES[pose] || 1;
      const pace = {walk: 8, pick: 1.5, chop: 2.6, mine: 2.6, hammer: 3, fish: .6, rest: .5, read: .5, care: 1, cradle: 1}[pose] || .9;
      const s = walker(person, pose, still ? 0 : Math.floor(time * pace + hash(person.id) * 9) % frames, face < 0);
      const u = Math.round(x) + s.ox, v = Math.round(y) + s.oy;
      if (!seen(u - 8, v - 20, s.w + 16, s.h + 24)) continue;
      actors.push({x: u, y: v, base: y, s, fade, shadow: true, px: Math.round(x), py: Math.round(y), glow: a.focus});
      const top = Math.round(y) - (pose === 'rest' ? 19 : 25);
      if (a.pop) tags.push([a.pop, true, Math.round(x), top, a.popAge ?? 9]);
      else if (pose === 'talk' && (time + hash(person.id) * 7) % 7 < (still ? 7 : 2.6)) tags.push([Actors.ICONS[a.action] || 'speech', true, Math.round(x), top, 9]);
      else {
        const need = Actors.NEEDS[person.condition];
        if (need) tags.push([need, false, Math.round(x), top, 9]);
        if (person.great) tags.push(['star', false, Math.round(x) + (need ? 11 : 0), top, 9]);
      }
    }
    actors.sort((a, b) => a.base - b.base);
    for (const {x, y, base, s, fade = 1, shadow, px, py, glow: focus} of actors) {
      ctx.globalAlpha = fade;
      if (focus) { ctx.fillStyle = '#ffe9a8'; for (let i = 0; i < 20; i++) ctx.fillRect(px + Math.round(Math.cos(i * .314) * 11), py + Math.round(Math.sin(i * .314) * 5), 2, 1); }
      if (shadow) { ctx.fillStyle = '#12263a44'; ctx.fillRect(px - 6, py - 1, 13, 2); ctx.fillRect(px - 4, py + 1, 9, 1); }
      ctx.drawImage(s.page, s.sx, s.sy, s.w, s.h, x, y, s.w, s.h);
      ctx.globalAlpha = 1;
      if (scene.columns) cover(ctx, scene, x, y, s.w, s.h, base);
    }

    fumes.forEach(([x, y, size], i) => {
      if (!seen(x - 30, y - 60, 80, 70)) return;
      for (let k = 0; k < 5; k++) {
        const age = still ? k / 5 : (time * .22 + k / 5 + hash(i) ) % 1;
        ctx.globalAlpha = .5 * (1 - age);
        const puff = puffs[Math.min(4, Math.floor((age * 2.6 + .35) * size))];
        ctx.drawImage(puff, Math.round(x + age * (9 + gust * 22) * size ** .5 + Math.sin(age * 9 + i) * 2 - puff.width / 2), Math.round(y - age * 30 * size ** .6 - puff.height / 2));
      }
    });
    ctx.globalAlpha = 1;

    // Clouds pass over the ground on grey and windy days.
    const shadows = {Cloudy: 5, Windy: 3, Rain: 6, Storm: 6, Snow: 4}[weather] ?? 1;
    if (scene.plan && scene.h > 400) for (let i = 0; i < shadows; i++) {
      const span = W + 700, x = Math.round((hash(i + 3) * span + time * (7 + gust * 16)) % span - 350), y = Math.round(hash(i + 40) * scene.h - 90);
      ctx.globalAlpha = weather === 'Clear' ? .07 : .13;
      if (seen(x, y, 480, 240)) ctx.drawImage(cloud, x, y, 480, 240);
    }
    ctx.globalAlpha = 1;
    if (haze) { ctx.fillStyle = `rgba(139,118,84,${haze * .055})`; ctx.fillRect(vx, vy, vw, vh); }

    for (const [x, y, color, phase, size] of scene.blinks || []) {
      const on = Math.sin(time * 1.7 + phase * 6.3);
      if (on < .2 && !still) continue;
      ctx.globalAlpha = still ? .8 : Math.min(1, on);
      ctx.fillStyle = color;
      ctx.fillRect(x, y, size, size);
      if (size > 1) { ctx.globalAlpha *= .35; ctx.fillRect(x - 1, y - 1, size + 2, size + 2); }
    }
    ctx.globalAlpha = 1;
    if (scene.sky) for (let i = 0; i < 5; i++) {
      const span = W + 260, x = Math.round((hash(i + 9) * span + time * (3 + i % 3)) % span - 130), y = Math.round(hash(i + 21) * scene.h * .8 - 20);
      ctx.globalAlpha = .14; ctx.drawImage(cloud, x + 8, y + 22, 100, 50);
      ctx.globalAlpha = .5; ctx.drawImage(scene.sky, x, y, 100, 50);
    }
    ctx.globalAlpha = 1;
    if (scene.plan) drifting(ctx, view, time, weather, scene.plan, gust);
    const dim = {Cloudy: .94, Rain: .86, Storm: .82, Snow: .96}[weather] ?? 1;
    const [r, g, b] = light.map(n => Math.round(n * dim));
    if (scene.plan && (r < 255 || g < 255 || b < 255)) {
      ctx.globalCompositeOperation = 'multiply';
      ctx.fillStyle = `rgb(${r},${g},${b})`;
      ctx.fillRect(vx, vy, vw, vh);
    }
    const lit = Math.max(light[3], weather === 'Storm' ? .4 : 0);
    if (scene.lamps && lit > .02) {
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = lit * .72;
      ctx.imageSmoothingEnabled = true;
      for (const [x, y, size] of scene.lamps) if (seen(x - size, y - size, size * 2, size * 2)) ctx.drawImage(glow, x - size * 1.25, y - size * 1.25, size * 2.5, size * 2.5);
      ctx.imageSmoothingEnabled = false;
    }
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 1;

    if (scene.plan) falling(ctx, view, time, weather, scene.plan, gust, still);
    for (const [name, bubble, x, y, age] of tags) {
      const s = badge(name, bubble), lift = bubble ? Math.round(Math.max(0, 1 - age * 4) * 6) : still ? 0 : Math.floor(time * 1.5 + x) % 2;
      ctx.globalAlpha = Math.min(1, .3 + age * 4);
      ctx.drawImage(s.page, s.sx, s.sy, s.w, s.h, x + s.ox, y + s.oy + lift, s.w, s.h);
    }
    ctx.globalAlpha = 1;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }

  // Put back whatever stands in front of something that just moved.
  function cover(ctx, scene, x, y, w, h, base) {
    const first = Math.max(0, x >> 6), last = Math.min(scene.columns.length - 1, (x + w) >> 6);
    for (let c = first; c <= last; c++) {
      const left = Math.max(x, c * 64), right = Math.min(x + w, c * 64 + 64);
      for (const p of scene.columns[c]) {
        if (p.base <= base) continue;
        const a = Math.max(left, p.x), b = Math.max(y, p.y), u = Math.min(right, p.x + p.s.w), v = Math.min(y + h, p.y + p.s.h);
        if (u > a && v > b) ctx.drawImage(p.s.page, p.s.sx + a - p.x, p.s.sy + b - p.y, u - a, v - b, a, b, u - a, v - b);
      }
    }
  }

  function falling(ctx, {x: vx, y: vy, w: vw, h: vh}, time, weather, plan, gust, still) {
    const wrap = (n, size) => ((n % size) + size) % size;
    if (weather === 'Rain' || weather === 'Storm') {
      const slant = weather === 'Storm' ? 90 : 34;
      ctx.fillStyle = '#c4e8f36b';
      for (let i = 0; i < vw * vh / (weather === 'Storm' ? 330 : 560); i++) {
        const speed = 330 + hash(i) * 120, y = wrap(hash(i + 900) * vh + time * speed, vh), x = wrap(hash(i + 300) * vw - time * slant, vw);
        ctx.fillRect(vx + Math.round(x), vy + Math.round(y), 1, 4); ctx.fillRect(vx + Math.round(x) - 1, vy + Math.round(y) + 4, 1, 2);
        if (i % 7 === 0) { const k = Math.floor(time * 6 + i); ctx.fillRect(vx + Math.floor(hash(k + i) * vw), vy + Math.floor(hash(k * 3 + i) * vh), 3, 1); }
      }
      const beat = time % 15.7;
      if (weather === 'Storm' && !still && beat < .26) { ctx.fillStyle = `rgba(226,238,255,${(.26 - beat) * .9})`; ctx.fillRect(vx, vy, vw, vh); }
    } else if (weather === 'Snow') {
      ctx.fillStyle = '#ffffffd0';
      for (let i = 0; i < vw * vh / 420; i++) {
        const y = wrap(hash(i) * vh + time * (16 + hash(i + 5) * 18), vh), x = wrap(hash(i + 300) * vw + Math.sin(time * .9 + i) * 6 - time * 8 * gust, vw), size = i % 3 ? 1 : 2;
        ctx.fillRect(vx + Math.round(x), vy + Math.round(y), size, size);
      }
    }
  }

  function drifting(ctx, {x: vx, y: vy, w: vw, h: vh}, time, weather, plan, gust) {
    if (['Rain', 'Storm', 'Snow'].includes(weather)) return;
    const wrap = (n, size) => ((n % size) + size) % size;
    if (plan.biome === 'Volcano') {
      for (let i = 0; i < 26; i++) {
        ctx.fillStyle = i % 3 ? '#ff9b2ecc' : '#8d7f7baa';
        ctx.fillRect(vx + Math.round(wrap(hash(i) * vw + Math.sin(time + i) * 8, vw)), vy + Math.round(vh - wrap(hash(i + 60) * vh + time * (9 + i % 5 * 3), vh)), 1, 1);
      }
    } else if ((plan.season === 'autumn' || plan.season === 'spring') && !plan.winter && plan.biome !== 'Coast') {
      const tones = plan.season === 'autumn' ? ['#e58529', '#ffc54d', '#bf5f20'] : ['#ffd7e4', '#fff3f6', '#f5a3c0'];
      for (let i = 0; i < 10 + gust * 26; i++) {
        ctx.fillStyle = tones[i % 3];
        ctx.fillRect(vx + Math.round(wrap(hash(i) * vw + time * (10 + gust * 40) + Math.sin(time * 1.4 + i) * 5, vw)), vy + Math.round(wrap(hash(i + 70) * vh + time * (8 + i % 4 * 3), vh)), 2, 1);
      }
    }
  }

  // Give every resident a spot that suits what they did. Spots stay put between turns.
  function arrange(plan, people, before = new Map(), tick) {
    const seats = new Map(), taken = new Set(), pairs = [], byName = new Map(people.map(p => [p.name, p])), byId = new Map(people.map(p => [p.id, p]));
    const size = {};
    for (const p of people) size[p.place] = (size[p.place] || 0) + 1;
    const mark = ([x, y]) => x + ',' + y;
    const sorted = [...people].sort((a, b) => a.id - b.id);
    const claim = (p, info, spot, face) => {
      taken.add(mark(spot));
      seats.set(p.id, {...info, person: p, x: spot[0], y: spot[1], face});
    };
    for (const p of sorted) {
      const place = plan.places[p.place] ? p.place : 'Commons', done = Actors.outcome(p), pose = Actors.pose(done.action, done.worked);
      const kind = done.worked && Actors.WORK[done.action] || 'stand', info = {place, kind, pose, action: done.action};
      const newborn = p.born && p.born === tick, partner = newborn ? byId.get(p.parent) : done.partner && byName.get(done.partner);
      if (newborn) Object.assign(info, {kind: 'stand', pose: 'cradle'});
      if (partner && partner !== p && partner.place === p.place) { pairs.push([p, partner, info]); continue; }
      const list = plan.spots(place, kind, 130), old = before.get(p.id);
      let spot = old && old.place === place && old.kind === kind && list.find(s => s[0] === old.x && s[1] === old.y && !taken.has(mark(s)));
      if (!spot) {
        const room = Math.min(list.length, Math.max(kind === 'stand' ? 9 : 14, Math.ceil(size[p.place] * 1.3))), start = Math.floor(hash(p.id * 3.7) * room);
        for (let i = 0; i < list.length && !spot; i++) { const s = list[i < room ? (start + i) % room : i]; if (!taken.has(mark(s))) spot = s; }
      }
      if (!spot) spot = list[p.id % list.length];
      claim(p, info, spot, kind === 'stand' ? (hash(p.id) < .5 ? -1 : 1) : spot[2]);
    }
    for (const [p, partner, info] of pairs) {
      const seat = seats.get(partner.id), list = plan.spots(info.place, 'stand', 130).filter(s => !taken.has(mark(s)));
      const near = seat || {x: plan.places[info.place][0], y: plan.places[info.place][1]};
      const away = s => Math.hypot(s[0] - near.x, (s[1] - near.y) * 2.2);
      const spot = list.sort((a, b) => away(a) - away(b))[0] || [near.x, near.y];
      claim(p, info, spot, near.x >= spot[0] ? 1 : -1);
      if (seat && ['stand', 'wait', 'talk'].includes(seat.pose)) seat.face = spot[0] >= seat.x ? 1 : -1;
    }
    return seats;
  }

  // The window a map opens on, kept inside the world.
  function opening(scene, w, h) {
    const [x, y] = scene.plan?.capital ? [566, 322] : scene.plan ? scene.plan.places.Commons : [scene.w / 2, scene.h / 2];
    return {x: Math.round(Math.max(0, Math.min(scene.w - w, x - w / 2))), y: Math.round(Math.max(0, Math.min(scene.h - h, y - h / 2))), w, h};
  }

  // A finished still of the town center, used by the homepage's worker.
  let latest;
  globalThis.drawVillage = (canvas, world = {}, town = 'Alderfall', people = []) => {
    if (town === 'Orbit') return globalThis.drawOutpost(canvas, world.lands?.Orbit?.level ?? 1);
    const plan = finish(planTown(world, town));
    if (latest?.key !== plan.key) latest = finish(paintTown(plan, world));
    canvas.width = 560;
    canvas.height = 320;
    const local = people.filter(p => (p.town || 'Alderfall') === town);
    drawFrame(canvas.getContext('2d', {alpha: false}), latest, opening(latest, 560, 320), 3,
      {people: [...arrange(plan, local, undefined, world.tick).values()], weather: world.weather, light: LIGHT[world.phase] || LIGHT.Afternoon, still: true, haze: plan.haze});
  };
  // The region and the station keep their own art. Only light touches move.
  function regionScene(world) {
    const backdrop = surface(560, 320), points = globalThis.drawAtlas(backdrop, world), {open} = points, rand = random(77), glints = [];
    for (let i = 0; i < 6000 && glints.length < 260; i++) {
      const x = Math.floor(rand() * 550), y = Math.floor(rand() * 320);
      if (open[y * 560 + x]) glints.push({x, y, phase: rand(), size: 2 + Math.floor(rand() * 5), tone: Math.floor(rand() * 4), pace: .08 + rand() * .12});
    }
    const sky = surface(100, 50), puff = pen().on(sky.getContext('2d'), 50, 30);
    for (const [tone, up] of [['#c9d8dc', 0], ['#eef4f2', 3], ['#ffffff', 6]])
      for (const [x, y, r] of [[-28, 6, 12], [-12, 0, 17], [10, -4, 19], [28, 5, 13]]) puff.oval(x - up / 2, y - up, r - up, (r - up) * .62, tone);
    return {w: 560, h: 320, backdrop, open, glints, sky, points};
  }
  function orbitScene(level) {
    const backdrop = surface(560, 320), rand = random(5);
    globalThis.drawOutpost(backdrop, level);
    const blinks = [[213, 105, '#ff705c', 0, 2], [347, 105, '#ff705c', .5, 2], [280, 119, '#ffcf59', .2, 2], [280, 168, '#ffcf59', .7, 2], [110, 144, '#68f1fb', .4, 2], [448, 144, '#68f1fb', .9, 2]]
      .slice(level >= 3 ? 0 : 2);
    for (let i = 0; i < 70; i++) blinks.push([Math.floor(rand() * 560), Math.floor(rand() * 190), '#ffffff', rand(), 1]);
    // Residents float beside the station, so any straight line is a way through.
    const areas = {Commons: [280, 196, 62, 16], Market: [150, 226, 58, 20], Harbor: [410, 226, 58, 20]};
    const spots = (place, kind, n) => Array.from({length: n}, (_, i) => {
      const [x, y, rx, ry] = areas[place] || areas.Commons, a = i * 2.39996, r = Math.sqrt((i + .5) / 34);
      return [Math.round(x + Math.cos(a) * r * rx), Math.round(y + Math.sin(a) * r * ry * 1.5), i % 2 ? 1 : -1];
    });
    const plan = {places: areas, spots, route: (a, b) => [...a, ...b], blocked: () => false};
    return {w: 560, h: 320, backdrop, blinks, room: plan, key: 'Orbit' + level};
  }
  globalThis.Village = {paintTown, regionScene, orbitScene, drawFrame, arrange, opening, LIGHT, hash};
})();
