'use strict';
// ============================================================
// 地图：仿真实北美小镇
//   主街（商业街）+ 穿城公路 + 长短不一的支路 / 死胡同 + 住宅区
//   建筑沿街排布，门朝街道；大型建筑带停车场
// ============================================================
const WALL = 6, DOOR_GAP = 26, DANGER = 340;

// f = 临街面宽，d = 进深，setback = 离路边距离，gap = 与邻居间距
const SHOP = { f: [95, 125], d: [105, 130], setback: [6, 10], gap: [3, 8] };
const BTYPES = {
  house:       { name: '民宅',       floor: '#34302b', roof: '#6b5e4e', f: [100, 128], d: [88, 112], setback: [26, 44], gap: [22, 46], tv: 1 },
  vacant:      { name: '空置民宅',   floor: '#2f2c28', roof: '#4e4740', f: [100, 128], d: [88, 112], setback: [26, 44], gap: [22, 46] },
  // 小型商店（主街门面）
  gun:         { name: '枪店',       floor: '#3b2f2a', roof: '#8a4b3a', ...SHOP, stock: { pistol: 0.35, shotgun: 0.15, ammo: 2 }, register: [400, 700] },
  pawn:        { name: '当铺',       floor: '#352f36', roof: '#7a5a8a', ...SHOP, stock: { pistol: 0.1, ammo: 0.5, radio: 0.15, battery: 0.3 }, register: [300, 600] },
  outdoor:     { name: '户外用品店', floor: '#2f3a2c', roof: '#5a7a3a', ...SHOP, stock: { shotgun: 0.05, ammo: 0.5, food: 1, barricade: 0.5, bandage: 0.3 }, register: [200, 400] },
  pharmacy:    { name: '药店',       floor: '#2e3b36', roof: '#3a9a7a', ...SHOP, stock: { bandage: 1, antibiotic: 1 }, register: [200, 400] },
  clinic:      { name: '诊所',       floor: '#33393b', roof: '#9ab0b8', ...SHOP, stock: { bandage: 0.5, antibiotic: 0.5, bloodbag: 0.1 }, tv: 1 },
  convenience: { name: '便利店',     floor: '#3a3628', roof: '#d0a030', ...SHOP, stock: { food: 1.5, battery: 0.3, bandage: 0.2 }, register: [150, 350] },
  diner:       { name: '餐馆',       floor: '#3b2c2c', roof: '#c05a4a', ...SHOP, stock: { food: 1.2 }, register: [150, 350], tv: 1 },
  hardware:    { name: '五金店',     floor: '#38322c', roof: '#9a7a52', ...SHOP, stock: { barricade: 1.5, battery: 0.5, radio: 0.1 }, register: [200, 400] },
  electronics: { name: '电器行',     floor: '#2c3340', roof: '#4a7ac0', ...SHOP, stock: { radio: 0.3, battery: 1 }, register: [200, 400], tv: 1 },
  bank:        { name: '银行',       floor: '#36352a', roof: '#a08a3a', ...SHOP, f: [130, 150], d: [120, 140] },
  // 公共建筑 / 大型建筑
  police:      { name: '警察局·监狱', floor: '#2a3140', roof: '#3e5a8a', f: [180, 200], d: [140, 160], setback: [22, 30], gap: [10, 20], tv: 1 },
  fire:        { name: '消防站',     floor: '#3a2a2a', roof: '#b03030', f: [150, 170], d: [130, 140], setback: [34, 44], gap: [10, 20], parking: 1 },
  tvstation:   { name: '电视台',     floor: '#2e2e3a', roof: '#6a5ab0', f: [140, 160], d: [120, 130], setback: [28, 36], gap: [10, 20], tv: 1 },
  church:      { name: '教堂',       floor: '#363238', roof: '#9a8aa8', f: [120, 140], d: [150, 170], setback: [30, 40], gap: [14, 24] },
  school:      { name: '学校',       floor: '#3a352c', roof: '#b0864a', f: [220, 250], d: [150, 170], setback: [44, 54], gap: [14, 24], tv: 1, parking: 1 },
  market:      { name: '超市',       floor: '#3a3a2e', roof: '#c9a640', f: [210, 250], d: [150, 170], setback: [70, 82], gap: [14, 24], stock: { food: 7, battery: 0.7, radio: 0.2 }, register: [300, 600], parking: 1 },
  hospital:    { name: '医院',       floor: '#3a3f40', roof: '#d8d8d8', f: [210, 230], d: [160, 180], setback: [52, 62], gap: [14, 24], stock: { bloodbag: 0.3, bandage: 0.5, antibiotic: 0.3 }, tv: 1, parking: 1 },
  motel:       { name: '汽车旅馆',   floor: '#3a2e38', roof: '#a0587a', f: [220, 250], d: [95, 110], setback: [52, 62], gap: [14, 24], register: [300, 500], tv: 1, parking: 1 },
  gas:         { name: '加油站',     floor: '#333333', roof: '#c0402e', f: [110, 120], d: [78, 90], setback: [72, 82], gap: [14, 24], register: [200, 500], parking: 1, pumps: 1 },
  // 空地
  park:        { name: '公园', open: 1, f: [170, 230], d: [140, 190], setback: [14, 22], gap: [14, 24] },
  farm:        { name: '农场', open: 1, f: [340, 420], d: [240, 300], setback: [14, 22], gap: [14, 24] },
  lake:        { name: '湖',   open: 1, f: [260, 320], d: [190, 240], setback: [30, 40], gap: [14, 24] },
};

