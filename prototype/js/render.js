'use strict';
// ============================================================
// 画面：俯视角 2D
// ============================================================
const CAM = { x: 0, y: 0, zoom: 1, follow: null, free: false };
const R = { cv: null, ctx: null, mini: null, mctx: null, night: null, nctx: null, w: 0, h: 0, dpr: 1, miniBg: null };
const FONT = 'system-ui, "Microsoft YaHei", "PingFang SC", sans-serif';

function initRender(canvas, mini) {
  R.cv = canvas; R.ctx = canvas.getContext('2d');
  R.mini = mini; R.mctx = mini.getContext('2d');
  R.night = document.createElement('canvas'); R.nctx = R.night.getContext('2d');
  resizeRender();
}
function resizeRender() {
  R.dpr = Math.min(2, window.devicePixelRatio || 1);
  R.w = R.cv.clientWidth; R.h = R.cv.clientHeight;
  R.cv.width = Math.round(R.w * R.dpr); R.cv.height = Math.round(R.h * R.dpr);
  R.night.width = R.cv.width; R.night.height = R.cv.height;
}
function screenToWorld(sx, sy) { return { x: (sx - R.w / 2) / CAM.zoom + CAM.x, y: (sy - R.h / 2) / CAM.zoom + CAM.y }; }
function worldToScreen(x, y) { return { x: (x - CAM.x) * CAM.zoom + R.w / 2, y: (y - CAM.y) * CAM.zoom + R.h / 2 }; }

function entColor(e) {
  if (e.type === 'player') return e.zombie ? COLORS.pzombie : COLORS.human;
  return e.zombie ? COLORS.nzombie : COLORS.npc;
}

