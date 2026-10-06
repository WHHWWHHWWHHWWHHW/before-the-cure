'use strict';
// ============================================================
// 玩家操作（你自己）与 AI（其他玩家、NPC、丧尸）
// ============================================================
const INPUT = { keys: new Set(), pressed: new Set(), mx: 0, my: 0, down: false };

// ---------------- 你自己 ----------------
function userControl(e, dt) {
  const I = INPUT;
  if (I.pressed.has('z') && !e.zombie) {
    e.sleeping = !e.sleeping;
    notify(e, e.sleeping ? '你下线睡觉了：角色留在原地，可能被攻击或感染' : '你醒了');
  }
  if (e.sleeping) { e.vx = e.vy = 0; I.pressed.clear(); return; }
  const mx = (I.keys.has('d') ? 1 : 0) - (I.keys.has('a') ? 1 : 0);
  const my = (I.keys.has('s') ? 1 : 0) - (I.keys.has('w') ? 1 : 0);
  const len = Math.hypot(mx, my);
  e.running = len > 0 && I.keys.has('shift') && !e.zombie;
  const sp = speedOf(e);
  if (len > 0) { e.vx = mx / len * sp; e.vy = my / len * sp; } else { e.vx = 0; e.vy = 0; }
  e.face = Math.atan2(I.my - e.y, I.mx - e.x);
  if (I.down) doAttack(e, e.face);
  if (!e.zombie) {
    for (const k of I.pressed) {
      if (k === 'q') tryBandage(e);
      else if (k === 'f') tryEat(e);
      else if (k === 'g') tryAntibiotic(e);
      else if (k === 't') tryTransfusion(e);
      else if (k === 'x') confirmAmputate(e);
      else if (k === 'b') tryBarricade(e);
      else if (k === 'e') userInteract(e);
      else if (k === 'r') userRob(e);
      else if (k === '1') e.weapon = 'melee';
      else if (k === '2') { if (e.inv.pistol > 0) e.weapon = 'pistol'; else notify(e, '没有手枪'); }
      else if (k === '3') { if (e.inv.shotgun > 0 && !e.amputArm) e.weapon = 'shotgun'; else notify(e, e.amputArm ? '断臂无法使用霰弹枪' : '没有霰弹枪'); }
    }
  }
  I.pressed.clear();
}

function confirmAmputate(e) {
  const now = W.t * CONFIG.daySeconds;
  if (e._ampAsk && now - e._ampAsk < 3) { e._ampAsk = 0; tryAmputate(e); return; }
  e._ampAsk = now;
  const limb = e.lastBiteLimb ? LIMB_NAME[e.lastBiteLimb] : '（没有伤口）';
  notify(e, `再按一次 X 确认截肢：${limb}（不可逆，永久残疾）`, 'bad');
}

function lockpickTime(e) { return e.prof === 'firefighter' ? 3 : e.prof === 'mechanic' ? 4 : 6; }

function userInteract(e) {
  const bag = W.bags.find(b => U.d2(b.x, b.y, e.x, e.y) < 30 * 30);
  if (bag) { lootBag(e, bag); return; }
  if (e.inJail) {
    const c = W.police.cell;
    if (W.t < CONFIG.outbreakAt) { notify(e, '前 3 天可以在左侧面板支付保释金出狱'); return; }
    if (U.d2(e.x, e.y, c.doorIn.x, c.doorIn.y) < 30 * 30) startAction(e, 'lockpick', lockpickTime(e));
    else notify(e, '走到牢门旁边再按 E 撬锁');
    return;
  }
  const seller = nearestEnt(e, 30, o => o.type === 'player' && !o.zombie);
  if (seller) {
    const err = tradeFood(e, seller);
    notify(e, err ? `${seller.name}：${err}` : `向 ${seller.name} 买了 1 份食物（${CONFIG.foodTradePrice} 元）`);
    return;
  }
  const b = buildingAt(e.x, e.y);
  if (!b) { notify(e, '附近没有可以互动的东西'); return; }
  if (b.type === 'bank' && nearCounter(e, b)) {
    if (W.t < CONFIG.outbreakAt) { notify(e, '银行正常营业（第 4 天起可以撬金库）'); return; }
    startAction(e, 'vault', e.prof === 'electrician' ? 8 : 15, { b });
    return;
  }
  if (b.stock && nearCounter(e, b)) {
    if (W.t < CONFIG.outbreakAt) {
      if (b.isShop) HOOKS.openShop(b); else notify(e, '第 4 天之前不能搜刮民宅');
      return;
    }
    startAction(e, 'loot', e.prof === 'mechanic' ? 1.4 : 2, { b });
    return;
  }
  notify(e, b.stock || b.isShop ? '走到建筑中央（柜台）再按 E' : '这里没有可以互动的东西');
}