function townPlan(N) {
  const small = ['gun', 'pharmacy', 'convenience', 'diner', 'hardware', 'electronics', 'pawn', 'outdoor', 'clinic', 'bank'];
  if (N >= 48) small.push('convenience', 'diner');
  if (N >= 96) small.push('convenience', 'diner', 'pharmacy', 'gun');
  const civic = ['police', 'fire', 'tvstation', 'church'];
  const big = ['market', 'hospital', 'motel', 'gas', 'school'];
  if (N >= 96) big.push('gas');
  return { small, civic, big };
}

let MAP = null;

// ---------------- 生成 ----------------
function genMap(nPlayers, nNpcs) {
  const houses = Math.ceil(nNpcs / 2.5) + Math.ceil(nPlayers / 3);
  let S = 560 + Math.sqrt(houses) * 95;
  for (let attempt = 0; attempt < 14; attempt++) {
    const m = tryTown(S, nPlayers, nNpcs);
    if (m) return m;
    S *= 1.1;
  }
  throw new Error('地图生成失败');
}

function tryTown(S, nPlayers, nNpcs) {
  const m = { S, streets: [], claims: [], buildings: [], solids: [], grid: new Map(), stamp: 0, bgrid: new Map() };
  MAP = m;
  genStreets(m, S);
  const sides = makeSides(m, S);
  const plan = townPlan(nPlayers);
  const counts = {};
  for (const t of [...plan.small, ...plan.civic, ...plan.big]) counts[t] = (counts[t] || 0) + 1;
  const ctx = { N: nPlayers, counts };

  const mainSides = sides.filter(sd => sd.s.kind === 'main');
  const nearSides = sides.filter(sd => sd.s.kind === 'street' && sd.near).sort((a, b) => Math.abs(a.s.x1) - Math.abs(b.s.x1));
  const hwSides = sides.filter(sd => sd.s.kind === 'highway');
  const place = (type, list) => { for (const sd of list) { const b = placeOnSide(m, sd, type, ctx); if (b) return b; } return null; };

  // 1. 主街门面：小商店 + 公共建筑
  for (const t of U.shuffle([...plan.small, ...plan.civic])) if (!place(t, [...U.shuffle(mainSides.slice()), ...nearSides, ...hwSides])) return null;
  // 2. 大型建筑：公路边、靠近主街的支路
  for (const t of plan.big) if (!place(t, [...U.shuffle(hwSides.slice()), ...nearSides, ...mainSides])) return null;
  // 3. 农场、湖放在镇子边缘
  const outer = sides.slice().sort((a, b) => b.far - a.far);
  for (const t of ['farm', 'lake']) {
    let ok = false;
    for (const sd of outer.slice(0, 8)) { if (placeAtFarEnd(m, sd, t, ctx)) { ok = true; break; } }
    if (!ok) return null;
  }
  // 4. 住宅：NPC 住宅、玩家住宅、空置住宅、公园
  const resSides = U.shuffle(sides.filter(sd => sd.s.kind !== 'highway' || !sd.near));
  const want = [];
  for (let i = 0; i < Math.ceil(nNpcs / 2.5); i++) want.push('npc');
  for (let i = 0; i < Math.ceil(nPlayers / 3); i++) want.push('player');
  for (let i = 0; i < Math.ceil(want.length * 0.18); i++) want.push('vacant');
  for (let i = 0; i < 2 + Math.floor(want.length / 25); i++) want.push('park');
  U.shuffle(want);
  let si = 0;
  for (const kind of want) {
    let b = null;
    for (let tries = 0; tries < resSides.length && !b; tries++) {
      const sd = resSides[(si + tries) % resSides.length];
      b = placeOnSide(m, sd, kind === 'park' ? 'park' : kind === 'vacant' ? 'vacant' : 'house', ctx);
      if (b) si = (si + tries + 1) % resSides.length; // 轮流在不同街道上建，避免挤在一起
    }
    if (!b) return null;
    if (kind === 'npc') b.forNpc = true;
    if (kind === 'player') b.forPlayer = true;
  }

  finalizeTown(m);
  return m;
}

