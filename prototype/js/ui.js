'use strict';
// ============================================================
// 界面：顶栏、状态面板、新闻、商店、死亡、结算
// ============================================================
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtT = (t) => `第${Math.floor(t) + 1}天 ${String(Math.floor(((t * 2 + 8 / 24) % 1) * 24)).padStart(2, '0')}:${String(Math.floor(((t * 2 + 8 / 24) % 1) * 24 * 60) % 60).padStart(2, '0')}`;

const UI = {
  shopB: null, liveChart: null, resultsShown: false, lastNews: -1, lastEvents: -1, uiT: 0, chartT: 0, tab: 'news',

  init() {
    const sel = $('sProf');
    for (const k of PROF_KEYS) sel.insertAdjacentHTML('beforeend', `<option value="${k}">${PROFS[k].name}（测试用指定）</option>`);
    $('bPause').onclick = () => GAME.togglePause();
    $('bGod').onclick = () => UI.toggleGod();
    $('bStats').onclick = () => UI.toggleStats();
    $('bStatsClose').onclick = () => UI.toggleStats(false);
    $('bHelp').onclick = () => UI.showHelp();
    document.querySelectorAll('#right .tabs button').forEach(b => b.onclick = () => {
      UI.tab = b.dataset.tab;
      document.querySelectorAll('#right .tabs button').forEach(x => x.classList.toggle('on', x === b));
      $('newsList').classList.toggle('hidden', UI.tab !== 'news');
      $('eventList').classList.toggle('hidden', UI.tab !== 'events');
      UI.lastEvents = -1;
    });
    const sp = $('speeds');
    SPEEDS.forEach((s, i) => {
      const b = document.createElement('button');
      b.textContent = s + '×'; b.title = '游戏速度';
      b.onclick = () => GAME.setSpeed(i);
      sp.appendChild(b);
    });
    UI.buildHelp();
  },

  startHud() {
    ['topbar', 'left', 'right', 'minimap'].forEach(id => $(id).classList.remove('hidden'));
    $('setup').classList.add('hidden');
    $('death').classList.add('hidden');
    $('results').classList.add('hidden');
    UI.resultsShown = false; UI.lastNews = -1; UI.lastEvents = -1;
    $('bGod').classList.toggle('on', W.godView);
    UI.liveChart = makeChart($('liveChart'), 170);
    UI.speedButtons();
  },

  speedButtons() {
    [...$('speeds').children].forEach((b, i) => b.classList.toggle('on', i === GAME.speedIdx));
    $('bPause').textContent = GAME.paused ? '继续' : '暂停';
    $('bPause').classList.toggle('on', GAME.paused);
  },

  toggleGod() {
    W.godView = !W.godView;
    $('bGod').classList.toggle('on', W.godView);
    UI.lastEvents = -1;
    UI.toast(W.godView ? '上帝视角：显示全服人数、隐藏的感染者（紫点）和全服事件' : '上帝视角已关闭');
  },
  toggleStats(force) {
    const p = $('statsPanel');
    const show = force === undefined ? p.classList.contains('hidden') : force;
    p.classList.toggle('hidden', !show);
    $('bStats').classList.toggle('on', show);
    if (show) drawChart(UI.liveChart, W.samples);
  },

  toast(text, kind) {
    const box = $('toasts');
    const d = document.createElement('div');
    d.className = 'toast ' + (kind || '');
    d.textContent = text;
    box.prepend(d);
    while (box.children.length > 5) box.lastChild.remove();
    setTimeout(() => d.remove(), kind === 'news' ? 6000 : 3500);
  },

  // 每帧调用（内部节流）
  update(dt) {
    UI.uiT -= dt;
    UI.updateBars();
    if (UI.uiT > 0) return;
    UI.uiT = 0.12;
    const t = W.t;
    $('tDay').textContent = `第 ${dayNum()} 天`;
    $('tTime').textContent = fmtT(t).split(' ')[1];
    const ph = phaseName(), pi = { '和平期': 1, '法治期': 2, '恐慌期': 3, '爆发期': 4 }[ph] || 4;
    $('tPhase').textContent = ph; $('tPhase').className = 'phase p' + pi;
    UI.updateCounts();
    UI.updateLeft();
    UI.updateRight();
    UI.chartT -= 0.12;
    if (UI.chartT <= 0 && !$('statsPanel').classList.contains('hidden')) { UI.chartT = 1; drawChart(UI.liveChart, W.samples); }
    if (UI.shopB) UI.renderShop();
  },

  updateCounts() {
    const el = $('tCounts');
    if (!W.godView) { el.innerHTML = `<span class="muted">按 V 开启上帝视角可查看全服人数</span>`; return; }
    const s = W.samples[W.samples.length - 1] || {};
    let inc = 0, jail = 0, sleep = 0;
    for (const e of W.ents) { if (!e.alive) continue; if (e.infected) inc++; if (e.inJail) jail++; if (e.sleeping && e.type === 'player') sleep++; }
    el.innerHTML = SERIES.map(se => `<span><i style="background:${se.color}"></i>${se.name} <b>${s[se.key] ?? 0}</b></span>`).join('') +
      `<span class="muted">潜伏中 ${inc} · 在押 ${jail} · 离线 ${sleep}</span>`;
  },

  meter(label, v, max, color, txt) {
    return `<div class="meter"><span>${label}</span><div class="track"><div class="fill" style="width:${U.clamp(v / max, 0, 1) * 100}%;background:${color}"></div></div><span class="val">${txt ?? Math.round(v)}</span></div>`;
  },

  subject() {
    if (W.userId >= 0) { const u = W.ents[W.userId]; if (u.alive) return { e: u, self: true }; }
    if (CAM.follow && CAM.follow.alive) return { e: CAM.follow, self: false };
    return null;
  },

  updateLeft() {
    const el = $('left');
    const sub = UI.subject();
    if (!sub) {
      el.innerHTML = `<h3>观战中</h3><p class="muted">按 <kbd>Tab</kbd> 切换跟随对象，或点击地图上的人物；没有跟随对象时可用 <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> 移动视角。</p>`;
      return;
    }
    const e = sub.e, self = sub.self, t = W.t;
    const reveal = self || W.godView;
    let h = '';
    if (e.type === 'npc') {
      h += `<h3>${esc(e.name)}（NPC${e.zombie ? ' 丧尸' : ''}）</h3>`;
      h += UI.meter('生命', e.hp, e.maxHp, '#0ca30c');
      if (e.zombie) h += UI.meter('寿命', zLifeLeft(e), CONFIG.zombieLifespanDays, COLORS.nzombie, zLifeLeft(e).toFixed(1) + '天');
      if (e.infected && W.godView) h += `<div class="status"><div class="bad">已感染，潜伏进度 ${Math.round(e.incub * 100)}%</div></div>`;
      el.innerHTML = h + `<p class="muted">按 Tab 切换到玩家</p>`;
      return;
    }
    const title = self ? '你' : esc(e.name);
    if (e.zombie) {
      h += `<h3>${title} · ${e.mother ? '母体丧尸' : '丧尸'}</h3><p class="muted">原职业：${PROFS[e.prof].name}</p>`;
      h += UI.meter('生命', e.hp, e.maxHp, '#0ca30c');
      h += UI.meter('寿命', zLifeLeft(e), CONFIG.zombieLifespanDays, COLORS.pzombie, zLifeLeft(e).toFixed(1) + '天');
      h += UI.meter('能力', zAbility(e) * 100, 100, '#e87ba4', Math.round(zAbility(e) * 100) + '%');
      h += `<div class="sec status">
        <div>感染玩家：<b>${e.infections}</b>（计入排行）</div>
        <div>感染 NPC：<b>${e.infectionsNpc}</b>（不计入排行）</div>
        <div class="muted">每感染一人（含 NPC），寿命重置为 7 天、能力回到峰值。能力高于 ${Math.round(CONFIG.zombieVaultAbility * 100)}% 时可翻越路障。</div>
        <div class="muted">屏幕边缘的箭头指向其他丧尸（感应同类）。丧尸不能使用任何道具。</div>
        ${e.inJail ? '<div class="warn">你被困在牢房里——攻击牢门可以撞开它</div>' : ''}
        ${e.sleeping ? '<div class="warn">离线中（寿命照常减少）</div>' : ''}</div>`;
      el.innerHTML = h;
      return;
    }
    h += `<h3>${title} · ${PROFS[e.prof].name}</h3><p class="muted">${PROFS[e.prof].desc}</p>`;
    h += UI.meter('生命', e.hp, e.maxHp, '#0ca30c');
    h += UI.meter('饥饿', e.hunger, 100, e.hunger < 30 ? '#d03b3b' : '#c9a640');
    h += `<div class="meter"><span>金钱</span><b style="color:var(--ink)">${e.money} 元</b><span></span></div>`;
    const inv = e.inv;
    h += `<div class="sec"><div class="muted">武器（1/2/3 切换）· 子弹 <b style="color:var(--ink)">${inv.ammo}</b></div><div class="weapons">
      <span class="${e.weapon === 'melee' ? 'on' : ''}">1 近战</span>
      <span class="${e.weapon === 'pistol' ? 'on' : ''} ${inv.pistol ? '' : 'off'}">2 手枪</span>
      <span class="${e.weapon === 'shotgun' ? 'on' : ''} ${inv.shotgun && !e.amputArm ? '' : 'off'}">3 霰弹枪</span></div></div>`;
    h += `<div class="sec inv">
      <div><span><kbd>Q</kbd> 绷带</span><b>${inv.bandage}</b></div>
      <div><span><kbd>F</kbd> 食物</span><b>${inv.food}</b></div>
      <div><span><kbd>G</kbd> 抗生素</span><b>${inv.antibiotic}</b></div>
      <div><span><kbd>T</kbd> 血袋</span><b>${inv.bloodbag}</b></div>
      <div><span><kbd>B</kbd> 路障</span><b>${inv.barricade}</b></div>
      <div><span>电池</span><b>${inv.battery}</b></div>
      <div><span>收音机</span><b>${inv.radio ? '有（电量 ' + Math.max(0, e.radioCharge) + '）' : '无'}</b></div></div>`;
    const st = [];
    if (e.wound) st.push(`<div class="bad">伤口未处理：已被咬 ${e.bites} 次（再被咬${e.bites >= 1 ? '必定' : '可能'}感染）</div>`);
    if (e.lastBiteLimb) st.push(`<div class="warn">最近被咬部位：${LIMB_NAME[e.lastBiteLimb]}${e.lastBiteLimb === 'arm' || e.lastBiteLimb === 'leg' ? '（可截肢）' : '（只能换血）'}</div>`);
    if (e.lastBiteT !== null && !e.infected && !W.godView && self && t - e.lastBiteT < 0.6) st.push(`<div class="muted">你不知道自己有没有被感染。</div>`);
    if (W.godView && e.infected) st.push(`<div class="bad">【上帝视角】已感染，潜伏进度 ${Math.round(e.incub * 100)}%（来自${LIMB_NAME[e.infLimb]}）</div>`);
    if (e.abx > 0 || inv.antibiotic > 0) {
      const canSee = e.prof === 'pharmacist' || e.prof === 'doctor' || W.godView;
      const c = CONFIG;
      const desc = e.abx <= 0 ? '无' : e.abx < c.abxBandLow ? '偏低' : e.abx <= c.abxBandHigh ? '适中（建议水平）' : '过量（有副作用）';
      const cls = e.abx <= 0 ? 'muted' : e.abx < c.abxBandLow ? 'warn' : e.abx <= c.abxBandHigh ? 'good' : 'bad';
      st.push(`<div class="${cls}">抗生素浓度：${canSee ? e.abx.toFixed(2) + ` · ${desc}（建议 ${c.abxBandLow.toFixed(1)}–${c.abxBandHigh.toFixed(1)}）` : desc}</div>`);
    }
    if (t < e.weakUntil) st.push(`<div class="warn">换血后虚弱：移动变慢</div>`);
    if (t < e.injuredUntil) st.push(`<div class="warn">受伤：移动变慢</div>`);
    if (e.amputArm) st.push(`<div class="warn">已截肢：手臂（近战减半、射击不准、不能用霰弹枪）</div>`);
    if (e.amputLeg) st.push(`<div class="warn">已截肢：腿（移动大幅变慢）</div>`);
    if (e.hunger <= 0) st.push(`<div class="bad">饥饿：正在掉血</div>`);
    if (t >= CONFIG.lawDayStart && t < CONFIG.panicDayStart && e.attackLog.length) st.push(`<div class="bad">攻击计数 ${e.attackLog.length}/${CONFIG.attacksToJail}（满 3 次入狱）</div>`);
    if (e.sleeping) st.push(`<div class="warn">离线睡觉中${self ? '（按 Z 醒来）' : ''}</div>`);
    if (e.inJail) {
      if (t < CONFIG.outbreakAt) {
        const amt = bailAmount(e);
        st.push(`<div class="bad">在押（第 ${e.jailCount} 次）。保释金 ${amt} 元。</div>`);
        if (self) st.push(`<div><button id="bBail" ${e.money < amt ? 'disabled' : ''}>支付保释金 ${amt} 元</button> ${e.money < amt ? '<span class="muted">钱不够，只能等到第 4 天越狱</span>' : ''}</div>`);
      } else st.push(`<div class="bad">在押。第 4 天起无人看守：走到牢门旁按 E 撬锁</div>`);
    }
    if (st.length) h += `<div class="sec status">${st.join('')}</div>`;
    if (self) h += `<div class="sec muted">E 互动（商店/搜刮/捡包/买食物）· R 抢前台 · X 截肢 · Z 下线 · H 帮助</div>`;
    else h += `<div class="sec muted">正在跟随 ${esc(e.name)}（Tab 切换）· 感染玩家 ${e.infections}</div>`;
    el.innerHTML = h;
    const bb = $('bBail');
    if (bb) bb.onclick = () => { payBail(W.ents[W.userId]); UI.uiT = 0; };
  },

  updateRight() {
    const showAll = W.mode !== 'play' || W.godView;
    const news = showAll ? W.news : W.heard;
    if (UI.tab === 'news' && news.length !== UI.lastNews) {
      UI.lastNews = news.length;
      $('newsList').innerHTML = news.length ? news.slice().reverse().map(n =>
        `<div><span class="t">${fmtT(n.t)}</span>${esc(n.text)}${showAll && n.total ? ` <span class="muted">（${n.heard}/${n.total} 名人类玩家收听到）</span>` : n.via ? ` <span class="muted">· ${n.via}</span>` : ''}</div>`).join('')
        : `<div class="muted">还没有收听到新闻。新闻只能通过电视（建筑左下角的蓝色方块）或收音机收听。</div>`;
    }
    if (UI.tab === 'events' && (W.events.length !== UI.lastEvents)) {
      UI.lastEvents = W.events.length;
      $('eventList').innerHTML = W.godView
        ? W.events.slice(-120).reverse().map(ev => `<div class="${ev.kind}"><span class="t">${fmtT(ev.t)}</span>${esc(ev.text)}</div>`).join('')
        : `<div class="muted">开启上帝视角（V）后可查看全服事件。</div>`;
    }
  },

  updateBars() {
    const sub = UI.subject();
    const ab = $('actionbar'), bd = $('boundary');
    const e = sub && sub.self ? sub.e : null;
    if (e && e.action) {
      ab.classList.remove('hidden');
      ab.querySelector('.lbl').textContent = (ACTION_NAMES[e.action.type] || '操作中') + '……（移动会打断）';
      ab.querySelector('i').style.width = Math.min(100, e.action.el / e.action.dur * 100) + '%';
    } else ab.classList.add('hidden');
    if (e && e.boundaryT > 0) {
      bd.classList.remove('hidden');
      const left = Math.max(0, Math.ceil(CONFIG.boundaryCountdown - e.boundaryT));
      bd.innerHTML = `请离开该区域<div class="n">${left}</div><div style="font-size:13px;font-weight:400">${e.zombie ? '前方是强力武装人员控制区' : '前方是 NPC 丧尸聚集区'}，倒计时结束将直接死亡</div>`;
    } else bd.classList.add('hidden');
  },

  // ---------------- 商店 ----------------
  openShop(b) {
    UI.shopB = b;
    $('shop').classList.remove('hidden');
    GAME.modalPause = true;
    UI.renderShop();
  },
  closeShop() {
    UI.shopB = null;
    $('shop').classList.add('hidden');
    GAME.modalPause = false;
  },
  renderShop() {
    const b = UI.shopB, e = W.ents[W.userId];
    if (!b || !e || !e.alive || !nearCounter(e, b) || W.t >= CONFIG.outbreakAt) { UI.closeShop(); return; }
    const all = Object.keys(ITEMS);
    const sellable = all.filter(k => e.inv[k] >= (k === 'ammo' ? 10 : 1));
    const box = $('shop').querySelector('.box');
    const items = Object.keys(b.stock);
    box.innerHTML = `<h2>${esc(b.name)}</h2><p class="muted">游戏已暂停。你有 <b style="color:var(--ink)">${e.money}</b> 元。第 4 天起商店无人营业，货架上的东西只能自己搜刮（不会补货）。</p>
      <h3>购买</h3>
      <div class="shop-row head"><span>商品</span><span class="num">价格</span><span class="num">库存</span><span class="num">已有</span><span></span><span></span></div>
      ${items.map(k => {
        const p = priceOf(e, b, k), own = k === 'ammo' ? e.inv.ammo + '发' : e.inv[k];
        return `<div class="shop-row"><span>${ITEMS[k].name}${p < ITEMS[k].price ? ' <span class="muted">警察折扣</span>' : ''}</span><span class="num">${p}</span><span class="num">${b.stock[k]}</span><span class="num">${own}</span><span></span><button data-buy="${k}" ${b.stock[k] > 0 && e.money >= p ? '' : 'disabled'}>买</button></div>`;
      }).join('')}
      <h3>卖给系统（半价）</h3>
      ${sellable.length ? sellable.map(k => `<div class="shop-row"><span>${ITEMS[k].name}</span><span class="num">${Math.floor(ITEMS[k].price * CONFIG.sellRatio)}</span><span></span><span class="num">${k === 'ammo' ? e.inv.ammo + '发' : e.inv[k]}</span><span></span><button data-sell="${k}">卖</button></div>`).join('') : '<p class="muted">没有可卖的东西</p>'}
      <div style="text-align:right;margin-top:12px"><button id="bShopClose">离开（Esc）</button></div>`;
    box.querySelectorAll('[data-buy]').forEach(btn => btn.onclick = () => { const err = buyItem(e, b, btn.dataset.buy); if (err) UI.toast(err); UI.renderShop(); });
    box.querySelectorAll('[data-sell]').forEach(btn => btn.onclick = () => { const err = sellItem(e, b, btn.dataset.sell); if (err) UI.toast(err); UI.renderShop(); });
    $('bShopClose').onclick = () => UI.closeShop();
  },

  // ---------------- 死亡（只对你自己播放） ----------------
  showDeath(e) {
    const d = $('death');
    d.innerHTML = `<h1>你已死亡</h1><p>${esc(e.cause)} · ${fmtT(W.t)}</p>
      <p class="muted">${e.cause === '越界' ? '你没有在 26 秒内离开危险区域。' : '本赛季你已彻底出局。'}可以留在本服观战，或去报名其他未开始的服务器。</p>
      <div class="btns"><button id="bWatch" class="primary">继续观战</button><button id="bNew">报名新的一局</button></div>`;
    d.classList.remove('hidden');
    UI.closeShop();
    $('bWatch').onclick = () => { d.classList.add('hidden'); UI.toast('观战中：Tab 切换视角，可调速到 32× 快进'); };
    $('bNew').onclick = () => location.reload();
  },

  // ---------------- 结算 ----------------
  showResults() {
    UI.resultsShown = true;
    UI.closeShop();
    $('death').classList.add('hidden');
    const players = W.ents.filter(e => e.type === 'player');
    const surv = e => (e.humanEnd !== null ? e.humanEnd : W.t);
    const humansTop = players.slice().sort((a, b) => surv(b) - surv(a)).slice(0, 10);
    const infTop = players.filter(e => e.turnedAt !== null).sort((a, b) => b.infections - a.infections || b.infectionsNpc - a.infectionsNpc).slice(0, 10);
    const killTop = players.filter(e => e.zombieKills > 0).sort((a, b) => b.zombieKills - a.zombieKills).slice(0, 5);
    const zLife = e => ((e.zombieEnd !== null ? e.zombieEnd : W.t) - e.turnedAt);
    const zTop = players.filter(e => e.turnedAt !== null).sort((a, b) => zLife(b) - zLife(a)).slice(0, 5);
    const name = e => (e.isUser ? '<b style="color:var(--ink)">你</b>' : esc(e.name));
    const fate = e => e.turnedAt !== null
      ? `第 ${Math.floor(e.turnedAt) + 1} 天${e.mother ? '发病' : '尸变'}${e.alive ? '，丧尸存活' : '，' + e.cause}`
      : (e.alive ? '存活到最后' : e.cause);
    const s = W.stats, st = W.samples[W.samples.length - 1];
    const daily = [];
    for (let d = 1; d <= Math.ceil(W.endT) + 1 && d <= 31; d++) {
      const smp = W.samples.filter(x => x.t <= d - 1 + 1e-6).pop();
      if (smp) daily.push([d, smp]);
    }
    const box = $('results').querySelector('.box');
    box.innerHTML = `<h2>赛季结束 · 第 ${Math.min(30, Math.floor(W.endT) + 1)} 天</h2>
      <p>${esc(W.endReason)}。本作没有胜利者，只列出榜单。</p>
      <div class="kpis">
        <div class="kpi"><span class="muted">存活人类</span><b>${st.humans}</b></div>
        <div class="kpi"><span class="muted">NPC 耗尽</span><b>${W.npcDepletedAt === null ? '未耗尽' : '第 ' + (Math.floor(W.npcDepletedAt) + 1) + ' 天'}</b></div>
        <div class="kpi"><span class="muted">感染总数（含 NPC）</span><b>${s.infections}</b></div>
        <div class="kpi"><span class="muted">入狱 / 保释 / 越狱</span><b>${s.jailed} / ${s.bailed} / ${s.escaped}</b></div>
      </div>
      <div id="resChart"></div>
      <div class="grid2">
        <div><h3>存活最长的人类</h3><table><tr><th>#</th><th>玩家</th><th>职业</th><th class="num">存活</th><th>结局</th></tr>
          ${humansTop.map((e, i) => `<tr><td>${i + 1}</td><td>${name(e)}</td><td>${PROFS[e.prof].name}</td><td class="num">${surv(e).toFixed(1)} 天</td><td>${esc(fate(e))}</td></tr>`).join('')}</table></div>
        <div><h3>感染人数最多的感染者</h3><table><tr><th>#</th><th>玩家</th><th class="num">感染玩家</th><th class="num">感染 NPC*</th><th>母体</th></tr>
          ${infTop.map((e, i) => `<tr><td>${i + 1}</td><td>${name(e)}</td><td class="num">${e.infections}</td><td class="num">${e.infectionsNpc}</td><td>${e.mother ? '是' : ''}</td></tr>`).join('') || '<tr><td colspan="5" class="muted">没有感染者</td></tr>'}</table>
          <p class="muted">* 感染 NPC 不计入排行，只作参考。</p></div>
        <div><h3>击杀丧尸最多</h3><table><tr><th>玩家</th><th>职业</th><th class="num">击杀</th></tr>
          ${killTop.map(e => `<tr><td>${name(e)}</td><td>${PROFS[e.prof].name}</td><td class="num">${e.zombieKills}</td></tr>`).join('') || '<tr><td colspan="3" class="muted">无</td></tr>'}</table></div>
        <div><h3>作为丧尸存活最久</h3><table><tr><th>玩家</th><th class="num">丧尸存活</th><th>结局</th></tr>
          ${zTop.map(e => `<tr><td>${name(e)}</td><td class="num">${zLife(e).toFixed(1)} 天</td><td>${e.alive ? '存活' : esc(e.cause)}</td></tr>`).join('') || '<tr><td colspan="3" class="muted">无</td></tr>'}</table></div>
      </div>
      <details><summary>其他统计</summary><p class="muted">被咬 ${s.bites} 次 · 换血 ${s.transfusions} 次 · 截肢 ${s.amputations} 次 · 治愈 ${s.cured} 人 · 服用抗生素 ${s.abxDoses} 次 · 撬金库 ${s.vault} 次 · 抢前台 ${s.register} 次 · 玩家间食物交易 ${s.trades} 次</p></details>
      <details><summary>每日数据表</summary><table><tr><th>天</th>${SERIES.map(se => `<th class="num">${se.name}</th>`).join('')}<th class="num">潜伏中</th></tr>
        ${daily.map(([d, x]) => `<tr><td>第 ${d} 天开始</td>${SERIES.map(se => `<td class="num">${x[se.key]}</td>`).join('')}<td class="num">${x.inc}</td></tr>`).join('')}</table></details>
      <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px">
        <button id="bCsv1">导出曲线数据 CSV</button><button id="bCsv2">导出玩家数据 CSV</button>
        <button id="bResClose">关闭（继续查看地图）</button><button id="bAgain" class="primary">再来一局</button></div>`;
    $('results').classList.remove('hidden');
    const ch = makeChart($('resChart'), 220);
    requestAnimationFrame(() => drawChart(ch, W.samples));
    $('bCsv1').onclick = () => downloadText('before_the_cure_曲线.csv', statsCSV());
    $('bCsv2').onclick = () => downloadText('before_the_cure_玩家.csv', playersCSV());
    $('bResClose').onclick = () => $('results').classList.add('hidden');
    $('bAgain').onclick = () => location.reload();
  },

  // ---------------- 帮助 ----------------
  buildHelp() {
    const k = (a, b) => `<span>${a.split(' ').map(x => `<kbd>${x}</kbd>`).join(' ')}</span><span>${b}</span>`;
    $('help').querySelector('.box').innerHTML = `<h2>操作说明</h2>
      <div class="keys">
        ${k('W A S D', '移动（死亡或观察模式下移动视角）')}${k('Shift', '奔跑（被感染时会加快发病）')}
        ${k('鼠标左键', '攻击（丧尸：咬人 / 撞门）')}${k('1 2 3', '近战 / 手枪 / 霰弹枪')}
        ${k('E', '互动：商店（前 3 天）· 搜刮（第 4 天起）· 捡背包 · 向旁边的玩家买食物 · 撬牢门 · 撬银行金库')}
        ${k('R', '抢前台（第 4 天起，商店/旅馆/加油站中央）')}
        ${k('Q', '用绷带包扎（连续被咬计数清零）')}${k('F', '吃东西')}${k('G', '服用抗生素（延缓发病，不能叠加）')}
        ${k('T', '换血（需在医院 + 血袋，可治愈）')}${k('X', '截肢（按两次确认，只能截被咬的手臂/腿）')}
        ${k('B', '在面前放路障（只挡丧尸）')}${k('Z', '下线睡觉 / 醒来（角色留在原地）')}
        ${k('空格', '暂停')}${k('[ ]', '减速 / 加速')}${k('V', '上帝视角')}${k('Tab', '观战时切换跟随对象')}${k('滚轮', '缩放')}${k('H', '显示 / 隐藏本说明')}
      </div>
      <h3>颜色</h3>
      <p><span style="color:${COLORS.human}">●</span> 人类玩家　<span style="color:${COLORS.pzombie}">●</span> 丧尸玩家　<span style="color:${COLORS.npc}">●</span> 健康 NPC　<span style="color:${COLORS.nzombie}">●</span> NPC 丧尸　<span style="color:#c77dff">●</span> 潜伏感染（仅上帝视角）</p>
      <h3>本原型实现的规则</h3>
      <ul class="rules muted">
        <li>第 1 天无法伤人；第 2 天对他人发起 3 次攻击入狱（罚款每次 100 赔给对方，没收武器）；前 3 天攻击犯人立即入狱；保释金 = 当前资金 50%（最低 500），再犯 100%（最低 1000）；第 4 天起可撬锁越狱。</li>
        <li>第 4 天约 10% 玩家突然变异；伤口未处理时第 1 次被咬 50% 感染、第 2 次必定感染；潜伏期 12 小时，本人不知道。</li>
        <li>换血（医院+血袋）或截肢（被咬的手臂/腿）可治愈；抗生素浓度保持在建议区间时延缓最多，过量有副作用。</li>
        <li>丧尸寿命 7 天（离线也减少），感染任何人（含 NPC）都重置寿命、能力回到峰值；只有感染玩家计入排行。NPC 丧尸寿命不重置。</li>
        <li>前 3 天发职业日收入、可向系统买卖；第 4 天起停发，商店变成可搜刮的场景，物资不刷新；可抢银行和前台。</li>
        <li>新闻只能从电视和收音机收听。越界 26 秒判定死亡。第 30 天解药研发成功，人类全灭则提前结束。</li>
      </ul>
      <div style="text-align:right"><button id="bHelpClose">关闭</button></div>`;
    $('bHelpClose').onclick = () => UI.showHelp(false);
  },
  showHelp(force) {
    const m = $('help');
    const show = force === undefined ? m.classList.contains('hidden') : force;
    m.classList.toggle('hidden', !show);
    GAME.modalPause = show || !!UI.shopB;
  },
};