function userRob(e) {
  const b = buildingAt(e.x, e.y);
  if (W.t < CONFIG.outbreakAt) { notify(e, '第 4 天之前不能抢劫'); return; }
  if (!b || !b.register || !nearCounter(e, b)) { notify(e, '这里没有可抢的前台（走到商店、旅馆、加油站中央）'); return; }
  startAction(e, 'register', e.prof === 'mechanic' ? 2 : 3, { b });
}

// ---------------- AI 通用 ----------------
function goTo(e, x, y, tag) {
  const ai = e.ai;
  if (ai.goal && ai.goal.tag === tag && ai.route.length && U.d2(ai.goal.x, ai.goal.y, x, y) < 24 * 24) return;
  ai.goal = { x, y, tag };
  ai.route = navRoute(e.x, e.y, x, y);
}
function arrived(e, x, y, r) { return U.d2(e.x, e.y, x, y) < r * r; }
function nearestEnt(e, maxD, filter) {
  let best = null, bd = maxD * maxD;
  for (const o of W.ents) {
    if (!o.alive || o === e || !filter(o)) continue;
    const d = U.d2(e.x, e.y, o.x, o.y);
    if (d < bd) { bd = d; best = o; }
  }
  return best;
}
function goHome(e) {
  const h = e.home;
  if (buildingAt(e.x, e.y) === h) {
    if (!e.ai.route.length && U.chance(0.05)) { const p = pointInBuilding(h); goTo(e, p.x, p.y, 'homeIdle'); }
    return true;
  }
  goTo(e, h.cx, h.cy, 'home');
  return false;
}
function pubBuildings() { return W._pub || (W._pub = MAP.buildings.filter(b => !b.open && b.type !== 'house' && b.type !== 'vacant' && b.type !== 'police')); }
function houses() { return W._houses || (W._houses = MAP.buildings.filter(b => b.type === 'house' || b.type === 'vacant')); }

function aiControl(e, dt) {
  const ai = e.ai;
  if (e.type === 'player') { // 模拟真人在线 / 离线
    if (W.t >= e.sessionEnd) {
      if (e.online) {
        e.online = false;
        e.sessionEnd = W.t + U.range(CONFIG.botOffline[0], CONFIG.botOffline[1]);
        if (e.zombie || e.inJail) e.sleeping = true; else e.wantSleep = W.t + 0.12;
      } else {
        e.online = true; e.sleeping = false; e.wantSleep = null;
        e.sessionEnd = W.t + U.range(CONFIG.botOnline[0], CONFIG.botOnline[1]);
      }
    }
  }
  if (e.sleeping) { e.vx = e.vy = 0; return; }
  ai.think -= dt;
  if (ai.think <= 0) { ai.think = 0.3 + U.rand() * 0.25; think(e); }

  if (e.zombie) {
    const c = ai.chase;
    if (c && c.alive && !c.zombie && e.cd <= 0 && U.d2(e.x, e.y, c.x, c.y) < (e.r + c.r + 10) ** 2) doAttack(e, Math.atan2(c.y - e.y, c.x - e.x));
    else if (e.wasBlocked && e.cd <= 0) { const s = e.wasBlocked; doAttack(e, Math.atan2(s.y + s.h / 2 - e.y, s.x + s.w / 2 - e.x)); }
  } else if (ai.shootAt) {
    const s = ai.shootAt;
    if (s.alive && e.cd <= 0) {
      const wk = e.weapon;
      const d = Math.hypot(s.x - e.x, s.y - e.y);
      if (d < WEAPONS[wk].range * 0.9 && hasLOS(e.x, e.y, s.x, s.y, true)) doAttack(e, Math.atan2(s.y - e.y, s.x - e.x) + (U.rand() * 2 - 1) * 0.08);
    }
  }
  steer(e, dt);
}