function addStreet(m, x1, y1, x2, y2, w, kind, near) {
  const s = { x1: Math.min(x1, x2), y1: Math.min(y1, y2), x2: Math.max(x1, x2), y2: Math.max(y1, y2), w, kind, near: !!near };
  s.h = s.y1 === s.y2;
  m.streets.push(s);
  return s;
}

function genStreets(m, S) {
  const hwX = Math.round(S * 0.78 + U.range(-40, 40));
  const midX = Math.round(U.range(-0.15, 0.1) * S);
  // 主街：从镇子西边一直通到公路，再出镇（出镇部分在危险区）
  addStreet(m, -S - 1400, 0, -S, 0, 56, 'main');
  addStreet(m, -S, 0, midX, 0, 56, 'main');
  addStreet(m, midX, 0, hwX, 0, 56, 'main');
  // 穿城公路：南北贯通，两头出镇
  addStreet(m, hwX, -S * 1.05 - 1400, hwX, -S * 1.05, 62, 'highway');
  addStreet(m, hwX, -S * 1.05, hwX, 0, 62, 'highway', true);
  addStreet(m, hwX, 0, hwX, S * 1.05, 62, 'highway', true);
  addStreet(m, hwX, S * 1.05, hwX, S * 1.05 + 1400, 62, 'highway');
  // 南北向支路：间距不一，长短不一，有的只往一边延伸
  const cross = [];
  const xs = [midX];
  for (let x = midX - U.range(250, 340); x > -S * 0.95; x -= U.range(250, 360)) xs.push(Math.round(x));
  for (let x = midX + U.range(250, 340); x < hwX - 230; x += U.range(250, 360)) xs.push(Math.round(x));
  xs.sort((a, b) => a - b);
  for (const x of xs) {
    let up = U.chance(0.15) ? 0 : Math.round(U.range(0.45, 1.0) * S);
    let dn = U.chance(0.15) ? 0 : Math.round(U.range(0.45, 1.0) * S);
    if (!up && !dn) up = Math.round(S * 0.6);
    const c = { x, up, dn, segs: [] };
    if (up) c.segs.push(addStreet(m, x, -up, x, 0, 44, 'street', true));
    if (dn) c.segs.push(addStreet(m, x, 0, x, dn, 44, 'street', true));
    cross.push(c);
  }
  // 东西向住宅街：连接几条支路，有的一头是死胡同
  for (const sign of [-1, 1]) {
    for (let y = U.range(300, 360); y < S * 0.98; y += U.range(300, 370)) {
      const yy = Math.round(sign * y);
      const cov = cross.filter(c => (sign < 0 ? c.up : c.dn) >= y - 1);
      if (!cov.length) continue;
      const i0 = U.int(0, cov.length - 1), i1 = Math.min(cov.length - 1, i0 + U.int(0, 3));
      let xa = cov[i0].x, xb = cov[i1].x;
      if (i0 === i1 || U.chance(0.35)) {
        if (U.chance(0.5)) xb = Math.min(xb + Math.round(U.range(170, 290)), hwX - 90);
        else xa = Math.max(xa - Math.round(U.range(170, 290)), Math.round(-S));
      }
      if (hwX - xb < 340 && U.chance(0.6)) xb = hwX;
      if (xb - xa < 150) continue;
      addStreet(m, xa, yy, xb, yy, 40, 'res');
      // 支路差一点没接上的，顺手接上
      for (const c of cross) {
        if (c.x <= xa || c.x >= xb) continue;
        const reach = sign < 0 ? c.up : c.dn;
        if (reach < y && y - reach < 140) {
          const seg = c.segs.find(s => sign < 0 ? s.y2 <= 0 && s.y1 < 0 : s.y1 >= 0 && s.y2 > 0);
          if (seg) { if (sign < 0) seg.y1 = yy; else seg.y2 = yy; if (sign < 0) c.up = y; else c.dn = y; }
        }
      }
    }
  }
  // 死胡同末端的回车圆盘
  m.bulbs = [];
  for (const s of m.streets) {
    if (s.kind !== 'res' && s.kind !== 'street') continue;
    const ends = s.h ? [[s.x1, s.y1], [s.x2, s.y1]] : [[s.x1, s.y1], [s.x1, s.y2]];
    for (const [x, y] of ends) if (!touchesOther(m, s, x, y)) m.bulbs.push({ x, y, r: s.w * 0.95 });
  }
  m.hwX = hwX;
}
function touchesOther(m, s, x, y) {
  for (const t of m.streets) {
    if (t === s) continue;
    if (x >= t.x1 - 1 && x <= t.x2 + 1 && y >= t.y1 - 1 && y <= t.y2 + 1) return true;
  }
  return false;
}
function streetRect(s) {
  return s.h ? { x: s.x1 - s.w / 2, y: s.y1 - s.w / 2, w: s.x2 - s.x1 + s.w, h: s.w }
    : { x: s.x1 - s.w / 2, y: s.y1 - s.w / 2, w: s.w, h: s.y2 - s.y1 + s.w };
}
function overlap(a, b, m) { return a.x < b.x + b.w + m && a.x + a.w + m > b.x && a.y < b.y + b.h + m && a.y + a.h + m > b.y; }

