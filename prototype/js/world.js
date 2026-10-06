'use strict';
// ============================================================
// 世界与规则引擎：时间、阶段、感染、监狱、经济、新闻、战斗
// ============================================================
let W = null;
const HOOKS = { toast() {}, openShop() {}, death() {} }; // 由 UI 覆盖；无界面测试时为空

const LIMBS = ['arm', 'arm', 'arm', 'leg', 'leg', 'leg', 'torso', 'torso', 'head'];
const LIMB_NAME = { arm: '手臂', leg: '腿', torso: '躯干', head: '头部' };

function newWorld(opts) {
  U.seed(opts.seed);
  CONFIG.players = opts.players;
  CONFIG.daySeconds = opts.daySeconds;
  const N = opts.players, NN = Math.round(N * CONFIG.npcRatio);
  genMap(N, NN);
  W = {
    t: 0, ents: [], bags: [], tracers: [], floats: [], events: [], news: [], heard: [], samples: [],
    stats: { jailed: 0, bailed: 0, escaped: 0, vault: 0, register: 0, transfusions: 0, amputations: 0, cured: 0, abxDoses: 0, bites: 0, infections: 0, trades: 0 },
    mode: opts.mode, userId: opts.mode === 'play' ? 0 : -1, godView: opts.mode !== 'play',
    ended: false, endReason: '', endT: 0, outbreakDone: false, lastDay: 0, npcDepletedAt: null, nextSample: 0,
    police: MAP.buildings.find(b => b.type === 'police'), N, NN,
  };
  const pHouses = MAP.buildings.filter(b => b.forPlayer);
  const nHouses = MAP.buildings.filter(b => b.forNpc);
  for (let i = 0; i < N; i++) {
    const isUser = i === 0 && opts.mode === 'play';
    const prof = isUser && opts.prof && opts.prof !== 'random' ? opts.prof : U.pick(PROF_KEYS);
    W.ents.push(makePlayer(i, prof, pHouses[Math.floor(i / 3) % pHouses.length], isUser));
  }
  const workplaces = MAP.buildings.filter(b => !b.open && b.type !== 'house' && b.type !== 'vacant');
  const shops = MAP.buildings.filter(b => b.isShop);
  for (let i = 0; i < NN; i++) {
    const npc = makeNpc(N + i, nHouses[Math.floor(i / 2.5) % nHouses.length]);
    npc.work = i < shops.length ? shops[i] : U.pick(workplaces);
    npc.clerk = i < shops.length;
    npc.workPt = npc.clerk ? { x: npc.work.cx, y: npc.work.cy } : pointInBuilding(npc.work);
    W.ents.push(npc);
  }
  onDayStart(0);
  sample();
  return W;
}

function baseEnt(id, type, home) {
  const p = pointInBuilding(home);
  return {
    id, type, x: p.x, y: p.y, r: 7, vx: 0, vy: 0, face: 0, alive: true, zombie: false, home,
    hp: 100, maxHp: 100, cd: 0, action: null, sleeping: false, moving: false, running: false,
    bites: 0, wound: false, lastBiteLimb: null, lastBiteT: null, infLimb: null, infected: false, incub: 0,
    abx: 0, weakUntil: -1, injuredUntil: -1, amputArm: false, amputLeg: false, hunger: 100,
    attackLog: [], jailCount: 0, inJail: false, boundaryT: 0,
    infections: 0, infectionsNpc: 0, kills: 0, zombieKills: 0,
    turnedAt: null, lastFeed: null, humanEnd: null, zombieEnd: null, diedAt: null, cause: '', mother: false,
    lastAttacker: -1, lastHitT: -9, blockedBy: null, suspicion: 0, medPlan: null,
    ai: { route: [], goal: null, think: U.rand() * 0.4, stuckT: 0, lx: p.x, ly: p.y, chase: null, flee: null, shootAt: null, invest: null, run: false, idle: 0 },
  };
}

function makePlayer(id, prof, home, isUser) {
  const e = baseEnt(id, 'player', home);
  e.name = 'P' + (id + 1);
  e.isUser = isUser;
  e.prof = prof;
  e.maxHp = e.hp = prof === 'firefighter' ? 130 : 100;
  e.money = U.int(CONFIG.startMoneyMin, CONFIG.startMoneyMax);
  e.inv = { pistol: 0, shotgun: 0, ammo: 0, bandage: 0, antibiotic: 0, bloodbag: 0, food: 2, radio: 0, battery: 0, barricade: 0 };
  e.radioCharge = 0;
  e.weapon = 'melee';
  if (prof === 'police') { e.inv.pistol = 1; e.inv.ammo = 12; e.weapon = 'pistol'; }
  e.aggr = U.rand();
  e.wantsBlood = U.chance(0.35);
  e.wantsRadio = U.chance(0.45);
  e.wantsBarricade = prof === 'carpenter' || U.chance(0.6);
  e.online = isUser || U.chance(0.75);
  e.sessionEnd = U.range(...(e.online ? CONFIG.botOnline : CONFIG.botOffline));
  if (!e.online) e.sleeping = true;
  home.residents.push(e.id);
  return e;
}