function render() {
  const ctx = R.ctx, user = W.userId >= 0 ? W.ents[W.userId] : null;
  ctx.setTransform(R.dpr, 0, 0, R.dpr, 0, 0);
  ctx.fillStyle = '#0d0d0d';
  ctx.fillRect(0, 0, R.w, R.h);
  ctx.save();
  ctx.translate(R.w / 2, R.h / 2);
  ctx.scale(CAM.zoom, CAM.zoom);
  ctx.translate(-CAM.x, -CAM.y);
  const vx0 = CAM.x - R.w / 2 / CAM.zoom - 40, vx1 = CAM.x + R.w / 2 / CAM.zoom + 40;
  const vy0 = CAM.y - R.h / 2 / CAM.zoom - 40, vy1 = CAM.y + R.h / 2 / CAM.zoom + 40;
  const vis = (x, y, w, h) => x + w > vx0 && x < vx1 && y + h > vy0 && y < vy1;

  // 危险区与安全区
  const s = MAP.safe;
  ctx.fillStyle = '#2b1515';
  ctx.fillRect(0, 0, MAP.W, MAP.H);
  ctx.fillStyle = '#243022';
  ctx.fillRect(s.x0, s.y0, s.x1 - s.x0, s.y1 - s.y0);
  ctx.strokeStyle = '#b84a3a'; ctx.lineWidth = 3; ctx.setLineDash([16, 10]);
  ctx.strokeRect(s.x0, s.y0, s.x1 - s.x0, s.y1 - s.y0);
  ctx.setLineDash([]);
  ctx.fillStyle = 'rgba(230,120,100,0.5)'; ctx.font = `bold 22px ${FONT}`; ctx.textAlign = 'center';
  for (let x = 300; x < MAP.W; x += 700) { ctx.fillText('危险区域 · NPC 丧尸 / 武装人员', x, s.y0 - 70); ctx.fillText('危险区域 · NPC 丧尸 / 武装人员', x, s.y1 + 90); }

  drawRoads(ctx);

  // 停车场、加油站
  for (const b of MAP.buildings) {
    if (!b.parking || !vis(b.parking.x, b.parking.y, b.parking.w, b.parking.h)) continue;
    drawParking(ctx, b);
  }
  // 建筑
  for (const b of MAP.buildings) {
    if (!vis(b.x - 30, b.y - 30, b.w + 60, b.h + 60)) continue;
    drawBuilding(ctx, b);
  }
  // 路障
  for (const so of MAP.solids) {
    if (so.kind !== 'barricade' || so.dead || !vis(so.x, so.y, so.w, so.h)) continue;
    ctx.fillStyle = '#9a6a3a'; ctx.fillRect(so.x, so.y, so.w, so.h);
    ctx.strokeStyle = '#3a2410'; ctx.lineWidth = 1; ctx.strokeRect(so.x, so.y, so.w, so.h);
    if (so.hp < so.maxHp) hpBar(ctx, so.x, so.y - 5, so.w, so.hp / so.maxHp);
  }
  // 背包
  for (const bag of W.bags) {
    if (!vis(bag.x - 6, bag.y - 6, 12, 12)) continue;
    ctx.fillStyle = '#a0682d'; ctx.fillRect(bag.x - 5, bag.y - 4, 10, 8);
    ctx.strokeStyle = '#f0d0a0'; ctx.lineWidth = 1; ctx.strokeRect(bag.x - 5, bag.y - 4, 10, 8);
  }
  // 弹道
  for (const t of W.tracers) {
    ctx.strokeStyle = t.color; ctx.globalAlpha = Math.min(1, t.life * 8); ctx.lineWidth = t.w;
    ctx.beginPath(); ctx.moveTo(t.x1, t.y1); ctx.lineTo(t.x2, t.y2); ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // 人物
  ctx.textAlign = 'center';
  for (const e of W.ents) {
    if (!e.alive || !vis(e.x - 10, e.y - 10, 20, 20)) continue;
    drawEnt(ctx, e, e === user);
  }
  // 飘字
  ctx.font = `bold 12px ${FONT}`;
  for (const f of W.floats) {
    ctx.globalAlpha = Math.min(1, f.life);
    ctx.fillStyle = f.color; ctx.fillText(f.text, f.x, f.y);
  }
  ctx.globalAlpha = 1;
  ctx.restore();

  drawNight(user);
  if (user && user.alive && user.zombie) drawSenseArrows(ctx, user);
  drawMinimap(user);
}

function hpBar(ctx, x, y, w, frac) {
  ctx.fillStyle = 'rgba(0,0,0,0.6)'; ctx.fillRect(x, y, w, 3);
  ctx.fillStyle = frac > 0.5 ? '#0ca30c' : frac > 0.25 ? '#fab219' : '#d03b3b';
  ctx.fillRect(x, y, w * U.clamp(frac, 0, 1), 3);
}

const ROAD_STYLE = {
  highway: { fill: '#3d3d3a', edge: '#55534c', line: '#c9a640', dash: [] },
  main: { fill: '#3a3a37', edge: '#5a584f', line: '#8a877a', dash: [16, 14] },
  street: { fill: '#363634', edge: '#4e4c46', line: null },
  res: { fill: '#333331', edge: '#4a4843', line: null },
};
function drawRoads(ctx) {
  const order = ['res', 'street', 'main', 'highway'];
  // 民宅门前小路（先画，被道路盖住）
  ctx.fillStyle = '#4a4843';
  for (const b of MAP.buildings) {
    if (b.type !== 'house' && b.type !== 'vacant') continue;
    const d = b.door, e = b.entry;
    if (b.side === 'N' || b.side === 'S') { const y0 = Math.min(d.y, e.y), y1 = Math.max(d.y + d.h, e.y); ctx.fillRect(d.x + 5, y0, d.w - 10, y1 - y0); }
    else { const x0 = Math.min(d.x, e.x), x1 = Math.max(d.x + d.w, e.x); ctx.fillRect(x0, d.y + 5, x1 - x0, d.h - 10); }
  }
  // 人行道（路边浅色）
  for (const k of order) for (const s of MAP.streets) {
    if (s.kind !== k) continue;
    const r = streetRect(s), st = ROAD_STYLE[k];
    ctx.fillStyle = st.edge; ctx.fillRect(r.x - 4, r.y - 4, r.w + 8, r.h + 8);
  }
  for (const bl of MAP.bulbs) { ctx.fillStyle = '#4a4843'; ctx.beginPath(); ctx.arc(bl.x, bl.y, bl.r + 4, 0, 7); ctx.fill(); }
  for (const k of order) for (const s of MAP.streets) {
    if (s.kind !== k) continue;
    const r = streetRect(s);
    ctx.fillStyle = ROAD_STYLE[k].fill; ctx.fillRect(r.x, r.y, r.w, r.h);
  }
  for (const bl of MAP.bulbs) { ctx.fillStyle = ROAD_STYLE.res.fill; ctx.beginPath(); ctx.arc(bl.x, bl.y, bl.r, 0, 7); ctx.fill(); }
  // 车道线
  for (const s of MAP.streets) {
    const st = ROAD_STYLE[s.kind];
    if (!st.line) continue;
    ctx.strokeStyle = st.line; ctx.lineWidth = 2; ctx.setLineDash(st.dash);
    ctx.beginPath();
    if (s.kind === 'highway') {
      for (const o of [-2, 2]) {
        if (s.h) { ctx.moveTo(s.x1, s.y1 + o); ctx.lineTo(s.x2, s.y1 + o); } else { ctx.moveTo(s.x1 + o, s.y1); ctx.lineTo(s.x1 + o, s.y2); }
      }
    } else if (s.h) { ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y1); } else { ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x1, s.y2); }
    ctx.stroke();
  }
  ctx.setLineDash([]);
}
function drawParking(ctx, b) {
  const p = b.parking;
  ctx.fillStyle = '#2e2e2c'; ctx.fillRect(p.x, p.y, p.w, p.h);
  if (b.pumps) {
    ctx.fillStyle = 'rgba(192,64,46,0.25)'; ctx.fillRect(p.x + 8, p.y + 8, p.w - 16, p.h - 16);
    ctx.fillStyle = '#d8d0c0';
    const horiz = p.w > p.h;
    for (let i = 0; i < 3; i++) {
      if (horiz) ctx.fillRect(p.x + p.w * (0.25 + i * 0.25) - 4, p.y + p.h / 2 - 7, 8, 14);
      else ctx.fillRect(p.x + p.w / 2 - 7, p.y + p.h * (0.25 + i * 0.25) - 4, 14, 8);
    }
    return;
  }
  ctx.strokeStyle = '#55534c'; ctx.lineWidth = 1;
  ctx.beginPath();
  if (p.w >= p.h) { for (let x = p.x + 6; x < p.x + p.w - 4; x += 16) { ctx.moveTo(x, p.y + 4); ctx.lineTo(x, p.y + Math.min(26, p.h - 4)); } }
  else { for (let y = p.y + 6; y < p.y + p.h - 4; y += 16) { ctx.moveTo(p.x + 4, y); ctx.lineTo(p.x + Math.min(26, p.w - 4), y); } }
  ctx.stroke();
}