// 每条街的两侧各是一个"临街面"，带一个从路口向外推进的游标
function makeSides(m, S) {
  const sides = [];
  const lim = S * 1.06;
  for (const s of m.streets) {
    const a = s.h ? s.x1 : s.y1, b = s.h ? s.x2 : s.y2;
    const lo = Math.max(a, -lim), hi = Math.min(b, lim);
    if (hi - lo < 90) continue;
    // 游标方向：从靠近镇中心（主街 / 公路交口）的一端向外
    const fromHi = s.h ? Math.abs(hi) < Math.abs(lo) && s.kind !== 'res' : Math.abs(hi) < Math.abs(lo);
    for (const perp of [-1, 1]) {
      const sd = { s, perp, lo, hi, dir: fromHi ? -1 : 1, near: s.near, far: Math.max(Math.abs(lo), Math.abs(hi)) + (s.h ? Math.abs(s.y1) : Math.abs(s.x1)) * 0.5 };
      sd.cur = sd.dir > 0 ? lo + s.w / 2 + 8 : hi - s.w / 2 - 8;
      if (s.kind === 'main' && s.x1 < -S - 10) continue; // 出镇路段不建房
      if (s.kind === 'highway' && !s.near) continue;
      sides.push(sd);
    }
  }
  return sides;
}

function buildingRects(sd, f, d, setback) {
  const s = sd.s, half = s.w / 2;
  if (s.h) {
    const y0 = s.y1;
    if (sd.perp < 0) return { r: { x: 0, y: y0 - half - setback - d, w: f, h: d }, claimY: [y0 - half - setback - d, y0 - half - 6], door: 'S' };
    return { r: { x: 0, y: y0 + half + setback, w: f, h: d }, claimY: [y0 + half + 6, y0 + half + setback + d], door: 'N' };
  }
  const x0 = s.x1;
  if (sd.perp < 0) return { r: { x: x0 - half - setback - d, y: 0, w: d, h: f }, claimX: [x0 - half - setback - d, x0 - half - 6], door: 'E' };
  return { r: { x: x0 + half + setback, y: 0, w: d, h: f }, claimX: [x0 + half + 6, x0 + half + setback + d], door: 'W' };
}

function fits(m, rect, margin) {
  for (const s of m.streets) if (overlap(rect, streetRect(s), 4)) return false;
  for (const b of m.bulbs) if (overlap(rect, { x: b.x - b.r, y: b.y - b.r, w: b.r * 2, h: b.r * 2 }, 4)) return false;
  for (const c of m.claims) if (overlap(rect, c, margin)) return false;
  return true;
}

// 沿临街面推进游标，找到第一个放得下的位置
function placeOnSide(m, sd, type, ctx, startAt, dirOverride) {
  const def = BTYPES[type];
  const f = Math.round(U.range(def.f[0], def.f[1])), d = Math.round(U.range(def.d[0], def.d[1]));
  const setback = Math.round(U.range(def.setback[0], def.setback[1]));
  const gap = Math.round(U.range(def.gap[0], def.gap[1]));
  const margin = type === 'house' || type === 'vacant' ? 14 : def.open ? 10 : 2;
  const dir = dirOverride || sd.dir;
  let c = startAt !== undefined ? startAt : sd.cur;
  const geo = buildingRects(sd, f, d, setback);
  for (let guard = 0; guard < 400; guard++) {
    const a = dir > 0 ? c : c - f;
    if (a < sd.lo || a + f > sd.hi) return null;
    const r = Object.assign({}, geo.r);
    if (sd.s.h) r.x = a; else r.y = a;
    const claim = sd.s.h ? { x: r.x, y: geo.claimY[0], w: f, h: geo.claimY[1] - geo.claimY[0] } : { x: geo.claimX[0], y: r.y, w: geo.claimX[1] - geo.claimX[0], h: f };
    if (fits(m, claim, margin)) {
      if (startAt === undefined) sd.cur = dir > 0 ? a + f + gap : a - gap;
      m.claims.push(claim);
      return makeBuilding(m, type, r, geo.door, sd, claim, ctx);
    }
    c += dir * 16;
  }
  return null;
}
function placeAtFarEnd(m, sd, type, ctx) {
  const start = sd.dir > 0 ? sd.hi - 10 : sd.lo + 10;
  return placeOnSide(m, sd, type, ctx, start, -sd.dir);
}