function makeNpc(id, home) {
  const e = baseEnt(id, 'npc', home);
  e.name = '居民' + (id + 1);
  e.maxHp = e.hp = 80;
  home.residents.push(e.id);
  return e;
}

// ---------------- 时间 ----------------
function gameHour() { return ((W.t * 2 + 8 / 24) % 1) * 24; }
function isNight() { const h = gameHour(); return h >= 20 || h < 6; }
function dayNum() { return Math.min(CONFIG.seasonDays, Math.floor(W.t) + 1); }
function phaseName() {
  const t = W.t;
  if (W.ended) return '赛季结束';
  if (t < CONFIG.lawDayStart) return '和平期';
  if (t < CONFIG.panicDayStart) return '法治期';
  if (t < CONFIG.outbreakAt) return '恐慌期';
  return '爆发期';
}
function zAbility(e) {
  if (!e.zombie) return 0;
  const ref = e.type === 'player' ? e.lastFeed : e.turnedAt;
  return U.clamp(1 - (W.t - ref) / CONFIG.zombieLifespanDays, 0, 1);
}
function zLifeLeft(e) {
  const ref = e.type === 'player' ? e.lastFeed : e.turnedAt;
  return Math.max(0, CONFIG.zombieLifespanDays - (W.t - ref));
}

function logEvent(text, kind) {
  W.events.push({ t: W.t, text, kind: kind || 'info' });
  if (W.events.length > 400) W.events.shift();
}
function notify(e, text, kind) { if (e && e.isUser) HOOKS.toast(text, kind); }
function floatText(x, y, text, color) { W.floats.push({ x, y, text, color: color || '#fff', life: 1.2 }); }

// ---------------- 每日事件 ----------------
function onDayStart(k) { // k = 0 表示第 1 天开始
  const day = k + 1;
  if (k >= CONFIG.seasonDays) { endSeason('第 30 天：解药研发成功，感染者全部死亡'); return; }
  for (const e of W.ents) {
    if (!e.alive || e.zombie || e.type !== 'player') continue;
    if (k < CONFIG.outbreakAt && !e.inJail) { e.money += PROFS[e.prof].income; notify(e, `第 ${day} 天职业收入 +${PROFS[e.prof].income}`); }
    if (!e.inJail) {
      const food = { farmer: 2, fisher: 2, hunter: 1 }[e.prof] || 0;
      if (food) { e.inv.food += food; notify(e, `今日收获食物 +${food}`); }
    }
  }
  if (k === 0) broadcast('小镇一切如常。今天是和平日，任何人都无法伤害他人。');
  if (k === CONFIG.lawDayStart) broadcast('警方提醒：今日起伤人者将被拘留——对他人发起 3 次攻击即被关押，并处以罚款。');
  if (k === CONFIG.panicDayStart) broadcast('不明疾病的传闻引发恐慌，警力已无法维持秩序。监狱仍在运作。');
  if (k > CONFIG.outbreakAt) {
    const z = W.ents.filter(e => e.alive && e.zombie).length;
    const est = Math.max(0, Math.round(z * U.range(0.85, 1.15)));
    const prog = Math.round((k / CONFIG.seasonDays) * 100);
    broadcast(`第 ${day} 天：据估计镇上约有 ${est} 名感染者。解药研发进度 ${prog}%。`);
  }
}

function broadcast(text) {
  let heard = 0, total = 0;
  for (const e of W.ents) {
    if (!e.alive || e.zombie || e.type !== 'player') continue;
    total++;
    let via = null;
    if (e.inv.radio > 0 && radioWorks(e)) via = '收音机';
    else { const b = buildingAt(e.x, e.y); if (b && b.tv && !e.inJail) via = '电视'; else if (e.inJail) via = '牢房电视'; }
    if (via) { heard++; if (e.isUser) { W.heard.push({ t: W.t, text, via }); HOOKS.toast('📺 新闻：' + text, 'news'); } }
  }
  W.news.push({ t: W.t, text, heard, total });
}
function radioWorks(e) {
  if (e.radioCharge <= 0 && e.inv.battery > 0) { e.inv.battery--; e.radioCharge = 100; }
  if (e.radioCharge > 0) { e.radioCharge -= e.prof === 'electrician' ? 5 : 10; return true; }
  return false;
}

function doOutbreak() {
  W.outbreakDone = true;
  const humans = W.ents.filter(e => e.alive && !e.zombie && e.type === 'player');
  const k = Math.max(1, Math.round(humans.length * CONFIG.outbreakRatio));
  U.shuffle(humans).slice(0, k).forEach(e => turnZombie(e, true));
  logEvent(`病毒爆发：${k} 名玩家突然发病`, 'alert');
  broadcast('紧急新闻：病毒爆发！部分居民出现攻击行为，请立即留在室内。');
}

function endSeason(reason) {
  if (W.ended) return;
  const cure = W.t >= CONFIG.seasonDays;
  for (const e of W.ents) {
    if (!e.alive) continue;
    if (e.zombie && cure) killEnt(e, '解药');
    else if (!e.zombie && e.type === 'player') e.humanEnd = W.t;
  }
  W.ended = true; W.endReason = reason; W.endT = W.t;
  sample();
  logEvent('赛季结束：' + reason, 'alert');
}