function drawBuilding(ctx, b) {
  const def = BTYPES[b.type];
  if (b.open) {
    if (b.type === 'park') {
      ctx.fillStyle = '#2d4628'; ctx.fillRect(b.x, b.y, b.w, b.h);
      ctx.fillStyle = '#1f3a1c';
      for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.arc(b.x + 20 + (i % 3) * 50, b.y + 30 + Math.floor(i / 3) * 70, 13, 0, 7); ctx.fill(); }
    } else if (b.type === 'farm') {
      ctx.fillStyle = '#4a3f22'; ctx.fillRect(b.x, b.y, b.w, b.h);
      ctx.strokeStyle = '#6b5a2e'; ctx.lineWidth = 3;
      ctx.beginPath(); for (let y = b.y + 10; y < b.y + b.h; y += 14) { ctx.moveTo(b.x + 6, y); ctx.lineTo(b.x + b.w - 6, y); } ctx.stroke();
    } else if (b.type === 'lake') {
      ctx.fillStyle = '#1d3b57'; ctx.beginPath(); ctx.ellipse(b.cx, b.cy, b.w / 2, b.h / 2.4, 0, 0, 7); ctx.fill();
    }
    label(ctx, def.name, b.cx, b.y + 14);
    return;
  }
  ctx.fillStyle = def.floor; ctx.fillRect(b.x, b.y, b.w, b.h);
  ctx.fillStyle = def.roof; ctx.globalAlpha = 0.35; ctx.fillRect(b.x, b.y, b.w, 18); ctx.globalAlpha = 1;
  if (b.cell) {
    const c = b.cell;
    ctx.fillStyle = '#1c2230'; ctx.fillRect(c.x, c.y, c.w, c.h);
    ctx.strokeStyle = '#4a5468'; ctx.lineWidth = 1;
    ctx.beginPath(); for (let x = c.x + 8; x < c.x + c.w; x += 10) { ctx.moveTo(x, c.y + 4); ctx.lineTo(x, c.y + c.h - 4); } ctx.stroke();
  }
  ctx.fillStyle = '#bdb6a8';
  for (const w of b.walls) ctx.fillRect(w.x, w.y, w.w, w.h);
  for (const d of b.doors) drawDoor(ctx, d);
  if (b.cell) drawDoor(ctx, b.cell.door);
  if (b.stock || b.vault || b.register) {
    ctx.fillStyle = b.type === 'bank' ? '#a08a3a' : '#7a6a4a';
    ctx.fillRect(b.cx - 9, b.cy - 6, 18, 12);
    ctx.strokeStyle = '#d8c89a'; ctx.lineWidth = 1; ctx.strokeRect(b.cx - 9, b.cy - 6, 18, 12);
  }
  if (b.tv) { ctx.fillStyle = '#5ab0e0'; ctx.fillRect(b.x + 10, b.y + b.h - 18, 10, 7); }
  if (b.type !== 'house' && b.type !== 'vacant') label(ctx, def.name, b.cx, b.y + 14);
  else if (b.type === 'vacant') label(ctx, '空置', b.cx, b.y + 14, 0.45);
}
function drawDoor(ctx, d) {
  if (d.broken) {
    ctx.strokeStyle = '#d03b3b'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(d.x, d.y); ctx.lineTo(d.x + d.w, d.y + d.h); ctx.stroke();
    return;
  }
  ctx.fillStyle = d.locked ? '#8a8f9a' : '#8a5a2b';
  ctx.fillRect(d.x, d.y, d.w, d.h);
  if (d.hp < d.maxHp) hpBar(ctx, d.x - 4, d.y - 6, Math.max(d.w, d.h) + 8, d.hp / d.maxHp);
}
function label(ctx, text, x, y, alpha) {
  ctx.font = `12px ${FONT}`; ctx.textAlign = 'center';
  ctx.globalAlpha = alpha || 0.85; ctx.fillStyle = '#eee6d2'; ctx.fillText(text, x, y); ctx.globalAlpha = 1;
}