function makeBuilding(m, type, r, side, sd, claim, ctx) {
  const def = BTYPES[type];
  const b = {
    id: m.buildings.length, type, name: def.name, open: !!def.open,
    x: r.x, y: r.y, w: r.w, h: r.h, street: sd.s, side,
    walls: [], door: null, doorIn: null, doorOut: null, tv: !!def.tv,
    stock: null, register: 0, vault: 0, cell: null, residents: [], parking: null,
  };
  b.cx = b.x + b.w / 2; b.cy = b.y + b.h / 2;
  m.buildings.push(b);
  if (def.parking || def.pumps) {
    b.parking = { x: claim.x, y: claim.y, w: claim.w, h: claim.h };
    b.pumps = !!def.pumps;
  }
  if (b.open) {
    const nrm = { N: [0, -1], S: [0, 1], W: [-1, 0], E: [1, 0] }[side];
    b.doorOut = { x: b.cx + nrm[0] * (b.w / 2 + 10), y: b.cy + nrm[1] * (b.h / 2 + 10) };
    if (side === 'N' || side === 'S') b.doorOut.y = side === 'N' ? b.y - 10 : b.y + b.h + 10;
    else b.doorOut.x = side === 'W' ? b.x - 10 : b.x + b.w + 10;
    b.doorIn = { x: b.cx, y: b.cy };
    return b;
  }
  const extra = extraDoors(type).map(k => k === 'back' ? OPPOSITE[side] : U.pick(PERP[side]));
  const room = makeRoom(b, side, false, extra);
  b.walls = room.walls; b.door = room.door; b.doors = room.doors; b.doorIn = room.inP; b.doorOut = room.outP;

  const N = ctx.N, cnt = ctx.counts[type] || 1;
  if (def.stock) {
    b.stock = {};
    for (const k in def.stock) b.stock[k] = Math.ceil(N * def.stock[k] / cnt);
    b.isShop = true;
  }
  if (type === 'house') b.stock = { food: U.int(0, 2), bandage: U.chance(0.3) ? 1 : 0 };
  if (type === 'vacant') b.stock = { food: U.int(1, 4), bandage: U.int(0, 2), antibiotic: U.chance(0.25) ? 1 : 0, battery: U.int(0, 1), ammo: U.chance(0.15) ? 1 : 0 };
  if (def.register) b.register = U.int(def.register[0], def.register[1]);
  if (type === 'bank') b.vault = N * 150;

  if (type === 'police') { // 牢房：占远离大门的一半，门朝建筑内部
    const opp = { W: 'E', E: 'W', N: 'S', S: 'N' }[side];
    const c = { x: b.x, y: b.y, w: b.w, h: b.h };
    if (opp === 'E') { c.x = b.x + b.w / 2; c.w = b.w / 2; }
    if (opp === 'W') c.w = b.w / 2;
    if (opp === 'S') { c.y = b.y + b.h / 2; c.h = b.h / 2; }
    if (opp === 'N') c.h = b.h / 2;
    const cellRoom = makeRoom(c, side, true);
    cellRoom.door.hp = cellRoom.door.maxHp = CONFIG.cellDoorHp;
    b.cell = { x: c.x, y: c.y, w: c.w, h: c.h, cx: c.x + c.w / 2, cy: c.y + c.h / 2, door: cellRoom.door, doorIn: cellRoom.inP, doorOut: cellRoom.outP };
    b.walls = b.walls.concat(cellRoom.walls);
  }
  return b;
}

// 生成一个带门的矩形房间：四面墙；side 是正门，extra 是其他门（后门 / 侧门）
function makeRoom(r, side, locked, extra) {
  const { x, y, w, h } = r, T = WALL, G = DOOR_GAP;
  const walls = [], doors = {};
  const wall = (wx, wy, ww, wh) => walls.push({ kind: 'wall', x: wx, y: wy, w: ww, h: wh });
  const has = (s) => s === side || (extra && extra.includes(s));
  const half = (len) => (len - G) / 2;
  if (has('N')) { wall(x, y, half(w), T); wall(x + half(w) + G, y, half(w), T); doors.N = { x: x + half(w), y, w: G, h: T }; }
  else wall(x, y, w, T);
  if (has('S')) { wall(x, y + h - T, half(w), T); wall(x + half(w) + G, y + h - T, half(w), T); doors.S = { x: x + half(w), y: y + h - T, w: G, h: T }; }
  else wall(x, y + h - T, w, T);
  if (has('W')) { wall(x, y, T, half(h)); wall(x, y + half(h) + G, T, half(h)); doors.W = { x, y: y + half(h), w: T, h: G }; }
  else wall(x, y, T, h);
  if (has('E')) { wall(x + w - T, y, T, half(h)); wall(x + w - T, y + half(h) + G, T, half(h)); doors.E = { x: x + w - T, y: y + half(h), w: T, h: G }; }
  else wall(x + w - T, y, T, h);
  for (const k in doors) Object.assign(doors[k], { kind: 'door', hp: CONFIG.doorHp, maxHp: CONFIG.doorHp, broken: false, locked, main: k === side });
  const door = doors[side];
  const dcx = door.x + door.w / 2, dcy = door.y + door.h / 2;
  const nrm = { N: [0, -1], S: [0, 1], W: [-1, 0], E: [1, 0] }[side];
  return { walls, door, doors: Object.values(doors), outP: { x: dcx + nrm[0] * 18, y: dcy + nrm[1] * 18 }, inP: { x: dcx - nrm[0] * 18, y: dcy - nrm[1] * 18 } };
}
const OPPOSITE = { N: 'S', S: 'N', W: 'E', E: 'W' };
const PERP = { N: ['W', 'E'], S: ['W', 'E'], W: ['N', 'S'], E: ['N', 'S'] };
// 后门 / 侧门：民宅、商店有后门；大型建筑再加一个侧门；警察局只有正门（后面是牢房）
function extraDoors(type) {
  const def = BTYPES[type];
  if (type === 'police' || def.open) return [];
  const extra = [];
  if (type === 'house' || type === 'vacant') { if (U.chance(0.8)) extra.push('back'); }
  else extra.push('back');
  if (def.parking && type !== 'gas') extra.push('side');
  return extra;
}