function sample() {
  let humans = 0, pz = 0, npc = 0, nz = 0, inc = 0;
  for (const e of W.ents) {
    if (!e.alive) continue;
    if (e.type === 'player') { if (e.zombie) pz++; else { humans++; if (e.infected) inc++; } }
    else if (e.zombie) nz++; else { npc++; if (e.infected) inc++; }
  }
  W.samples.push({ t: W.t, humans, pz, npc, nz, inc });
  if (W.npcDepletedAt === null && npc === 0) W.npcDepletedAt = W.t;
}

// ---------------- 主循环 ----------------
function stepWorld(dt) {
  if (W.ended) return;
  const dd = dt / CONFIG.daySeconds;
  W.t += dd;
  while (W.lastDay < Math.floor(W.t)) { W.lastDay++; onDayStart(W.lastDay); if (W.ended) return; }
  if (!W.outbreakDone && W.t >= CONFIG.outbreakAt) doOutbreak();
  for (const e of W.ents) if (e.alive) updateEnt(e, dt, dd);
  separate();
  for (let i = W.tracers.length - 1; i >= 0; i--) { W.tracers[i].life -= dt; if (W.tracers[i].life <= 0) W.tracers.splice(i, 1); }
  for (let i = W.floats.length - 1; i >= 0; i--) { const f = W.floats[i]; f.life -= dt; f.y -= 18 * dt; if (f.life <= 0) W.floats.splice(i, 1); }
  if (W.t >= W.nextSample) { W.nextSample += 0.1; sample(); }
  if (W.outbreakDone && !W.ents.some(e => e.alive && !e.zombie && e.type === 'player')) endSeason('人类全灭，赛季提前结束');
}

function speedOf(e) {
  if (e.zombie) {
    if (e.type === 'npc') return CONFIG.npcZombieSpeed;
    return CONFIG.zombieBaseSpeed * (1 + CONFIG.zombiePeakBonus * zAbility(e));
  }
  if (e.type === 'npc') return e.running ? 92 : 58;
  let s = e.running ? CONFIG.humanRun : CONFIG.humanWalk;
  if (e.amputLeg) s *= 0.65;
  if (W.t < e.weakUntil) s *= 0.8;
  if (W.t < e.injuredUntil) s *= 0.85;
  if (e.abx > CONFIG.abxBandHigh) s *= 0.9;
  if (e.hunger <= 0) s *= 0.8;
  return s;
}

function abxFactor(e) {
  const c = CONFIG;
  if (e.abx <= 0) return 1;
  if (e.abx < c.abxBandLow) return 1 - c.abxMaxSlow * (e.abx / c.abxBandLow);
  return 1 - c.abxMaxSlow;
}

function updateEnt(e, dt, dd) {
  if (e.cd > 0) e.cd -= dt;
  e.wasBlocked = e.blockedBy && !e.blockedBy.dead && !e.blockedBy.broken ? e.blockedBy : null;
  e.blockedBy = null;
  if (!e.zombie) {
    if (e.type === 'player') {
      e.hunger = Math.max(0, e.hunger - CONFIG.hungerPerDay * dd);
      if (e.hunger <= 0) { e.hp -= CONFIG.starveHpPerDay * dd; if (e.hp <= 0) { killEnt(e, '饿死'); return; } }
      else if (e.hunger > 50 && e.hp < e.maxHp) e.hp = Math.min(e.maxHp, e.hp + CONFIG.regenPerDay * dd);
    }
    if (e.abx > 0) e.abx = Math.max(0, e.abx - CONFIG.abxDecayPerDay * dd * (e.prof === 'pharmacist' ? 0.7 : 1));
    if (e.infected) {
      let rate = 1 / CONFIG.biteIncubationDays * abxFactor(e);
      rate *= e.running ? CONFIG.incubRunMult : (e.moving ? 1 : CONFIG.incubRestMult);
      e.incub += rate * dd;
      if (e.incub >= 1) turnZombie(e, false);
    }
  } else if (zLifeLeft(e) <= 0) { killEnt(e, '寿命耗尽'); return; }

  if (e.inJail && W.police.cell.door.broken) e.inJail = false;

  if (!inSafe(e.x, e.y)) {
    e.boundaryT += dt;
    if (e.boundaryT >= CONFIG.boundaryCountdown) { killEnt(e, '越界'); return; }
  } else e.boundaryT = 0;

  if (e.action) {
    const a = e.action;
    if (U.d2(e.x, e.y, a.sx, a.sy) > 14 * 14) { e.action = null; notify(e, '操作被打断'); }
    else { a.el += dt; if (a.el >= a.dur) { e.action = null; finishAction(e, a); } }
  }

  if (e.isUser) userControl(e, dt); else aiControl(e, dt);
  if (e.sleeping || (e.action && !e.isUser)) { e.vx = 0; e.vy = 0; }

  const ox = e.x, oy = e.y;
  e.x += e.vx * dt; e.y += e.vy * dt;
  e.x = U.clamp(e.x, 10, MAP.W - 10); e.y = U.clamp(e.y, 10, MAP.H - 10);
  collideEnt(e);
  e.moving = U.d2(e.x, e.y, ox, oy) > 0.25 * dt * dt * 100;
}

