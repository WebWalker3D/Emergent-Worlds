// Drawing tools shared by the maps. Nothing here knows about the simulation.
(() => {
  const random = seed => () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  const table = Float32Array.from({length: 65536}, random(2026));
  function noise(x, y, n) {
    const u = x / n, v = y / n, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
    const p = (i + j * 181) & 65535;
    return (table[p] * (1 - a) + table[(p + 1) & 65535] * a) * (1 - b)
      + (table[(p + 181) & 65535] * (1 - a) + table[(p + 182) & 65535] * a) * b;
  }
  // Finished artwork stays in ordinary memory, which leaves graphics memory to the model.
  // Only the canvas on the page may use the card: the other way round is very slow.
  const PLAIN = {willReadFrequently: true};
  function surface(w, h) {
    const canvas = typeof document === 'undefined' ? new OffscreenCanvas(w, h) : document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    canvas.getContext('2d', PLAIN);
    return canvas;
  }
  const SHADOW = 'shadow';

  // Every shape becomes whole-pixel rectangles, so nothing is anti-aliased.
  // Painters run twice for a sprite: once to measure it and once to draw it.
  function pen() {
    let ctx, S = 1, flip = false, dx = 0, dy = 0, area = null, next = random(1);
    let marks = {lamps: [], smokes: [], shades: []};
    function raw(x, y, w, h, c) {
      if (w <= 0 || h <= 0) return;
      if (flip) x = -x - w;
      if (area) {
        area[0] = Math.min(area[0], x); area[1] = Math.min(area[1], y);
        area[2] = Math.max(area[2], x + w); area[3] = Math.max(area[3], y + h);
        return;
      }
      ctx.fillStyle = c;
      ctx.fillRect(x + dx, y + dy, w, h);
    }
    let ax = 0, ay = 0; // where the current part sits within its object
    const p = {
      box(x, y, w, h, c) {
        x += ax; y += ay;
        const a = Math.round(x * S), b = Math.round(y * S);
        raw(a, b, w > 0 ? Math.max(1, Math.round((x + w) * S) - a) : 0,
          h > 0 ? Math.max(1, Math.round((y + h) * S) - b) : 0, c);
      },
      dot(x, y, c) { p.box(x, y, 1, 1, c); },
      oval(x, y, w, h, c) {
        x += ax; y += ay;
        if (c === SHADOW) {
          if (!area) marks.shades.push([(flip ? -x : x) * S, y * S, w * S, h * S]);
          return;
        }
        x = Math.round(x * S); y = Math.round(y * S); w *= S; h = Math.ceil(h * S);
        for (let t = -h; t <= h; t++) {
          const r = Math.round(w * Math.sqrt(1 - t * t / ((h + .25) * (h + .25))));
          raw(x - r, y + t, r * 2 + 1, 1, c);
        }
      },
      line(x, y, u, v, c, w = 1) {
        x = (x + ax) * S; y = (y + ay) * S; u = (u + ax) * S; v = (v + ay) * S;
        w = Math.max(1, Math.round(w * S * (S > 1 ? .85 : 1)));
        const n = Math.max(Math.abs(u - x), Math.abs(v - y), 1);
        for (let i = 0; i <= n; i++) raw(Math.round(x + (u - x) * i / n), Math.round(y + (v - y) * i / n), w, w, c);
      },
      poly(c, ...q) {
        let top = Infinity, bottom = -Infinity;
        for (let i = 0; i < q.length; i++) q[i] = (q[i] + (i % 2 ? ay : ax)) * S;
        for (let i = 1; i < q.length; i += 2) { top = Math.min(top, q[i]); bottom = Math.max(bottom, q[i]); }
        for (let y = Math.round(top); y < bottom; y++) {
          const xs = [];
          for (let i = 0, j = q.length - 2; i < q.length; j = i, i += 2)
            if ((q[i + 1] > y) !== (q[j + 1] > y))
              xs.push(Math.round(q[i] + (q[j] - q[i]) * (y - q[i + 1]) / (q[j + 1] - q[i + 1])));
          xs.sort((a, b) => a - b);
          for (let i = 0; i + 1 < xs.length; i += 2) raw(xs[i], y, xs[i + 1] - xs[i], 1, c);
        }
      },
      lamp(x, y, r) { if (!area) marks.lamps.push([(flip ? -x - ax : x + ax) * S, (y + ay) * S, r * S]); },
      smoke(x, y, size = 1) { if (!area) marks.smokes.push([(flip ? -x - ax : x + ax) * S, (y + ay) * S, size * S]); },
      shift(x, y, draw) {
        ax += x; ay += y;
        draw();
        ax -= x; ay -= y;
      },
      marks: () => marks,
      rand: () => next(),
      int: (a, b) => Math.floor(next() * (b - a + 1)) + a,
      pick: a => a[Math.floor(next() * a.length)],
      // Draw straight onto a canvas, with an offset instead of a sprite.
      on(target, x = 0, y = 0, options = {}) {
        ctx = target; dx = Math.round(x); dy = Math.round(y); S = options.scale || 1; flip = !!options.flip;
        area = null; next = random(options.seed || 1); marks = {lamps: [], smokes: [], shades: []};
        return p;
      },
      stamp(sheet, draw, options = {}) {
        S = options.scale || 1; flip = !!options.flip;
        marks = {lamps: [], smokes: [], shades: []};
        const box = area = [Infinity, Infinity, -Infinity, -Infinity];
        next = random(options.seed || 1);
        draw();
        area = null;
        const empty = box[0] === Infinity;
        const w = empty ? 1 : box[2] - box[0], h = empty ? 1 : box[3] - box[1];
        const slot = sheet.place(w, h);
        ctx = slot.ctx; dx = slot.x - (empty ? 0 : box[0]); dy = slot.y - (empty ? 0 : box[1]);
        next = random(options.seed || 1);
        if (!empty) draw();
        return {page: slot.page, sx: slot.x, sy: slot.y, w, h, ox: empty ? 0 : box[0], oy: empty ? 0 : box[1], ...marks};
      },
    };
    return p;
  }

  // Sprites are packed in rows on a few shared pages.
  class Sheet {
    constructor(width = 2048, height = 1024) { Object.assign(this, {width, height, pages: [], x: 0, y: 0, row: 0}); }
    place(w, h) {
      if (this.x + w > this.width) { this.x = 0; this.y += this.row; this.row = 0; }
      if (!this.pages.length || this.y + h > this.height) {
        const page = surface(this.width, Math.max(this.height, h));
        this.pages.push({page, ctx: page.getContext('2d')});
        this.x = this.y = this.row = 0;
      }
      const slot = {...this.pages.at(-1), x: this.x, y: this.y};
      this.x += w + 1;
      this.row = Math.max(this.row, h + 1);
      return slot;
    }
  }

  function finish(job) {
    let step;
    do step = job.next(); while (!step.done);
    return step.value;
  }
  const rgb = hex => parseInt(hex.slice(1), 16);
  globalThis.Pixels = {random, noise, surface, pen, Sheet, finish, rgb, SHADOW};
})();