function drawEnt(ctx, e, isUser) {
  const col = entColor(e);
  ctx.globalAlpha = e.sleeping ? 0.5 : 1;
  ctx.fillStyle = col;
  ctx.beginPath(); ctx.arc(e.x, e.y, e.r, 0, Math.PI * 2); ctx.fill();
  ctx.lineWidth = 2;
  if (isUser) { ctx.strokeStyle = '#ffffff'; ctx.stroke(); }
  else if (e.mother) { ctx.strokeStyle = '#5a0e0e'; ctx.stroke(); }
  else if (e.type === 'player' && !e.zombie) { ctx.strokeStyle = '#0d2a4d'; ctx.lineWidth = 1.5; ctx.stroke(); }
  // 朝向
  ctx.strokeStyle = 'rgba(255,255,255,0.8)'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(e.x, e.y); ctx.lineTo(e.x + Math.cos(e.face) * (e.r + 4), e.y + Math.sin(e.face) * (e.r + 4)); ctx.stroke();
  ctx.globalAlpha = 1;
  if (W.godView && e.infected) { ctx.fillStyle = '#c77dff'; ctx.beginPath(); ctx.arc(e.x, e.y, 3, 0, 7); ctx.fill(); }
  if (e.sleeping) { ctx.font = `bold 11px ${FONT}`; ctx.fillStyle = '#cfd8ff'; ctx.fillText('z', e.x + 9, e.y - 8); }
  if (e.inJail) { ctx.strokeStyle = '#9aa3b5'; ctx.lineWidth = 1; ctx.strokeRect(e.x - 9, e.y - 9, 18, 18); }
  if (e.hp < e.maxHp) hpBar(ctx, e.x - 9, e.y - e.r - 7, 18, e.hp / e.maxHp);
  if (e.type === 'player' && CAM.zoom > 0.6) {
    ctx.font = `10px ${FONT}`; ctx.fillStyle = isUser ? '#fff' : 'rgba(230,230,230,0.75)';
    ctx.fillText(isUser ? '你' : e.name, e.x, e.y + e.r + 11);
  }
  if (e.action) {
    ctx.strokeStyle = '#fab219'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(e.x, e.y, e.r + 4, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (e.action.el / e.action.dur)); ctx.stroke();
  }
}