const _cbuf = [];
function collideEnt(e) {
  const r = e.r;
  querySolids(e.x - r - 1, e.y - r - 1, e.x + r + 1, e.y + r + 1, _cbuf);
  for (const s of _cbuf) {
    if (s.dead) continue;
    if (s.kind === 'door') { if (s.broken) continue; if (!s.locked && !e.zombie) continue; }
    if (s.kind === 'barricade') { if (!e.zombie) continue; if (e.type === 'player' && zAbility(e) > CONFIG.zombieVaultAbility) continue; }
    const cx = U.clamp(e.x, s.x, s.x + s.w), cy = U.clamp(e.y, s.y, s.y + s.h);
    const dx = e.x - cx, dy = e.y - cy, d2 = dx * dx + dy * dy;
    if (d2 >= r * r) continue;
    if (d2 > 1e-6) { const d = Math.sqrt(d2), push = r - d; e.x += dx / d * push; e.y += dy / d * push; }
    else {
      const l = e.x - s.x, rr = s.x + s.w - e.x, t = e.y - s.y, b = s.y + s.h - e.y, m = Math.min(l, rr, t, b);
      if (m === l) e.x = s.x - r; else if (m === rr) e.x = s.x + s.w + r; else if (m === t) e.y = s.y - r; else e.y = s.y + s.h + r;
    }
    if (s.kind !== 'wall') e.blockedBy = s;
  }
}

function separate() {
  const cell = 24, grid = new Map();
  const key = (ix, iy) => ix * 10000 + iy;
  for (const e of W.ents) {
    if (!e.alive) continue;
    const k = key(Math.floor(e.x / cell), Math.floor(e.y / cell));
    let a = grid.get(k); if (!a) { a = []; grid.set(k, a); } a.push(e);
  }
  for (const e of W.ents) {
    if (!e.alive) continue;
    const ix = Math.floor(e.x / cell), iy = Math.floor(e.y / cell);
    let moved = false;
    for (let gx = ix - 1; gx <= ix + 1; gx++) for (let gy = iy - 1; gy <= iy + 1; gy++) {
      const a = grid.get(key(gx, gy)); if (!a) continue;
      for (const o of a) {
        if (o.id <= e.id) continue;
        const dx = o.x - e.x, dy = o.y - e.y, d2 = dx * dx + dy * dy, min = e.r + o.r;
        if (d2 >= min * min || d2 < 0.0001) continue;
        const d = Math.sqrt(d2), push = Math.min(2, (min - d) / 2);
        e.x -= dx / d * push; e.y -= dy / d * push; o.x += dx / d * push; o.y += dy / d * push;
        moved = true; o._sep = true;
      }
    }
    if (moved || e._sep) { collideEnt(e); e._sep = false; }
  }
}

// ---------------- 战斗 ----------------
function hasGun(e) { return e.inv && (e.inv.pistol > 0 || (e.inv.shotgun > 0 && !e.amputArm)); }
function bestGun(e) { if (e.inv.shotgun > 0 && !e.amputArm) return 'shotgun'; if (e.inv.pistol > 0) return 'pistol'; return 'melee'; }

function doAttack(e, ang) {
  if (e.cd > 0 || !e.alive || e.sleeping) return;
  e.face = ang;
  if (e.zombie) { zombieAttack(e, ang); return; }
  let wk = e.weapon;
  if (wk !== 'melee' && (e.inv[wk] <= 0 || (wk === 'shotgun' && e.amputArm))) { wk = e.weapon = 'melee'; }
  if (wk !== 'melee' && e.inv.ammo <= 0) { notify(e, '没有子弹了'); e.cd = 0.3; return; }
  const wp = WEAPONS[wk];
  e.cd = wp.cd * (e.prof === 'mechanic' && wk !== 'melee' ? 0.75 : 1);
  if (wk === 'melee') {
    let best = null, bd = Infinity;
    for (const o of W.ents) {
      if (!o.alive || o === e) continue;
      const d = Math.hypot(o.x - e.x, o.y - e.y);
      if (d > wp.range + o.r || d >= bd) continue;
      if (Math.abs(U.angDiff(ang, Math.atan2(o.y - e.y, o.x - e.x))) > wp.cone) continue;
      if (!hasLOS(e.x, e.y, o.x, o.y, true)) continue;
      best = o; bd = d;
    }
    W.tracers.push({ x1: e.x, y1: e.y, x2: e.x + Math.cos(ang) * wp.range, y2: e.y + Math.sin(ang) * wp.range, life: 0.12, color: '#ddd', w: 3 });
    if (best) {
      registerIntent(e, best);
      let dmg = e.prof === 'firefighter' ? 22 : wp.dmg;
      if (e.amputArm) dmg *= 0.5;
      damage(best, dmg, e, 'melee');
    }
    return;
  }
  e.inv.ammo--;
  let spread = wp.spread;
  if (e.prof === 'veteran') spread *= 0.5;
  if (e.prof === 'hunter' && wk === 'shotgun') spread *= 0.6;
  if (e.amputArm) spread *= 1.8;
  if (e.abx > CONFIG.abxBandHigh) spread *= 1.5;
  const aimed = rayHit(e, ang, wp.range);
  if (aimed.ent) registerIntent(e, aimed.ent);
  for (let i = 0; i < wp.pellets; i++) {
    const a = ang + (U.rand() * 2 - 1) * spread;
    const h = rayHit(e, a, wp.range);
    W.tracers.push({ x1: e.x, y1: e.y, x2: e.x + Math.cos(a) * h.d, y2: e.y + Math.sin(a) * h.d, life: 0.08, color: '#ffe9a8', w: 1 });
    if (h.ent) damage(h.ent, wp.dmg * (e.prof === 'veteran' ? 1.2 : 1), e, 'gun');
  }
  makeNoise(e.x, e.y, 450);
}

