'use strict';
// 通用工具：可复现随机数、几何
const U = {
  _r: Math.random,
  seed(s) {
    let a = s >>> 0;
    U._r = function () {
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  },
  rand() { return U._r(); },
  range(a, b) { return a + (b - a) * U._r(); },
  int(a, b) { return Math.floor(a + (b - a + 1) * U._r()); },
  pick(arr) { return arr[Math.floor(U._r() * arr.length)]; },
  chance(p) { return U._r() < p; },
  shuffle(arr) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(U._r() * (i + 1));
      const tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp;
    }
    return arr;
  },
  clamp(v, a, b) { return v < a ? a : v > b ? b : v; },
  dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); },
  d2(ax, ay, bx, by) { const dx = ax - bx, dy = ay - by; return dx * dx + dy * dy; },
  angDiff(a, b) {
    let d = (b - a) % (Math.PI * 2);
    if (d > Math.PI) d -= Math.PI * 2;
    if (d < -Math.PI) d += Math.PI * 2;
    return d;
  },
  inRect(r, x, y) { return x > r.x && x < r.x + r.w && y > r.y && y < r.y + r.h; },
};