// 平移到世界坐标、确定安全区、建道路图和空间索引
function finalizeTown(m) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const grow = (r) => { x0 = Math.min(x0, r.x); y0 = Math.min(y0, r.y); x1 = Math.max(x1, r.x + r.w); y1 = Math.max(y1, r.y + r.h); };
  for (const b of m.buildings) grow(b);
  for (const s of m.streets) { if (s.kind === 'main' && s.x1 < -m.S - 10) continue; if (s.kind === 'highway' && !s.near) continue; grow(streetRect(s)); }
  const pad = 110;
  const ox = DANGER + pad - x0, oy = DANGER + pad - y0;
  m.W = Math.round(x1 - x0 + 2 * (DANGER + pad));
  m.H = Math.round(y1 - y0 + 2 * (DANGER + pad));
  m.safe = { x0: DANGER, y0: DANGER, x1: m.W - DANGER, y1: m.H - DANGER };
  const mv = (p) => { p.x += ox; p.y += oy; };
  for (const s of m.streets) {
    s.x1 += ox; s.x2 += ox; s.y1 += oy; s.y2 += oy;
    // 出镇路段裁到世界边缘
    s.x1 = Math.max(s.x1, 0); s.y1 = Math.max(s.y1, 0); s.x2 = Math.min(s.x2, m.W); s.y2 = Math.min(s.y2, m.H);
  }
  for (const bl of m.bulbs) mv(bl);
  for (const b of m.buildings) {
    mv(b); b.cx += ox; b.cy += oy;
    if (b.parking) mv(b.parking);
    for (const w of b.walls) mv(w);
    for (const d of b.doors || []) mv(d);
    if (b.doorIn) { mv(b.doorIn); mv(b.doorOut); }
    if (b.cell) { mv(b.cell); b.cell.cx += ox; b.cell.cy += oy; mv(b.cell.door); mv(b.cell.doorIn); mv(b.cell.doorOut); }
    for (const w of b.walls) m.solids.push(w);
    for (const d of b.doors || []) m.solids.push(d);
    if (b.cell) m.solids.push(b.cell.door);
  }
  buildRoadGraph(m);
  for (const b of m.buildings) b.entry = entryOnStreet(m, b.street, b.doorOut.x, b.doorOut.y);
  for (const b of m.buildings) { // 建筑空间索引
    for (let ix = Math.floor(b.x / 160); ix <= Math.floor((b.x + b.w) / 160); ix++)
      for (let iy = Math.floor(b.y / 160); iy <= Math.floor((b.y + b.h) / 160); iy++) {
        const k = gridKey(ix, iy);
        if (!m.bgrid.has(k)) m.bgrid.set(k, []);
        m.bgrid.get(k).push(b);
      }
  }
  buildGrid();
}