function rayHit(e, ang, range) {
  const bt0 = rayWallDist(e.x, e.y, ang, range);
  const c = Math.cos(ang), s = Math.sin(ang);
  let best = null, bt = bt0;
  for (const o of W.ents) {
    if (!o.alive || o === e) continue;
    const fx = o.x - e.x, fy = o.y - e.y;
    const proj = fx * c + fy * s;
    if (proj < 0 || proj > bt + o.r) continue;
    const perp2 = fx * fx + fy * fy - proj * proj;
    if (perp2 > o.r * o.r) continue;
    const th = proj - Math.sqrt(o.r * o.r - perp2);
    if (th < bt) { bt = th; best = o; }
  }
  return { ent: best, d: bt };
}

function makeNoise(x, y, radius) {
  for (const z of W.ents) {
    if (!z.alive || !z.zombie || z.sleeping) continue;
    if (U.d2(z.x, z.y, x, y) < radius * radius) z.ai.invest = { x, y, until: W.t + 0.05 };
  }
}

function zombieAttack(e, ang) {
  let best = null, bd = Infinity;
  for (const o of W.ents) {
    if (!o.alive || o.zombie || o === e) continue;
    const d = Math.hypot(o.x - e.x, o.y - e.y);
    if (d > e.r + o.r + 12 || d >= bd) continue;
    if (Math.abs(U.angDiff(ang, Math.atan2(o.y - e.y, o.x - e.x))) > 1.3) continue;
    if (!hasLOS(e.x, e.y, o.x, o.y, true)) continue;
    best = o; bd = d;
  }
  if (best) { e.cd = 1.0; bite(e, best); return; }
  // 没咬到人：攻击挡路的门 / 路障
  const s = e.blockedBy || e.wasBlocked || solidAhead(e, ang);
  if (s) {
    e.cd = 0.8;
    const dps = e.type === 'player' ? CONFIG.zombieDoorDps * (0.6 + 0.4 * zAbility(e)) : CONFIG.npcZombieDoorDps;
    s.hp -= dps * 0.8;
    floatText(s.x + s.w / 2, s.y, '砰', '#c98');
    if (s.hp <= 0) {
      if (s.kind === 'door') { s.broken = true; logEvent('一扇门被丧尸撞破', 'info'); }
      else s.dead = true;
    }
  } else e.cd = 0.4;
}
function solidAhead(e, ang) {
  const px = e.x + Math.cos(ang) * (e.r + 8), py = e.y + Math.sin(ang) * (e.r + 8);
  querySolids(px - 4, py - 4, px + 4, py + 4, _qbuf);
  for (const s of _qbuf) {
    if (s.dead || s.kind === 'wall' || (s.kind === 'door' && s.broken)) continue;
    if (px > s.x - 4 && px < s.x + s.w + 4 && py > s.y - 4 && py < s.y + s.h + 4) return s;
  }
  return null;
}

function bite(z, v) {
  W.stats.bites++;
  v.bites++;
  v.wound = true;
  v.lastBiteLimb = U.pick(LIMBS);
  v.lastBiteT = W.t;
  v.suspicion = v.bites >= 2 ? 1 : Math.max(v.suspicion, 0.5);
  v.medPlan = null;
  if (!v.infected && (v.bites >= 2 || U.chance(CONFIG.firstBiteChance))) {
    v.infected = true; v.incub = 0; v.infLimb = v.lastBiteLimb;
    W.stats.infections++;
    if (z.type === 'player') {
      z.lastFeed = W.t; // 能力回到峰值，寿命重置
      if (v.type === 'player') z.infections++; else z.infectionsNpc++;
      notify(z, v.type === 'player' ? '感染了一名玩家！寿命重置、能力回到峰值' : '感染了一名居民（不计入排行），寿命重置');
    }
  } else if (z.type === 'player') notify(z, '咬中了，但这次没有感染');
  notify(v, `你的${LIMB_NAME[v.lastBiteLimb]}被咬伤了！（未处理伤口：${v.bites} 处）`, 'bad');
  const dmg = z.type === 'player' ? CONFIG.zombieBite * (0.7 + 0.3 * zAbility(z)) : CONFIG.npcZombieBite;
  damage(v, dmg, z, 'bite');
}