function think(e) {
  if (e.zombie) { if (e.type === 'player') pzThink(e); else nzThink(e); return; }
  if (e.type === 'npc') npcThink(e); else humanThink(e);
}

function steer(e, dt) {
  const ai = e.ai;
  if (e.action) { e.vx = e.vy = 0; return; }
  let tx = null, ty = null;
  if (ai.flee && ai.flee.alive) {
    const dx = e.x - ai.flee.x, dy = e.y - ai.flee.y, d = Math.hypot(dx, dy) || 1;
    const s = MAP.safe;
    tx = U.clamp(e.x + dx / d * 60, s.x0 + 40, s.x1 - 40); ty = U.clamp(e.y + dy / d * 60, s.y0 + 40, s.y1 - 40);
  } else if (ai.chase && ai.chase.alive && U.d2(e.x, e.y, ai.chase.x, ai.chase.y) < 300 * 300 && hasLOS(e.x, e.y, ai.chase.x, ai.chase.y, e.zombie)) {
    tx = ai.chase.x; ty = ai.chase.y;
  } else if (ai.route.length) {
    let p = ai.route[0];
    while (p && U.d2(e.x, e.y, p.x, p.y) < 9 * 9) { ai.route.shift(); p = ai.route[0]; }
    if (p) { tx = p.x; ty = p.y; }
  }
  if (tx === null) { e.vx = e.vy = 0; e.running = false; return; }
  e.running = !!ai.run;
  const dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy);
  if (d < 0.5) { e.vx = e.vy = 0; return; }
  const sp = Math.min(speedOf(e), d / dt);
  e.vx = dx / d * sp; e.vy = dy / d * sp;
  if (!ai.shootAt) e.face = Math.atan2(dy, dx);
  else e.face = Math.atan2(ai.shootAt.y - e.y, ai.shootAt.x - e.x);
  // 卡住检测
  ai.stuckT += dt;
  if (ai.stuckT > 1.2) {
    const moved = U.d2(e.x, e.y, ai.lx, ai.ly);
    ai.lx = e.x; ai.ly = e.y; ai.stuckT = 0;
    if (moved < 16 && !(e.zombie && e.wasBlocked) && !e.inJail) {
      e.x += U.range(-3, 3); e.y += U.range(-3, 3);
      if (ai.goal) ai.route = navRoute(e.x, e.y, ai.goal.x, ai.goal.y);
    }
  }
}

// ---------------- 人类玩家 AI ----------------
function wantsItem(e, it) {
  const inv = e.inv, m = e.money, p = ITEMS[it].price;
  switch (it) {
    case 'pistol': return !hasGun(e) && inv.pistol === 0 && (e.aggr > 0.25 || e.prof === 'veteran' || e.prof === 'hunter') && m >= p + 150;
    case 'shotgun': return inv.shotgun === 0 && (e.prof === 'hunter' || e.prof === 'veteran' || e.aggr > 0.85) && m >= p + 150;
    case 'ammo': return hasGun(e) && inv.ammo < 30 && m >= p;
    case 'bandage': return inv.bandage < 3 && m >= p;
    case 'antibiotic': return inv.antibiotic < 3 && m >= p;
    case 'bloodbag': return e.wantsBlood && inv.bloodbag < 1 && m >= p;
    case 'food': return inv.food < 5 && m >= p;
    case 'radio': return e.wantsRadio && inv.radio < 1 && m >= p;
    case 'battery': return inv.radio > 0 && inv.battery < 2 && m >= p;
    case 'barricade': return e.wantsBarricade && inv.barricade < 2 && m >= p;
  }
  return false;
}
const SHOP_ORDER = ['pistol', 'shotgun', 'ammo', 'bandage', 'antibiotic', 'bloodbag', 'food', 'radio', 'battery', 'barricade'];
function shopPlan(e) {
  if (W.t < (e.shopCooldown || 0)) return null;
  for (const it of SHOP_ORDER) {
    if (!wantsItem(e, it)) continue;
    let best = null, bd = Infinity;
    for (const b of MAP.buildings) {
      if (!b.isShop || !(b.stock[it] > 0)) continue;
      const d = U.d2(e.x, e.y, b.cx, b.cy);
      if (d < bd) { bd = d; best = b; }
    }
    if (best) return { b: best, items: SHOP_ORDER.filter(x => best.stock[x] > 0) };
  }
  return null;
}
function lootNeeds(e) {
  const n = [], inv = e.inv;
  if (inv.food < 3) n.push('food');
  if (inv.bandage < 2) n.push('bandage');
  if (inv.antibiotic < 2) n.push('antibiotic');
  if (hasGun(e) && inv.ammo < 12) n.push('ammo');
  if (!hasGun(e) && e.aggr > 0.5) n.push('pistol');
  if (e.wantsBlood && inv.bloodbag < 1) n.push('bloodbag');
  return n;
}

