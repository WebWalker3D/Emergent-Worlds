// The live map: camera, controls, labels and residents walking between turns.
(() => {
  const {drawFrame, arrange, opening, LIGHT} = Village;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
  // Leaving the page and coming back should not repaint the town or lose your place.
  const memory = {scenes: new Map(), cameras: new Map()};

  globalThis.MapView = class {
    constructor(root, {onZoom} = {}) {
      Object.assign(this, {root, onZoom, actors: new Map(), seats: new Map(), waiting: [], pins: [], time: 0, shown: true, visible: true, ended: false});
      this.port = root.querySelector('#viewport');
      this.canvas = root.querySelector('canvas');
      this.marks = root.querySelector('#markers');
      this.links = root.querySelector('.mapPeople');
      this.tip = root.querySelector('.mapTip');
      this.hint = root.querySelector('.mapHint');
      this.light = null;
      const on = (target, name, fn, options) => { target.addEventListener(name, fn, options); this.off.push(() => target.removeEventListener(name, fn, options)); };
      this.off = [];
      const resize = new ResizeObserver(() => this.resize()), sight = new IntersectionObserver(rows => { this.visible = rows.at(-1).isIntersecting; this.wake(); });
      resize.observe(this.port); sight.observe(this.port);
      this.off.push(() => resize.disconnect(), () => sight.disconnect());
      on(document, 'visibilitychange', () => this.wake());
      on(reduced, 'change', () => { this.settle(); this.wake(); });
      this.controls(on);
      this.resize();
    }
    destroy() {
      this.ended = true;
      clearTimeout(this.timer); clearTimeout(this.painter); clearTimeout(this.hinting); cancelAnimationFrame(this.frame);
      this.off.forEach(fn => fn());
    }

    // key: town or 'region'. people: living residents of that town. pins: labels in art pixels.
    update({key, world, people, deceased = [], pins}) {
      const moved = key !== this.key, turned = moved || world.tick !== this.world?.tick;
      if (moved) {
        Object.assign(this, {key, scene: null, plan: null, seats: new Map(), waiting: [], held: null});
        this.actors.clear();
        this.lookup = new Map();
      }
      const was = this.lookup;
      this.lookup = new Map(people.map(p => [p.id, p]));
      Object.assign(this, {world, people, deceased});
      if (!turned) { // The same turn: only decisions can be new.
        for (const p of people) if (p.status === 'accepted' && was.get(p.id) && was.get(p.id).status !== 'accepted') {
          const a = this.actors.get(p.id);
          if (a) { a.pop = Actors.ICONS[p.intent] || 'speech'; a.popped = this.time; this.lively = performance.now() + 400; }
        }
        for (const [id, a] of this.actors) if (this.lookup.has(id)) a.person = this.lookup.get(id);
        if (reduced.matches) this.draw();
        return;
      }
      this.pinData = pins;
      this.buildPins();
      this.buildLinks();
      clearTimeout(this.painter);
      this.paint(this.prepare());
    }
    * prepare() {
      const {key, world} = this;
      if (key === 'region') { yield; return {scene: Village.regionScene(world)}; }
      if (key === 'Orbit') {
        const name = 'Orbit' + (world.lands?.Orbit?.level ?? 1);
        const scene = this.scene?.key === name ? this.scene : Village.orbitScene(world.lands?.Orbit?.level ?? 1);
        return {scene, plan: scene.room};
      }
      const graves = this.deceased.filter(p => (p.town || 'Alderfall') === key).length, detail = {...world, graves};
      const plan = yield* planTown(detail, key);
      const kept = memory.scenes.get(key);
      const scene = kept?.key === plan.key ? kept : yield* Village.paintTown(plan, detail);
      memory.scenes.clear();
      memory.scenes.set(key, scene);
      return {scene, plan: scene.plan, haze: plan.haze};
    }
    // Painting happens in short slices so the page stays responsive.
    paint(job) {
      const step = () => {
        if (this.ended) return;
        const until = performance.now() + 9;
        let next;
        do next = job.next(); while (!next.done && performance.now() < until);
        if (!next.done) { this.painter = setTimeout(step, 4); return; }
        this.ready(next.value);
      };
      this.painter = setTimeout(step, 0);
    }
    ready({scene, plan, haze = 0}) {
      const first = !this.scene;
      if (!first && scene !== this.scene && !reduced.matches) {
        this.fading = {image: this.canvas, copy: Pixels.surface(this.canvas.width, this.canvas.height), at: this.time};
        this.fading.copy.getContext('2d').drawImage(this.canvas, 0, 0);
      }
      Object.assign(this, {scene, plan, haze});
      this.target = LIGHT[this.world.phase] || LIGHT.Afternoon;
      if (first || !this.light) this.light = [...this.target];
      if (first) this.openCamera();
      if (plan) this.assign(first);
      this.place();
      this.root.classList.add('ready');
      this.wake();
    }

    // Seats for everyone, and a walk for whoever has to get there.
    assign(first) {
      const seats = arrange(this.plan, this.people, this.seats, this.world.tick), gates = this.gates();
      this.seats = seats;
      this.waiting = [];
      for (const [id, a] of this.actors) if (!seats.has(id)) {
        const gone = this.deceased.some(p => p.id === id);
        a.path = null;
        if (gone || !gates.length || reduced.matches) a.leaving = this.time;
        else { const [x, y] = this.nearest(gates, a.x, a.y); this.waiting.push([a, x, y]); a.exit = true; }
      }
      for (const [id, seat] of seats) {
        let a = this.actors.get(id);
        const fresh = !a;
        if (fresh) {
          a = {x: seat.x, y: seat.y, face: seat.face};
          this.actors.set(id, a);
          const born = seat.person.born && seat.person.born === this.world.tick;
          if (!first && !born && gates.length) [a.x, a.y] = this.nearest(gates, seat.x, seat.y);
        }
        Object.assign(a, {person: seat.person, seat, pop: null, exit: false, leaving: null});
        const still = a.x === seat.x && a.y === seat.y;
        if (first || reduced.matches) Object.assign(a, {x: seat.x, y: seat.y, path: null});
        else if (!still) this.waiting.push([a, seat.x, seat.y]);
      }
    }
    gates() {
      if (!this.plan.layout) return [];
      const found = [], {w, h, blocked, layout} = this.plan;
      for (const [, ...q] of layout.roads) for (const i of [0, q.length - 2]) {
        const x = clamp(q[i], 6, w - 6), y = clamp(q[i + 1], 6, h - 6);
        if ((q[i] < 0 || q[i] > w || q[i + 1] < 0 || q[i + 1] > h) && !blocked(x, y)) found.push([x, y]);
      }
      if (!found.length) { const [x, y] = this.plan.spots('Harbor', 'fish', 1)[0]; found.push([x, y]); }
      return found;
    }
    nearest(points, x, y) { return points.reduce((a, b) => Math.hypot(a[0] - x, a[1] - y) < Math.hypot(b[0] - x, b[1] - y) ? a : b); }
    // Routes are found a few at a time, which also staggers the crowd.
    dispatch() {
      const until = performance.now() + 4;
      let count = 0;
      while (this.waiting.length && (count++ < 5 && performance.now() < until)) {
        const [a, x, y] = this.waiting.shift(), path = this.plan.route([a.x, a.y], [x, y]);
        if (!path) { Object.assign(a, {x, y}); continue; }
        const marks = [0];
        for (let i = 2; i < path.length; i += 2) marks.push(marks.at(-1) + Math.hypot(path[i] - path[i - 2], path[i + 1] - path[i - 1]));
        Object.assign(a, {path, marks, start: this.time, takes: clamp(marks.at(-1) / 52, .4, 5)});
      }
    }
    step() {
      this.dispatch();
      for (const [id, a] of this.actors) {
        if (a.leaving != null && this.time - a.leaving > 2.4) { this.actors.delete(id); continue; }
        if (!a.path) continue;
        const k = Math.min(1, (this.time - a.start) / a.takes), at = a.marks.at(-1) * k;
        let i = 1;
        while (i < a.marks.length - 1 && a.marks[i] < at) i++;
        const t = (at - a.marks[i - 1]) / (a.marks[i] - a.marks[i - 1] || 1), x = a.path[i * 2 - 2], u = a.path[i * 2];
        a.x = x + (u - x) * t; a.y = a.path[i * 2 - 1] + (a.path[i * 2 + 1] - a.path[i * 2 - 1]) * t;
        if (Math.abs(u - x) > 1) a.face = u > x ? 1 : -1;
        if (k >= 1) { a.path = null; if (a.exit) a.leaving = this.time - 1.6; }
      }
    }
    settle() { // Everyone where they belong, without the walk.
      for (const [a, x, y] of this.waiting) Object.assign(a, {x, y});
      for (const a of this.actors.values()) if (a.path) { [a.x, a.y] = a.path.slice(-2); a.path = null; }
      this.waiting = [];
      if (this.target) this.light = [...this.target];
    }
    get busy() { return this.waiting.length > 0 || [...this.actors.values()].some(a => a.path); }

    // About 7 pictures a second (5 zoomed far out), 16 while people walk, none when unseen.
    // Showing a frame costs the browser more than drawing it, and the model needs the machine.
    wake() {
      clearTimeout(this.timer);
      this.last = performance.now();
      if (this.ended || !this.scene || document.hidden || !this.visible) return;
      if (reduced.matches) { this.settle(); this.step(); this.draw(); return; }
      this.tick();
    }
    tick() {
      const now = performance.now(), passed = Math.min(.25, (now - this.last) / 1000);
      this.last = now;
      this.time += passed;
      if (this.target) this.light = this.light.map((n, i) => n + (this.target[i] - n) * Math.min(1, passed / 1.6));
      this.step();
      this.draw();
      this.timer = setTimeout(() => { this.frame = requestAnimationFrame(() => this.tick()); }, this.busy || this.fading || performance.now() < this.lively ? 48 : this.canvas.width > 800 ? 180 : 128);
    }
    // A camera move redraws at once without advancing the clock.
    refresh() {
      this.place();
      if (this.queued || !this.scene) return;
      this.queued = requestAnimationFrame(() => { this.queued = 0; if (!this.ended) this.draw(); });
    }
    // Diagrammed routes are based on the recorded manifest. Use the same
    // world coordinates as the atlas so overlays track pan, zoom and replay.
    freight(vx, vy, still) {
      const orders = (this.world.community?.freight||[]).concat(Object.values(this.world.agency?.transit?.passengers||{}).filter(x=>x.status==='aboard'))
      if (!orders?.length) return
      const ctx = this.context, names = Object.keys(this.world.lands).filter(n => n !== 'Orbit')
      const site = name => {
        const [x,y] = drawAtlas.pins[names.indexOf(name)]
        return [Math.round(x*5.6)-vx, Math.round((y+11)*3.2)-vy]
      }
      ctx.save()
      for (const s of orders) {
        const [x,y] = site(s.origin), [u,v] = site(s.dest)
        const span = Math.max(1,s.arrival-s.start)
        const phase = still ? .5 : (this.time/5)%1
        const fraction = Math.min(1,(this.world.tick-s.start+phase)/span)
        const rail = s.mode==='train', tint = rail?'#ffde83':'#7df6dd'
        ctx.beginPath()
        ctx.moveTo(x,y)
        ctx.lineTo(u,v)
        ctx.strokeStyle='#152b36'
        ctx.lineWidth=3
        ctx.stroke()
        ctx.lineWidth=1
        ctx.strokeStyle=tint
        ctx.setLineDash([3,3])
        ctx.stroke()
        ctx.setLineDash([])
        ctx.save()
        ctx.translate(Math.round(x+(u-x)*fraction),Math.round(y+(v-y)*fraction))
        ctx.rotate(Math.atan2(v-y,u-x))
        ctx.fillStyle='#101e28'
        ctx.fillRect(-5,-4,10,8)
        ctx.fillStyle=tint
        ctx.fillRect(-4,-3,6,6)
        ctx.fillRect(2,-1,2,2)
        if (rail) {
          ctx.fillStyle='#152b36'
          ctx.fillRect(-14,-3,9,6)
          ctx.fillStyle='#bd7554'
          ctx.fillRect(-13,-2,7,4)
        }
        ctx.restore()
      }
      ctx.restore()
    }
    draw() {
      if (!this.scene || !this.box) return;
      const {scale, x, y} = this.cam, left = clamp(x - this.wide / scale / 2, 0, this.scene.w), top = clamp(y - this.high / scale / 2, 0, this.scene.h);
      const vx = Math.floor(left), vy = Math.floor(top), w = Math.min(this.scene.w - vx, Math.ceil(this.wide / scale) + 1), h = Math.min(this.scene.h - vy, Math.ceil(this.high / scale) + 1);
      const {canvas} = this, still = reduced.matches;
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      const css = `width:${w * scale}px;height:${h * scale}px;transform:translate(${(vx - left) * scale}px,${(vy - top) * scale}px);image-rendering:${scale * devicePixelRatio < 1 ? 'auto' : 'pixelated'}`;
      if (css !== this.css) canvas.style.cssText = this.css = css; // A style write costs more than the drawing.
      const people = [];
      if (this.shown) for (const [id, a] of this.actors) {
        const pop = a.pop && this.time - a.popped < 5 ? a.pop : null;
        people.push({person: a.person, x: a.x, y: a.y + (this.key === 'Orbit' && !still ? Math.round(Math.sin(this.time + id) * 1.4) : 0), face: a.path ? a.face : a.seat.face, pose: a.path || a.exit ? 'walk' : a.seat.pose,
          action: a.seat.action, pop, popAge: this.time - a.popped, focus: id === this.held, fade: a.leaving != null ? clamp(1 - (this.time - a.leaving) / 2.4, 0, 1) : 1});
      }
      this.context ||= canvas.getContext('2d', {alpha: false});
      drawFrame(this.context, this.scene, {x: vx, y: vy, w, h}, this.time, {people, weather: this.key === 'region' || this.key === 'Orbit' ? 'Clear' : this.world.weather, light: this.light, still, haze: this.haze});
      if (this.key==='region' && this.shown) this.freight(vx,vy,still)
      if (this.fading) {
        const k = (this.time - this.fading.at) / .9;
        if (k >= 1) this.fading = null;
        else { this.context.globalAlpha = 1 - k; this.context.drawImage(this.fading.copy, 0, 0, w, h); this.context.globalAlpha = 1; }
      }
      if (this.held && !this.tip.hidden) this.moveTip();
    }

    // Camera. Positions are art pixels and scale is screen pixels per art pixel.
    resize() {
      this.box = this.port.getBoundingClientRect();
      this.wide = this.port.clientWidth; this.high = this.port.clientHeight;
      if (!this.wide || !this.scene) return;
      this.look();
    }
    get full() { return this.root.classList.contains('full'); }
    get least() { return Math.max(this.wide / this.scene.w, this.high / this.scene.h); }
    openCamera() {
      const kept = memory.cameras.get(this.key), town = !!this.plan?.layout;
      const scale = town ? Math.max(this.wide / 560, 1.05) : this.least, view = opening(this.scene, this.wide / scale, this.high / scale);
      this.cam = kept ? {...kept} : {scale, x: view.x + view.w / 2, y: view.y + view.h / 2};
      this.look();
    }
    look(change = {}) {
      const cam = Object.assign(this.cam ||= {}, change), most = Math.max(4, this.least * 2);
      cam.scale = clamp(cam.scale, this.least, most);
      const w = this.wide / cam.scale / 2, h = this.high / cam.scale / 2;
      cam.x = clamp(cam.x, w, this.scene.w - w); cam.y = clamp(cam.y, h, this.scene.h - h);
      memory.cameras.set(this.key, {...cam});
      this.onZoom?.(cam.scale <= this.least * 1.001, cam.scale >= most * .999);
      this.refresh();
    }
    zoom(factor, px = this.wide / 2, py = this.high / 2) {
      if (!this.scene) return;
      const [x, y] = this.ground(px, py), scale = clamp(this.cam.scale * factor, this.least, Math.max(4, this.least * 2));
      this.look({scale, x: x - (px - this.wide / 2) / scale, y: y - (py - this.high / 2) / scale});
    }
    ground(px, py) { return [this.cam.x + (px - this.wide / 2) / this.cam.scale, this.cam.y + (py - this.high / 2) / this.cam.scale]; }
    screen(x, y) { return [(x - this.cam.x) * this.cam.scale + this.wide / 2, (y - this.cam.y) * this.cam.scale + this.high / 2]; }
    glide(x, y) {
      cancelAnimationFrame(this.gliding);
      if (reduced.matches) return this.look({x, y});
      const from = {...this.cam}, start = performance.now(), move = now => {
        const k = Math.min(1, (now - start) / 450), e = 1 - (1 - k) ** 3;
        if (this.ended) return;
        this.look({x: from.x + (x - from.x) * e, y: from.y + (y - from.y) * e});
        if (k < 1) this.gliding = requestAnimationFrame(move);
      };
      this.gliding = requestAnimationFrame(move);
    }
    toggle() {
      this.shown = !this.shown;
      this.marks.hidden = this.links.hidden = !this.shown;
      this.release();
      this.refresh();
    }

    // Labels keep to the edge when their place is out of view, and lead there.
    buildPins() {
      this.marks.innerHTML = this.pinData.map((p, i) => `<a class="pin ${p.cls || ''}" data-pin="${i}" href="${p.href}" title="${p.title || ''}">${p.html}</a>`).join('');
      this.pins = [...this.marks.children].map((node, i) => ({node, ...this.pinData[i]}));
      this.pins.forEach(p => { p.w = p.node.offsetWidth; p.h = p.node.offsetHeight; });
    }
    place() {
      if (!this.scene || !this.cam) return;
      const placed = [];
      for (const p of this.pins) {
        const [x, y] = this.screen(p.x, p.y), w = p.w / 2 + 8, h = p.h / 2 + 8;
        const away = !!this.plan?.layout && (x < 0 || y < -20 || x > this.wide || y > this.high + 10);
        let u = clamp(x, w, this.wide - w), v = clamp(y, h, this.high - h - (away || y > this.high - 60 ? 44 : 0));
        for (let i = 0; i < 6; i++) {
          const hit = placed.find(q => Math.abs(q.u - u) < q.w / 2 + p.w / 2 + 4 && Math.abs(q.v - v) < q.h / 2 + p.h / 2 + 4);
          if (!hit) break;
          v = hit.v + (hit.v < this.high / 2 ? 1 : -1) * (hit.h / 2 + p.h / 2 + 5);
        }
        placed.push({u, v, w: p.w, h: p.h});
        p.away = away;
        p.node.classList.toggle('away', away);
        p.node.style.transform = `translate(${Math.round(u - p.w / 2)}px,${Math.round(v - p.h / 2)}px)`;
      }
    }
    // A plain list keeps every resident within reach of a keyboard or screen reader.
    buildLinks() {
      const focus = this.links.contains(document.activeElement) && document.activeElement.dataset.id;
      this.links.replaceChildren(...this.people.map(p => {
        const a = document.createElement('a');
        a.href = '#resident/' + p.id;
        a.dataset.id = p.id;
        a.textContent = `${p.name}, ${p.role}${p.condition ? ', ' + p.condition : ''}`;
        return a;
      }));
      if (focus) this.links.querySelector(`[data-id="${+focus}"]`)?.focus({preventScroll: true});
    }

    hold(id) {
      const a = this.actors.get(id);
      if (!a) return this.release();
      this.held = id;
      const p = a.person, name = document.createElement('b'), role = document.createElement('small'), did = document.createElement('span');
      name.textContent = p.name;
      role.textContent = [p.role, p.great?.title, p.condition].filter(Boolean).join(' · ');
      did.textContent = String(p.effect || '').split(/ (?:Ate |Spent |No meal|Sent )/)[0].slice(0, 150);
      this.tip.replaceChildren(name, role, did);
      this.tip.hidden = false;
      this.port.style.cursor = 'pointer';
      this.moveTip();
      if (reduced.matches) this.refresh();
    }
    moveTip() {
      const a = this.actors.get(this.held);
      if (!a) return this.release();
      const [x, y] = this.screen(a.x, a.y), w = this.tip.offsetWidth, h = this.tip.offsetHeight, above = y - 30 * this.cam.scale - h;
      this.tip.style.transform = `translate(${Math.round(clamp(x - w / 2, 6, Math.max(6, this.wide - w - 6)))}px,${Math.round(above > 6 ? above : Math.min(this.high - h - 6, y + 8))}px)`;
    }
    release() {
      const had = this.held;
      this.held = null;
      this.tip.hidden = true;
      this.port.style.cursor = '';
      if (had && reduced.matches) this.refresh();
    }
    find(px, py) {
      if (!this.shown || !this.plan) return null;
      const [x, y] = this.ground(px, py), slack = Math.max(0, 14 / this.cam.scale - 7);
      let best = null;
      for (const [id, a] of this.actors)
        if (a.leaving == null && Math.abs(a.x - x) < 8 + slack && y > a.y - 27 - slack && y < a.y + 3 + slack && (!best || a.y > best[1])) best = [id, a.y];
      return best && best[0];
    }
    say(text) {
      this.hint.textContent = text;
      this.hint.classList.add('show');
      clearTimeout(this.hinting);
      this.hinting = setTimeout(() => this.hint.classList.remove('show'), 1500);
    }

    controls(on) {
      const {port} = this;
      const spot = e => { const box = port.getBoundingClientRect(); return [e.clientX - box.left, e.clientY - box.top]; };
      let drag = null, touch = null, tapped = null;
      on(port, 'pointerdown', e => {
        if (e.pointerType === 'touch' || e.button || e.target.closest('.pin')) return;
        cancelAnimationFrame(this.gliding);
        drag = {x: e.clientX, y: e.clientY, moved: false};
      });
      on(window, 'pointermove', e => {
        if (e.pointerType === 'touch' || !this.scene) return;
        if (drag) {
          const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
          if (!drag.moved && Math.hypot(dx, dy) < 4) return;
          if (!drag.moved) { this.release(); port.classList.add('dragging'); }
          Object.assign(drag, {x: e.clientX, y: e.clientY, moved: true});
          this.look({x: this.cam.x - dx / this.cam.scale, y: this.cam.y - dy / this.cam.scale});
        } else if (port.contains(e.target) && !e.target.closest('.pin')) {
          const id = this.find(...spot(e));
          if (id !== this.held) id ? this.hold(id) : this.release();
        } else if (this.held && !this.links.contains(document.activeElement)) this.release();
      });
      on(window, 'pointerup', () => { if (drag?.moved) { tapped = performance.now(); port.classList.remove('dragging'); } drag = null; });
      on(window, 'pointercancel', () => { drag = null; port.classList.remove('dragging'); });
      on(port, 'click', e => {
        if (tapped && performance.now() - tapped < 60 || !this.scene) return e.preventDefault();
        const pin = e.target.closest('.pin');
        if (pin) {
          const p = this.pins[+pin.dataset.pin];
          if (p.away) { e.preventDefault(); this.glide(p.toX ?? p.x, p.toY ?? p.y); }
          return;
        }
        const id = this.find(...spot(e));
        if (id) location.hash = 'resident/' + id;
      });
      on(port, 'dragstart', e => e.preventDefault());
      on(port, 'wheel', e => {
        if (!this.scene) return;
        if (!e.ctrlKey && !e.metaKey && !this.full) return this.say('Hold Ctrl and scroll to zoom');
        e.preventDefault();
        this.zoom(Math.exp(-clamp(e.deltaY * (e.deltaMode ? 16 : 1), -160, 160) * .0032), ...spot(e));
      }, {passive: false});
      on(port, 'keydown', e => {
        if (!this.scene || e.target !== port || e.ctrlKey || e.metaKey || e.altKey) return;
        const way = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key];
        if (way) this.look({x: this.cam.x + way[0] * 70 / this.cam.scale, y: this.cam.y + way[1] * 70 / this.cam.scale});
        else if (e.key === '+' || e.key === '=') this.zoom(1.4);
        else if (e.key === '-') this.zoom(1 / 1.4);
        else return;
        e.preventDefault();
      });
      // One finger scrolls the page and two move the map. Expanded, one finger is enough.
      const center = list => {
        const box = port.getBoundingClientRect(), [a, b = a] = list;
        return {x: (a.clientX + b.clientX) / 2 - box.left, y: (a.clientY + b.clientY) / 2 - box.top, gap: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY)};
      };
      on(port, 'touchstart', e => {
        touch = null;
        if (!this.scene || e.target.closest('.pin') && e.touches.length < 2) return;
        if (e.touches.length > 1 || this.full) { touch = center(e.touches); if (e.touches.length > 1) e.preventDefault(); }
      }, {passive: false});
      on(port, 'touchmove', e => {
        if (!this.scene) return;
        if (!touch) { if (e.touches.length === 1 && !this.full) this.say('Use two fingers to move the map'); return; }
        e.preventDefault();
        const now = center(e.touches), [x, y] = this.ground(touch.x, touch.y);
        const scale = clamp(this.cam.scale * (touch.gap && now.gap ? now.gap / touch.gap : 1), this.least, Math.max(4, this.least * 2));
        this.look({scale, x: x - (now.x - this.wide / 2) / scale, y: y - (now.y - this.high / 2) / scale});
        touch = now;
      }, {passive: false});
      on(port, 'touchend', e => { touch = e.touches.length && (e.touches.length > 1 || this.full) ? center(e.touches) : null; });
      on(this.links, 'focusin', e => {
        const id = +e.target.dataset.id, a = this.actors.get(id);
        if (!a) return;
        this.hold(id);
        const [x, y] = this.screen(a.x, a.y);
        if (x < 40 || y < 60 || x > this.wide - 40 || y > this.high - 50) this.glide(a.seat.x, a.seat.y);
      });
      on(this.links, 'focusout', () => this.release());
    }
  };
})();