function damage(v, amt, src, kind) {
  if (!v.alive) return;
  if (src && !src.zombie && W.t < CONFIG.lawDayStart) { notify(src, '第 1 天和平期：无法伤害他人'); return; }
  v.hp -= amt;
  v.lastAttacker = src ? src.id : -1;
  v.lastHitT = W.t;
  if (v.action) { v.action = null; notify(v, '受到攻击，操作被打断'); }
  if (v.sleeping && v.isUser) { v.sleeping = false; notify(v, '你被攻击惊醒了！', 'bad'); }
  floatText(v.x, v.y - 10, '-' + Math.round(amt), kind === 'bite' ? '#e66' : '#fc6');
  if (v.hp > 0) return;
  if (!v.zombie && v.infected && kind === 'bite') { turnZombie(v, false); return; }
  if (src && !src.zombie) { if (v.zombie) src.zombieKills++; else src.kills++; }
  killEnt(v, kind === 'bite' ? '被丧尸咬死' : (v.zombie ? '被击杀（丧尸）' : '被玩家击杀'), src);
}

function killEnt(e, cause, src) {
  if (!e.alive) return;
  e.alive = false; e.diedAt = W.t; e.cause = cause; e.action = null;
  if (e.zombie) e.zombieEnd = W.t; else if (e.type === 'player') e.humanEnd = W.t;
  if (e.type === 'player' && !e.zombie) dropBag(e);
  e.inJail = false;
  if (e.type === 'player') logEvent(`${e.name}（${e.zombie ? '丧尸' : PROFS[e.prof].name}）死亡：${cause}`, 'death');
  if (e.isUser) HOOKS.death(e);
}

function turnZombie(e, mother) {
  e.zombie = true; e.mother = mother; e.infected = false; e.incub = 0; e.turnedAt = W.t;
  e.action = null; e.abx = 0; e.wound = false; e.bites = 0;
  if (e.type === 'player') {
    e.humanEnd = W.t; e.lastFeed = W.t; e.maxHp = e.hp = CONFIG.zombieHp;
    dropBag(e);
    logEvent(`${e.name} ${mother ? '突然发病（母体）' : '尸变'}`, 'zombie');
    notify(e, mother ? '你突然发病，成为母体丧尸！去感染人类来续命。' : '你已尸变！去感染人类来续命。', 'bad');
  } else { e.maxHp = e.hp = CONFIG.npcZombieHp; }
}

function dropBag(e) {
  if (!e.inv) return;
  const inv = Object.assign({}, e.inv);
  const any = Object.values(inv).some(v => v > 0) || e.money > 0;
  if (any) W.bags.push({ x: e.x, y: e.y, inv, money: e.money });
  for (const k in e.inv) e.inv[k] = 0;
  e.money = 0; e.weapon = 'melee';
}
function lootBag(e, bag) {
  for (const k in bag.inv) e.inv[k] += bag.inv[k];
  e.money += bag.money;
  W.bags.splice(W.bags.indexOf(bag), 1);
  notify(e, `捡起了一个背包（含 ${bag.money} 元）`);
}

// ---------------- 监狱 ----------------
function registerIntent(a, target) {
  if (a.type !== 'player' || a.zombie || !target || target.zombie) return;
  if (W.t >= CONFIG.outbreakAt) return;
  if (target.inJail && !a.inJail) { a.attackLog.push(target.id); jailEnt(a, '攻击监狱里的犯人'); return; }
  if (W.t >= CONFIG.lawDayStart && W.t < CONFIG.panicDayStart) {
    a.attackLog.push(target.id);
    notify(a, `警告：攻击计数 ${a.attackLog.length}/${CONFIG.attacksToJail}`, 'bad');
    if (a.attackLog.length >= CONFIG.attacksToJail) jailEnt(a, '第 2 天发起 3 次攻击');
  }
}

function jailEnt(e, reason) {
  let fine = 0;
  for (const id of e.attackLog) {
    const v = W.ents[id];
    const pay = Math.min(CONFIG.finePerAttack, e.money);
    e.money -= pay; fine += pay;
    if (v && v.alive) { v.money = (v.money || 0) + pay; v.injuredUntil = W.t + 0.25; notify(v, `获得赔偿 ${pay} 元（受伤状态：移动变慢）`); }
  }
  e.attackLog = [];
  e.jailCount++; e.inJail = true; W.stats.jailed++;
  if (CONFIG.confiscateWeapons) { e.inv.pistol = 0; e.inv.shotgun = 0; e.inv.ammo = 0; e.weapon = 'melee'; }
  const c = W.police.cell;
  e.x = U.range(c.x + 14, c.x + c.w - 14); e.y = U.range(c.y + 14, c.y + c.h - 14);
  e.action = null; e.ai.route = []; e.ai.chase = null; e.ai.attackTarget = null; e.vx = e.vy = 0;
  logEvent(`${e.name} 被关进监狱（${reason}），罚款 ${fine}`, 'jail');
  notify(e, `你被关进监狱：${reason}。罚款 ${fine} 元，武器被没收。`, 'bad');
}
function bailAmount(e) {
  const c = CONFIG;
  return e.jailCount <= 1 ? Math.max(c.bailMin, Math.round(e.money * c.bailRatio)) : Math.max(c.bailRepeatMin, Math.round(e.money * c.bailRepeatRatio));
}
function payBail(e) {
  if (!e.inJail || W.t >= CONFIG.outbreakAt) return false;
  const amt = bailAmount(e);
  if (e.money < amt) { notify(e, `保释金 ${amt} 元，你的钱不够`); return false; }
  e.money -= amt; e.inJail = false; W.stats.bailed++;
  e.x = W.police.doorOut.x; e.y = W.police.doorOut.y; e.ai.route = [];
  logEvent(`${e.name} 支付保释金 ${amt} 元出狱`, 'jail');
  notify(e, `已支付保释金 ${amt} 元，出狱`);
  return true;
}