function humanThink(e) {
  const ai = e.ai, t = W.t, c = CONFIG;
  ai.flee = null; ai.chase = null; ai.shootAt = null; ai.run = false;

  if (e.inJail) {
    ai.route = [];
    if (t < c.outbreakAt) { if (e.money >= bailAmount(e) && U.chance(0.12)) payBail(e); return; }
    const cell = W.police.cell;
    if (!cell.door.broken) {
      if (e.action) return;
      if (arrived(e, cell.doorIn.x, cell.doorIn.y, 20)) startAction(e, 'lockpick', lockpickTime(e));
      else goTo(e, cell.doorIn.x, cell.doorIn.y, 'cellDoor');
      return;
    }
  }

  // 威胁：看得见的丧尸
  const z = nearestEnt(e, 260, o => o.zombie && (!o.sleeping || U.d2(e.x, e.y, o.x, o.y) < 100 * 100) && hasLOS(e.x, e.y, o.x, o.y, true));
  if (z) {
    if (e.action && e.action.type !== 'transfusion') e.action = null;
    if (hasGun(e) && e.inv.ammo > 0) {
      e.weapon = bestGun(e); ai.shootAt = z;
      if (U.dist(e, z) < 90) { ai.flee = z; ai.run = true; } else ai.route = [];
      return;
    }
    ai.flee = z; ai.run = true;
    return;
  }

  if (e.wantSleep) {
    if (buildingAt(e.x, e.y) === e.home || t > e.wantSleep) { e.sleeping = true; e.wantSleep = null; e.vx = e.vy = 0; return; }
    goHome(e); return;
  }

  // 被人打了
  if (t >= c.lawDayStart && e.lastAttacker >= 0 && t - e.lastHitT < 0.02) {
    const a = W.ents[e.lastAttacker];
    if (a && a.alive && !a.zombie && a.type === 'player' && !a.inJail) {
      if (t >= c.panicDayStart && hasGun(e) && e.inv.ammo > 0) { e.weapon = bestGun(e); ai.shootAt = a; return; }
      if (t >= c.panicDayStart && e.aggr > 0.6) { ai.attackTarget = a; ai.attackUntil = t + 0.03; }
      else { ai.flee = a; ai.run = true; return; }
    }
  }
  if (e.action) return;

  // 医疗
  if (e.wound && e.inv.bandage > 0) { tryBandage(e); return; }
  if (e.hp < e.maxHp * 0.5 && e.inv.bandage > 0) { tryBandage(e); return; }
  if (e.suspicion > 0 && e.lastBiteT !== null && t - e.lastBiteT < 0.55) {
    if (e.inv.antibiotic > 0 && e.abx < 0.45) tryAntibiotic(e);
    if (!e.medPlan) {
      const limbOk = e.lastBiteLimb === 'arm' || e.lastBiteLimb === 'leg';
      e.medPlan = e.inv.bloodbag > 0 && (e.suspicion >= 1 || U.chance(0.6)) ? 'transfuse'
        : (e.suspicion >= 1 && limbOk && U.chance(0.7)) ? 'amputate' : 'wait';
    }
    if (e.medPlan === 'transfuse' && e.inv.bloodbag > 0) {
      const h = MAP.buildings.find(b => b.type === 'hospital');
      if (buildingAt(e.x, e.y) === h) { tryTransfusion(e); e.medPlan = 'done'; } else goTo(e, h.cx, h.cy, 'hospital');
      return;
    }
    if (e.medPlan === 'amputate') { if (e.inv.bandage > 0) tryAmputate(e); e.medPlan = 'done'; return; }
  }
  if (e.hunger < 45 && e.inv.food > 0) tryEat(e);
  if (e.inv.food === 0 && e.hunger < 60 && e.money >= CONFIG.foodTradePrice) { // 找别人买食物
    const s = nearestEnt(e, 500, o => o.type === 'player' && !o.zombie && !o.inJail && !o.sleeping && o.inv.food > 3);
    if (s) { if (U.d2(e.x, e.y, s.x, s.y) < 30 * 30) tradeFood(e, s); else goTo(e, s.x, s.y, 'trade' + s.id); return; }
  }

  // 主动攻击（用来测试监狱规则和 PvP）
  if (ai.attackTarget) {
    const a = ai.attackTarget;
    if (a.alive && !a.zombie && !a.inJail && !e.inJail && t < (ai.attackUntil || 0) && U.d2(e.x, e.y, a.x, a.y) < 320 * 320) {
      ai.chase = a;
      const d = U.dist(e, a);
      if (hasGun(e) && e.inv.ammo > 0 && t >= c.panicDayStart) { e.weapon = bestGun(e); ai.shootAt = a; }
      else if (d < 34 && e.cd <= 0) { e.weapon = 'melee'; doAttack(e, Math.atan2(a.y - e.y, a.x - e.x)); }
      goTo(e, a.x, a.y, 'atk' + a.id);
      return;
    }
    ai.attackTarget = null;
  }
  if (t >= c.lawDayStart && t < c.panicDayStart && e.aggr > 0.88 && U.chance(0.03)) {
    const v = nearestEnt(e, 150, o => !o.zombie && !o.inJail);
    if (v) { ai.attackTarget = v; ai.attackUntil = t + 0.04; return; }
  }
  if (t >= c.panicDayStart && e.aggr > 0.8 && U.chance(0.003)) {
    const v = nearestEnt(e, 220, o => o.type === 'player' && !o.zombie && !o.inJail);
    if (v) { ai.attackTarget = v; ai.attackUntil = t + 0.04; return; }
  }

  // 前 3 天：购物
  if (t < c.outbreakAt) {
    const plan = shopPlan(e);
    if (plan) {
      const b = plan.b;
      if (nearCounter(e, b)) {
        for (const it of plan.items) { let g = 6; while (g-- > 0 && wantsItem(e, it) && !buyItem(e, b, it)); }
        e.shopCooldown = t + 0.08;
      } else goTo(e, b.cx, b.cy, 'shop' + b.id);
      return;
    }
  }

  // 第 3 天后：在家门口放路障
  if (e.inv.barricade > 0 && t >= c.panicDayStart + 0.5 && !e.home.barricaded) {
    const h = e.home;
    if (arrived(e, h.doorIn.x, h.doorIn.y, 12)) {
      e.face = Math.atan2(h.doorOut.y - h.doorIn.y, h.doorOut.x - h.doorIn.x);
      tryBarricade(e);
      h.barricaded = true;
    } else goTo(e, h.doorIn.x, h.doorIn.y, 'barr');
    return;
  }

  if (t >= c.outbreakAt) {
    // 捡背包
    const bag = W.bags.reduce((best, b) => { const d = U.d2(e.x, e.y, b.x, b.y); return d < 250 * 250 && (!best || d < best.d) ? { b, d } : best; }, null);
    if (bag) { if (bag.d < 20 * 20) lootBag(e, bag.b); else goTo(e, bag.b.x, bag.b.y, 'bag'); return; }
    // 搜刮
    const need = lootNeeds(e);
    if (need.length && !isNight()) {
      let best = null, bd = Infinity;
      for (const b of MAP.buildings) {
        if (!b.stock || b === e.home) continue;
        if (!need.some(k => b.stock[k] > 0)) continue;
        const d = U.d2(e.x, e.y, b.cx, b.cy);
        if (d < bd) { bd = d; best = b; }
      }
      if (best) {
        if (nearCounter(e, best)) startAction(e, 'loot', e.prof === 'mechanic' ? 1.4 : 2, { b: best });
        else goTo(e, best.cx, best.cy, 'loot' + best.id);
        return;
      }
    }
    // 抢劫
    if (e.aggr > 0.7) {
      if (!ai.crime && U.chance(0.004)) {
        const bank = MAP.buildings.find(b => b.type === 'bank');
        const regs = MAP.buildings.filter(b => b.register > 0);
        ai.crime = U.chance(0.4) && bank.vault > 0 ? bank : (regs.length ? U.pick(regs) : null);
      }
      if (ai.crime) {
        const b = ai.crime;
        if ((b.type === 'bank' && b.vault <= 0) || (b.type !== 'bank' && b.register <= 0)) ai.crime = null;
        else if (nearCounter(e, b)) {
          if (b.type === 'bank') startAction(e, 'vault', e.prof === 'electrician' ? 8 : 15, { b });
          else startAction(e, 'register', e.prof === 'mechanic' ? 2 : 3, { b });
          ai.crime = null;
          return;
        } else { goTo(e, b.cx, b.cy, 'crime' + b.id); return; }
      }
    }
  }

  // 日常：晚上或爆发后回家躲着，白天闲逛
  if (t >= c.outbreakAt || isNight()) { goHome(e); return; }
  if (!ai.route.length) {
    if (ai.idle > 0) { ai.idle -= 0.4; return; }
    const p = U.chance(0.6) ? pointInBuilding(U.pick(pubBuildings())) : randomRoadPoint();
    goTo(e, p.x, p.y, 'wander');
    ai.idle = U.range(1, 6);
  }
}

