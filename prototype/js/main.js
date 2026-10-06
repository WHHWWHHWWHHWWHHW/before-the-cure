'use strict';
// ============================================================
// 主循环、输入、镜头
// ============================================================
const SPEEDS = [0.5, 1, 2, 4, 8, 16, 32];
const STEP = 1 / 30;
const GAME = {
  speedIdx: 1, paused: false, modalPause: false, running: false, acc: 0, last: 0, mouseSX: 0, mouseSY: 0,
  setSpeed(i) { GAME.speedIdx = U.clamp(i, 0, SPEEDS.length - 1); GAME.paused = false; UI.speedButtons(); },
  togglePause() { GAME.paused = !GAME.paused; UI.speedButtons(); },
};

function startGame() {
  const seedIn = parseInt($('sSeed').value, 10);
  const opts = {
    players: +$('sPlayers').value,
    daySeconds: +$('sDay').value,
    mode: $('sMode').value,
    prof: $('sProf').value,
    seed: seedIn > 0 ? seedIn : Math.floor(Math.random() * 1e9),
  };
  newWorld(opts);
  W.seed = opts.seed;
  HOOKS.toast = UI.toast;
  HOOKS.openShop = UI.openShop;
  HOOKS.death = UI.showDeath;
  R.miniBg = null;
  const user = W.userId >= 0 ? W.ents[W.userId] : null;
  CAM.follow = user || W.ents.find(e => e.type === 'player');
  CAM.x = CAM.follow.x; CAM.y = CAM.follow.y;
  CAM.zoom = user ? 1.1 : 0.7;
  GAME.running = true;
  UI.startHud();
  if (user) {
    UI.toast(`你的职业：${PROFS[user.prof].name}。今天是和平日，先去商店准备物资吧（按 H 查看操作）`);
  } else UI.toast('观察模式：全部由 AI 扮演。可调速到 32× 快速看完一整季');
}

function updateCamera(dt) {
  const user = W.userId >= 0 ? W.ents[W.userId] : null;
  let target = null;
  if (user && user.alive) target = user;
  else if (CAM.follow && CAM.follow.alive) target = CAM.follow;
  if (target) {
    const k = 1 - Math.pow(0.0005, dt);
    CAM.x += (target.x - CAM.x) * k; CAM.y += (target.y - CAM.y) * k;
  } else {
    const sp = 600 / CAM.zoom * dt;
    if (INPUT.keys.has('w')) CAM.y -= sp; if (INPUT.keys.has('s')) CAM.y += sp;
    if (INPUT.keys.has('a')) CAM.x -= sp; if (INPUT.keys.has('d')) CAM.x += sp;
  }
  CAM.x = U.clamp(CAM.x, 0, MAP.W); CAM.y = U.clamp(CAM.y, 0, MAP.H);
}

function cycleFollow() {
  const list = W.ents.filter(e => e.alive && e.type === 'player');
  if (!list.length) { CAM.follow = null; return; }
  const i = list.indexOf(CAM.follow);
  CAM.follow = list[(i + 1) % list.length];
}

function frame(ts) {
  const dt = Math.min(0.05, (ts - (GAME.last || ts)) / 1000);
  GAME.last = ts;
  if (GAME.running) {
    if (!GAME.paused && !GAME.modalPause && !W.ended) {
      GAME.acc += dt * SPEEDS[GAME.speedIdx];
      let n = 0;
      const t0 = performance.now();
      while (GAME.acc >= STEP && n < 80) {
        stepWorld(STEP); GAME.acc -= STEP; n++;
        if (W.ended || performance.now() - t0 > 28) break;
      }
      if (GAME.acc > STEP * 4) GAME.acc = STEP * 4; // 电脑跟不上时丢弃积压，避免卡死
      if (W.ended && !UI.resultsShown) UI.showResults();
    }
    if (GAME.paused || GAME.modalPause || W.ended) INPUT.pressed.clear();
    updateCamera(dt);
    const wpt = screenToWorld(GAME.mouseSX, GAME.mouseSY);
    INPUT.mx = wpt.x; INPUT.my = wpt.y;
    render();
    UI.update(dt);
  }
  requestAnimationFrame(frame);
}