function nightAlpha() {
  const h = gameHour();
  if (h >= 7 && h < 18) return 0;
  if (h >= 18 && h < 20.5) return 0.62 * (h - 18) / 2.5;
  if (h >= 5 && h < 7) return 0.62 * (7 - h) / 2;
  return 0.62;
}
function drawNight(user) {
  const a = nightAlpha();
  if (a <= 0.01) return;
  const n = R.nctx;
  n.setTransform(1, 0, 0, 1, 0, 0);
  n.globalCompositeOperation = 'source-over';
  n.clearRect(0, 0, R.night.width, R.night.height);
  const lit = user && user.alive && W.mode === 'play';
  n.fillStyle = `rgba(4,8,22,${lit ? a : a * 0.55})`;
  n.fillRect(0, 0, R.night.width, R.night.height);
  if (lit) {
    const p = worldToScreen(user.x, user.y);
    const rad = (user.zombie ? 380 : 240) * CAM.zoom * R.dpr;
    const g = n.createRadialGradient(p.x * R.dpr, p.y * R.dpr, rad * 0.2, p.x * R.dpr, p.y * R.dpr, rad);
    g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    n.globalCompositeOperation = 'destination-out';
    n.fillStyle = g;
    n.fillRect(0, 0, R.night.width, R.night.height);
  }
  R.ctx.setTransform(1, 0, 0, 1, 0, 0);
  R.ctx.drawImage(R.night, 0, 0);
  R.ctx.setTransform(R.dpr, 0, 0, R.dpr, 0, 0);
}

// 丧尸感应同类方位
function drawSenseArrows(ctx, user) {
  const others = W.ents.filter(o => o.alive && o.zombie && o !== user)
    .map(o => ({ o, d: U.d2(o.x, o.y, user.x, user.y) })).sort((a, b) => a.d - b.d).slice(0, 14);
  const m = 26;
  for (const { o } of others) {
    const p = worldToScreen(o.x, o.y);
    const col = entColor(o);
    if (p.x > m && p.x < R.w - m && p.y > m && p.y < R.h - m) {
      ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.globalAlpha = 0.8;
      ctx.beginPath(); ctx.arc(p.x, p.y, 13 * CAM.zoom + 4, 0, 7); ctx.stroke(); ctx.globalAlpha = 1;
      continue;
    }
    const cx = R.w / 2, cy = R.h / 2, ang = Math.atan2(p.y - cy, p.x - cx);
    const k = Math.min((R.w / 2 - m) / Math.abs(Math.cos(ang) || 1e-6), (R.h / 2 - m) / Math.abs(Math.sin(ang) || 1e-6));
    const ax = cx + Math.cos(ang) * k, ay = cy + Math.sin(ang) * k;
    ctx.save(); ctx.translate(ax, ay); ctx.rotate(ang);
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(12, 0); ctx.lineTo(-6, -7); ctx.lineTo(-6, 7); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
}

function miniK() { return 200 / Math.max(MAP.W, MAP.H); }
function buildMiniBg() {
  const c = document.createElement('canvas'); c.width = c.height = 200;
  const m = c.getContext('2d'), k = miniK();
  m.fillStyle = '#0d0d0d'; m.fillRect(0, 0, 200, 200);
  m.fillStyle = '#2b1515'; m.fillRect(0, 0, MAP.W * k, MAP.H * k);
  const s = MAP.safe; m.fillStyle = '#243022'; m.fillRect(s.x0 * k, s.y0 * k, (s.x1 - s.x0) * k, (s.y1 - s.y0) * k);
  for (const st of MAP.streets) { const r = streetRect(st); m.fillStyle = st.kind === 'highway' ? '#77735f' : '#55544e'; m.fillRect(r.x * k, r.y * k, Math.max(1, r.w * k), Math.max(1, r.h * k)); }
  for (const b of MAP.buildings) {
    const d = BTYPES[b.type];
    m.fillStyle = b.open ? (b.type === 'lake' ? '#1d3b57' : b.type === 'farm' ? '#4a3f22' : '#2d4628') : d.roof;
    m.fillRect(b.x * k, b.y * k, b.w * k, b.h * k);
  }
  R.miniBg = c;
}
function drawMinimap(user) {
  if (!R.miniBg) buildMiniBg();
  const m = R.mctx, k = miniK();
  m.drawImage(R.miniBg, 0, 0);
  if (W.godView) {
    for (const e of W.ents) { if (!e.alive) continue; m.fillStyle = entColor(e); m.fillRect(e.x * k - 1, e.y * k - 1, 2, 2); }
  }
  if (user && user.alive) { m.fillStyle = '#fff'; m.beginPath(); m.arc(user.x * k, user.y * k, 3, 0, 7); m.fill(); }
  m.strokeStyle = 'rgba(255,255,255,0.7)'; m.lineWidth = 1;
  m.strokeRect((CAM.x - R.w / 2 / CAM.zoom) * k, (CAM.y - R.h / 2 / CAM.zoom) * k, R.w / CAM.zoom * k, R.h / CAM.zoom * k);
}