// ---------------- NPC ----------------
function npcThink(e) {
  const ai = e.ai, t = W.t;
  ai.flee = null; ai.chase = null; ai.run = false;
  const z = nearestEnt(e, 130, o => o.zombie && hasLOS(e.x, e.y, o.x, o.y, true));
  if (z) { ai.flee = z; ai.run = true; return; }
  if (t < CONFIG.outbreakAt && !isNight()) {
    const w = e.work;
    if (buildingAt(e.x, e.y) !== w) { goTo(e, e.workPt.x, e.workPt.y, 'work'); return; }
    if (!ai.route.length && U.chance(0.12)) {
      const p = e.clerk ? { x: w.cx + U.range(-15, 15), y: w.cy + U.range(-15, 15) } : pointInBuilding(w);
      goTo(e, p.x, p.y, 'workIdle');
    }
    return;
  }
  goHome(e);
}

// ---------------- 丧尸 ----------------
function zombieWander(e) {
  const ai = e.ai;
  if (ai.invest && W.t < ai.invest.until) { goTo(e, ai.invest.x, ai.invest.y, 'invest'); return; }
  ai.invest = null;
  if (!ai.route.length) {
    let p;
    if (U.chance(0.5)) p = randomRoadPoint();
    else { const b = U.pick(houses()); p = b.doorOut; }
    goTo(e, p.x, p.y, 'wander');
  }
}
function nzThink(e) {
  const ai = e.ai; ai.run = false; ai.flee = null;
  const tgt = nearestEnt(e, CONFIG.npcZombieSense, o => !o.zombie);
  if (tgt) { ai.chase = tgt; goTo(e, tgt.x, tgt.y, 'chase' + tgt.id); return; }
  ai.chase = null;
  zombieWander(e);
}
function pzThink(e) {
  const ai = e.ai; ai.run = false; ai.flee = null;
  const sense = CONFIG.zombieSense * (zLifeLeft(e) < 2 ? 2 : 1);
  let best = null, bs = Infinity;
  for (const o of W.ents) {
    if (!o.alive || o.zombie) continue;
    let d = Math.hypot(o.x - e.x, o.y - e.y);
    if (d > sense) continue;
    if (o.type === 'npc') d *= 0.6;              // NPC 不会反抗，是更容易的续命目标
    if (o.inJail !== e.inJail) d *= 3;
    if (d < bs) { bs = d; best = o; }
  }
  if (best) { ai.chase = best; goTo(e, best.x, best.y, 'chase' + best.id); return; }
  ai.chase = null;
  zombieWander(e);
}