function userControlling() {
  const u = W && W.userId >= 0 ? W.ents[W.userId] : null;
  return u && u.alive;
}

function bindInput() {
  const cv = $('game');
  window.addEventListener('keydown', ev => {
    if (ev.target.tagName === 'INPUT' || ev.target.tagName === 'SELECT') return;
    let k = ev.key.toLowerCase();
    if (k === 'shift') k = 'shift';
    if (!GAME.running) return;
    if (k === 'escape') { UI.closeShop(); UI.showHelp(false); return; }
    if (k === 'h') { UI.showHelp(); return; }
    if (k === ' ') { ev.preventDefault(); GAME.togglePause(); return; }
    if (k === ']' || k === '=' || k === '+') { GAME.setSpeed(GAME.speedIdx + 1); return; }
    if (k === '[' || k === '-') { GAME.setSpeed(GAME.speedIdx - 1); return; }
    if (k === 'v') { UI.toggleGod(); return; }
    if (k === 'tab') { ev.preventDefault(); if (!userControlling()) cycleFollow(); return; }
    if (UI.shopB) return;
    INPUT.keys.add(k);
    if (!ev.repeat) INPUT.pressed.add(k);
  });
  window.addEventListener('keyup', ev => {
    const k = ev.key.toLowerCase();
    INPUT.keys.delete(k);
    if (k === 'shift') INPUT.keys.delete('shift');
  });
  window.addEventListener('blur', () => { INPUT.keys.clear(); INPUT.down = false; });
  cv.addEventListener('mousemove', ev => { GAME.mouseSX = ev.clientX; GAME.mouseSY = ev.clientY; });
  cv.addEventListener('mousedown', ev => {
    if (ev.button !== 0 || !GAME.running) return;
    if (userControlling()) { INPUT.down = true; return; }
    const p = screenToWorld(ev.clientX, ev.clientY);
    let best = null, bd = 30 * 30;
    for (const e of W.ents) { if (!e.alive) continue; const d = U.d2(e.x, e.y, p.x, p.y); if (d < bd) { bd = d; best = e; } }
    if (best) CAM.follow = best;
  });
  window.addEventListener('mouseup', () => { INPUT.down = false; });
  cv.addEventListener('contextmenu', ev => ev.preventDefault());
  cv.addEventListener('wheel', ev => {
    ev.preventDefault();
    CAM.zoom = U.clamp(CAM.zoom * (ev.deltaY < 0 ? 1.12 : 1 / 1.12), 0.25, 2.5);
  }, { passive: false });
  window.addEventListener('resize', resizeRender);
}

window.addEventListener('error', ev => { document.body.dataset.err = (document.body.dataset.err || '') + ev.message + ' @' + ev.lineno + '; '; });

window.addEventListener('load', () => {
  initRender($('game'), $('minimap'));
  UI.init();
  bindInput();
  $('bStart').onclick = startGame;
  // 调试用：index.html?auto=1&players=64&mode=play&prof=doctor&seed=3&warp=4.2&god=1
  const q = new URLSearchParams(location.search);
  if (q.get('auto')) {
    if (q.get('players')) $('sPlayers').value = q.get('players');
    if (q.get('mode')) $('sMode').value = q.get('mode');
    if (q.get('prof')) $('sProf').value = q.get('prof');
    if (q.get('seed')) $('sSeed').value = q.get('seed');
    startGame();
    const warp = +(q.get('warp') || 0);
    while (W.t < warp && !W.ended) stepWorld(STEP);
    if (q.get('god') === '1' && !W.godView) UI.toggleGod();
    if (q.get('stats') === '1') UI.toggleStats(true);
    const u = W.userId >= 0 ? W.ents[W.userId] : null;
    if (u && q.get('shop')) { const b = MAP.buildings.find(x => x.type === q.get('shop')); u.x = b.cx; u.y = b.cy + 10; UI.openShop(b); }
    if (u && q.get('turn') === '1') turnZombie(u, true);
    if (u && q.get('die')) killEnt(u, q.get('die'));
    if (q.get('speed')) GAME.setSpeed(+q.get('speed'));
    if (W.ended) UI.showResults();
  }
  requestAnimationFrame(frame);
});