// ---------------- 商店与物品 ----------------
function priceOf(e, b, item) {
  let p = ITEMS[item].price;
  if (b.type === 'gun' && e.prof === 'police') p = Math.round(p * (1 - CONFIG.policeGunDiscount));
  return p;
}
function nearCounter(e, b) { return b && U.d2(e.x, e.y, b.cx, b.cy) < 55 * 55; }
function buyItem(e, b, item) {
  if (W.t >= CONFIG.outbreakAt) return '第 4 天起商店无人营业';
  if (!b.stock || !(b.stock[item] > 0)) return '缺货';
  if ((item === 'pistol' || item === 'shotgun') && e.inv[item] > 0) return '已有同类武器';
  const p = priceOf(e, b, item);
  if (e.money < p) return '钱不够';
  e.money -= p; b.stock[item]--;
  addItem(e, item);
  return null;
}
function sellItem(e, b, item) {
  if (W.t >= CONFIG.outbreakAt) return '第 4 天起无法卖给系统';
  const need = item === 'ammo' ? 10 : 1;
  if (e.inv[item] < need) return '没有该物品';
  e.inv[item] -= need;
  if (item === 'pistol' || item === 'shotgun') { if (e.weapon === item) e.weapon = 'melee'; }
  e.money += Math.floor(ITEMS[item].price * CONFIG.sellRatio);
  b.stock = b.stock || {};
  b.stock[item] = (b.stock[item] || 0) + 1;
  return null;
}
function addItem(e, item) {
  if (item === 'ammo') e.inv.ammo += 10;
  else e.inv[item] += 1;
  if (item === 'radio' && e.radioCharge <= 0) e.radioCharge = 100;
  if ((item === 'pistol' || item === 'shotgun') && e.weapon === 'melee') e.weapon = item;
}

// 玩家之间交易（原型里只做食物：AI 之间、以及你向 AI 购买）
function tradeFood(buyer, seller) {
  const p = CONFIG.foodTradePrice;
  if (seller.sleeping) return '对方离线（睡觉中），无法交易';
  if (seller.inv.food <= 3) return '对方的食物不多了，不愿意卖';
  if (buyer.money < p) return '钱不够';
  buyer.money -= p; seller.money += p; seller.inv.food--; buyer.inv.food++;
  W.stats.trades++;
  return null;
}

// ---------------- 读条操作 ----------------
function startAction(e, type, dur, data) {
  if (e.action || e.zombie) return false;
  e.action = { type, dur, el: 0, data, sx: e.x, sy: e.y };
  e.vx = e.vy = 0;
  return true;
}
const ACTION_NAMES = { bandage: '包扎伤口', transfusion: '换血手术', amputate: '截肢', loot: '搜刮', register: '抢前台', vault: '撬金库', lockpick: '撬锁越狱', barricade: '放置路障' };

function tryBandage(e) {
  if (e.inv.bandage <= 0) return notify(e, '没有绷带');
  startAction(e, 'bandage', e.prof === 'nurse' ? 1 : e.prof === 'doctor' ? 1.5 : 3);
}
function tryEat(e) {
  if (e.inv.food <= 0) return notify(e, '没有食物');
  e.inv.food--;
  e.hunger = Math.min(100, e.hunger + CONFIG.foodValue * (e.prof === 'cook' ? 2 : 1));
  notify(e, '吃了点东西');
}
function tryAntibiotic(e) {
  if (e.inv.antibiotic <= 0) return notify(e, '没有抗生素');
  e.inv.antibiotic--; W.stats.abxDoses++;
  e.abx = Math.min(1.8, e.abx + (e.prof === 'pharmacist' ? CONFIG.abxDosePharm : CONFIG.abxDose));
  if (e.abx > CONFIG.abxBandHigh) notify(e, '药物过量：恶心、视线模糊（没有额外效果）', 'bad');
  else notify(e, '服用了抗生素');
}
function tryTransfusion(e) {
  if (e.inv.bloodbag <= 0) return notify(e, '没有血袋');
  const b = buildingAt(e.x, e.y);
  if (!b || b.type !== 'hospital') return notify(e, '换血必须在医院里进行');
  startAction(e, 'transfusion', e.prof === 'doctor' ? 4 : e.prof === 'nurse' ? 7 : 12);
}
function tryAmputate(e) {
  const limb = e.lastBiteLimb;
  if (!limb) return notify(e, '没有被咬过，无需截肢');
  if (limb !== 'arm' && limb !== 'leg') return notify(e, `伤口在${LIMB_NAME[limb]}，无法截肢，只能换血`);
  if ((limb === 'arm' && e.amputArm) || (limb === 'leg' && e.amputLeg)) return notify(e, '这条肢体已经截掉了');
  if (e.inv.bandage <= 0) return notify(e, '截肢需要 1 个绷带止血');
  startAction(e, 'amputate', e.prof === 'doctor' ? 3 : e.prof === 'nurse' ? 4.5 : 6, { limb });
}
function tryBarricade(e) {
  if (e.inv.barricade <= 0) return notify(e, '没有路障');
  startAction(e, 'barricade', e.prof === 'carpenter' ? 0.8 : 2.5, { ang: e.face });
}