// ---------------- 道路图（节点 = 路口 / 端点，全源最短路预计算）----------------
function buildRoadGraph(m) {
  const nodes = [], key = new Map();
  const nid = (x, y) => {
    const k = Math.round(x) + ',' + Math.round(y);
    let i = key.get(k);
    if (i === undefined) { i = nodes.length; nodes.push({ x: Math.round(x), y: Math.round(y) }); key.set(k, i); }
    return i;
  };
  for (const s of m.streets) s.cuts = s.h ? [s.x1, s.x2] : [s.y1, s.y2];
  for (const a of m.streets) {
    if (!a.h) continue;
    for (const b of m.streets) {
      if (b.h) continue;
      if (b.x1 >= a.x1 - 1 && b.x1 <= a.x2 + 1 && a.y1 >= b.y1 - 1 && a.y1 <= b.y2 + 1) {
        a.cuts.push(U.clamp(b.x1, a.x1, a.x2)); b.cuts.push(U.clamp(a.y1, b.y1, b.y2));
      }
    }
  }
  const edges = [];
  for (const s of m.streets) {
    const ps = [...new Set(s.cuts.map(v => Math.round(v)))].sort((p, q) => p - q);
    s.edges = [];
    for (let i = 0; i + 1 < ps.length; i++) {
      const a = s.h ? nid(ps[i], s.y1) : nid(s.x1, ps[i]);
      const b = s.h ? nid(ps[i + 1], s.y1) : nid(s.x1, ps[i + 1]);
      if (a === b) continue;
      const e = { a, b, s, len: Math.abs(ps[i + 1] - ps[i]), idx: edges.length };
      edges.push(e); s.edges.push(e);
    }
  }
  const V = nodes.length;
  const D = new Float32Array(V * V).fill(Infinity), NX = new Int32Array(V * V).fill(-1);
  for (let i = 0; i < V; i++) { D[i * V + i] = 0; NX[i * V + i] = i; }
  for (const e of edges) {
    if (e.len < D[e.a * V + e.b]) { D[e.a * V + e.b] = D[e.b * V + e.a] = e.len; NX[e.a * V + e.b] = e.b; NX[e.b * V + e.a] = e.a; }
  }
  for (let k = 0; k < V; k++) for (let i = 0; i < V; i++) {
    const dik = D[i * V + k];
    if (dik === Infinity) continue;
    for (let j = 0; j < V; j++) {
      const v = dik + D[k * V + j];
      if (v < D[i * V + j]) { D[i * V + j] = v; NX[i * V + j] = NX[i * V + k]; }
    }
  }
  m.nodes = nodes; m.edges = edges; m.D = D; m.NX = NX; m.V = V;
  m.safeEdges = edges.filter(e => inSafe((nodes[e.a].x + nodes[e.b].x) / 2, (nodes[e.a].y + nodes[e.b].y) / 2));
}

function projectOnEdge(e, x, y) {
  const A = MAP.nodes[e.a], B = MAP.nodes[e.b];
  if (A.y === B.y) return { x: U.clamp(x, Math.min(A.x, B.x), Math.max(A.x, B.x)), y: A.y, e: e.idx };
  return { x: A.x, y: U.clamp(y, Math.min(A.y, B.y), Math.max(A.y, B.y)), e: e.idx };
}
function entryOnStreet(m, s, x, y) {
  let best = null, bd = Infinity;
  for (const e of s.edges) { const p = projectOnEdge(e, x, y); const d = U.d2(p.x, p.y, x, y); if (d < bd) { bd = d; best = p; } }
  return best;
}

// ---- 空间哈希（墙 + 门 + 路障）----
const GRID_CELL = 64;
function gridKey(ix, iy) { return ix * 100000 + iy; }
function gridInsert(s) {
  const x0 = Math.floor(s.x / GRID_CELL), x1 = Math.floor((s.x + s.w) / GRID_CELL);
  const y0 = Math.floor(s.y / GRID_CELL), y1 = Math.floor((s.y + s.h) / GRID_CELL);
  for (let ix = x0; ix <= x1; ix++) for (let iy = y0; iy <= y1; iy++) {
    const k = gridKey(ix, iy);
    let arr = MAP.grid.get(k);
    if (!arr) { arr = []; MAP.grid.set(k, arr); }
    arr.push(s);
  }
}
function buildGrid() { MAP.grid.clear(); for (const s of MAP.solids) gridInsert(s); }
function addSolid(s) { MAP.solids.push(s); gridInsert(s); }

function querySolids(x0, y0, x1, y1, out) {
  out.length = 0;
  const st = ++MAP.stamp;
  const ix0 = Math.floor(x0 / GRID_CELL), ix1 = Math.floor(x1 / GRID_CELL);
  const iy0 = Math.floor(y0 / GRID_CELL), iy1 = Math.floor(y1 / GRID_CELL);
  for (let ix = ix0; ix <= ix1; ix++) for (let iy = iy0; iy <= iy1; iy++) {
    const arr = MAP.grid.get(gridKey(ix, iy));
    if (!arr) continue;
    for (const s of arr) { if (s._st !== st) { s._st = st; out.push(s); } }
  }
  return out;
}
const _qbuf = [];
// 某点是否在实体障碍里（视线/子弹用）：墙 + 未破坏的门（可选）
function pointBlocked(x, y, doorsBlock) {
  querySolids(x, y, x, y, _qbuf);
  for (const s of _qbuf) {
    if (s.dead) continue;
    if (s.kind === 'barricade') continue;
    if (s.kind === 'door' && (!doorsBlock || s.broken)) continue;
    if (x >= s.x && x <= s.x + s.w && y >= s.y && y <= s.y + s.h) return true;
  }
  return false;
}
function hasLOS(ax, ay, bx, by, doorsBlock) {
  const d = Math.hypot(bx - ax, by - ay);
  const steps = Math.ceil(d / 7);
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    if (pointBlocked(ax + (bx - ax) * t, ay + (by - ay) * t, doorsBlock)) return false;
  }
  return true;
}
// 射线碰到墙的距离
function rayWallDist(x, y, ang, range) {
  const dx = Math.cos(ang), dy = Math.sin(ang);
  for (let d = 6; d < range; d += 5) if (pointBlocked(x + dx * d, y + dy * d, true)) return d;
  return range;
}