function finishAction(e, a) {
  const b = a.data && a.data.b;
  switch (a.type) {
    case 'bandage':
      if (e.inv.bandage <= 0) return;
      e.inv.bandage--; e.hp = Math.min(e.maxHp, e.hp + (e.prof === 'doctor' ? 30 : 20));
      e.bites = 0; e.wound = false;
      notify(e, '伤口已处理（连续被咬计数清零）');
      break;
    case 'transfusion':
      if (e.inv.bloodbag <= 0) return;
      e.inv.bloodbag--; W.stats.transfusions++;
      if (e.infected) { e.infected = false; e.incub = 0; W.stats.cured++; }
      e.bites = 0; e.wound = false; e.suspicion = 0; e.weakUntil = W.t + 1;
      notify(e, '换血完成：如果之前被感染，现在已经治愈。术后虚弱 1 天。');
      break;
    case 'amputate': {
      if (e.inv.bandage <= 0) return;
      e.inv.bandage--; W.stats.amputations++;
      if (a.data.limb === 'arm') e.amputArm = true; else e.amputLeg = true;
      e.hp = Math.max(1, e.hp - 30);
      if (e.infected && e.infLimb === a.data.limb) { e.infected = false; e.incub = 0; W.stats.cured++; }
      e.bites = 0; e.wound = false; e.suspicion = 0; e.lastBiteLimb = null;
      if (e.amputArm && e.weapon === 'shotgun') e.weapon = e.inv.pistol > 0 ? 'pistol' : 'melee';
      notify(e, `截肢完成（${LIMB_NAME[a.data.limb]}）。如果感染来自这里，已经治愈。`);
      logEvent(`${e.name} 截肢了${LIMB_NAME[a.data.limb]}`, 'info');
      break;
    }
    case 'loot': {
      const keys = Object.keys(b.stock || {}).filter(k => b.stock[k] > 0);
      if (!keys.length) return notify(e, '这里已经被搜空了');
      const weights = keys.map(k => b.stock[k]);
      let r = U.rand() * weights.reduce((s, v) => s + v, 0), item = keys[0];
      for (let i = 0; i < keys.length; i++) { r -= weights[i]; if (r <= 0) { item = keys[i]; break; } }
      b.stock[item]--;
      if ((item === 'pistol' || item === 'shotgun') && e.inv[item] > 0) { e.inv.ammo += 6; notify(e, `搜到${ITEMS[item].name}，拆下 6 发子弹`); }
      else { addItem(e, item); notify(e, `搜到：${ITEMS[item].name}`); }
      break;
    }
    case 'register':
      if (b.register <= 0) return notify(e, '收银台是空的');
      e.money += b.register; notify(e, `抢走前台 ${b.register} 元`); W.stats.register++;
      logEvent(`${e.name} 抢了${b.name}的前台`, 'crime');
      b.register = 0;
      break;
    case 'vault': {
      if (b.vault <= 0) return notify(e, '金库已经空了');
      const amt = Math.min(b.vault, U.int(800, 1500));
      b.vault -= amt; e.money += amt; W.stats.vault++;
      makeNoise(b.cx, b.cy, 800);
      floatText(b.cx, b.cy - 30, '🚨 警报！', '#f55');
      logEvent(`${e.name} 撬开银行金库，拿走 ${amt} 元（警报引来丧尸）`, 'crime');
      notify(e, `拿走 ${amt} 元！警报响了，丧尸正在赶来`, 'bad');
      break;
    }
    case 'lockpick':
      if (W.police.cell.door.broken) return;
      W.police.cell.door.broken = true; W.stats.escaped++;
      logEvent(`${e.name} 撬开牢门越狱`, 'jail');
      notify(e, '牢门被撬开了！');
      break;
    case 'barricade': {
      if (e.inv.barricade <= 0) return;
      e.inv.barricade--;
      const ang = a.data.ang, px = e.x + Math.cos(ang) * 20, py = e.y + Math.sin(ang) * 20;
      const vertical = Math.abs(Math.cos(ang)) > Math.abs(Math.sin(ang));
      const w = vertical ? 8 : 36, h = vertical ? 36 : 8, hp = CONFIG.barricadeHp * (e.prof === 'carpenter' ? 2 : 1);
      addSolid({ kind: 'barricade', x: px - w / 2, y: py - h / 2, w, h, hp, maxHp: hp, dead: false, owner: e.id });
      notify(e, '放置了路障（丧尸需要撞破，能力强的丧尸能翻越）');
      break;
    }
  }
}