// ---- 位置查询 ----
function buildingAt(x, y) {
  const arr = MAP.bgrid.get(gridKey(Math.floor(x / 160), Math.floor(y / 160)));
  if (!arr) return null;
  for (const b of arr) if (!b.open && x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h) return b;
  return null;
}
function inCell(b, x, y) { return !!(b && b.cell && U.inRect(b.cell, x, y)); }
function inSafe(x, y) { const s = MAP.safe; return x > s.x0 && x < s.x1 && y > s.y0 && y < s.y1; }

// ---- 导航：建筑门 → 道路图最短路 → 目标建筑门 ----
function roadEntry(x, y) {
  const cand = [];
  for (const e of MAP.edges) { const p = projectOnEdge(e, x, y); cand.push({ p, d: U.d2(p.x, p.y, x, y) }); }
  cand.sort((a, b) => a.d - b.d);
  for (let i = 0; i < Math.min(4, cand.length); i++) if (hasLOS(x, y, cand[i].p.x, cand[i].p.y, false)) return cand[i].p;
  return cand[0].p;
}
function roadPath(ea, eb) {
  if (ea.e === eb.e) return [];
  const A = MAP.edges[ea.e], B = MAP.edges[eb.e], V = MAP.V, N = MAP.nodes;
  let best = null, bc = Infinity;
  for (const i of [A.a, A.b]) for (const k of [B.a, B.b]) {
    const c = Math.hypot(N[i].x - ea.x, N[i].y - ea.y) + MAP.D[i * V + k] + Math.hypot(N[k].x - eb.x, N[k].y - eb.y);
    if (c < bc) { bc = c; best = [i, k]; }
  }
  if (!best || bc === Infinity) return [];
  const path = [];
  let u = best[0];
  path.push({ x: N[u].x, y: N[u].y });
  for (let g = 0; u !== best[1] && g < 400; g++) { u = MAP.NX[u * V + best[1]]; if (u < 0) break; path.push({ x: N[u].x, y: N[u].y }); }
  return path;
}
function navRoute(fx, fy, tx, ty) {
  const bF = buildingAt(fx, fy), bT = buildingAt(tx, ty);
  const cF = inCell(bF, fx, fy), cT = inCell(bT, tx, ty);
  const route = [];
  if (bF && bF === bT) {
    if (cF && !cT) route.push(bF.cell.doorIn, bF.cell.doorOut);
    if (!cF && cT) route.push(bF.cell.doorOut, bF.cell.doorIn);
    route.push({ x: tx, y: ty });
    return route;
  }
  if (!bF && !bT && U.d2(fx, fy, tx, ty) < 300 * 300 && hasLOS(fx, fy, tx, ty, false)) return [{ x: tx, y: ty }];
  let ea;
  if (bF) {
    if (cF) route.push(bF.cell.doorIn, bF.cell.doorOut);
    route.push(bF.doorIn, bF.doorOut);
    ea = bF.entry;
  } else ea = roadEntry(fx, fy);
  const tail = [];
  let eb;
  if (bT) {
    tail.push(bT.doorOut, bT.doorIn);
    if (cT) tail.push(bT.cell.doorOut, bT.cell.doorIn);
    eb = bT.entry;
  } else eb = roadEntry(tx, ty);
  tail.push({ x: tx, y: ty });
  route.push({ x: ea.x, y: ea.y }, ...roadPath(ea, eb), { x: eb.x, y: eb.y }, ...tail);
  return route;
}
// 建筑内部随机一点（避开牢房）
function pointInBuilding(b) {
  for (let i = 0; i < 10; i++) {
    const x = U.range(b.x + 18, b.x + b.w - 18), y = U.range(b.y + 18, b.y + b.h - 18);
    if (!inCell(b, x, y)) return { x, y };
  }
  return { x: b.doorIn.x, y: b.doorIn.y };
}
function randomRoadPoint() {
  const e = U.pick(MAP.safeEdges), A = MAP.nodes[e.a], B = MAP.nodes[e.b], t = U.rand();
  return { x: A.x + (B.x - A.x) * t, y: A.y + (B.y - A.y) * t };
}
