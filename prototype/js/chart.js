'use strict';
// ============================================================
// 赛季人数曲线：人类玩家 / 丧尸玩家 / 健康 NPC / NPC 丧尸
// ============================================================
const SERIES = [
  { key: 'humans', name: '人类玩家', color: COLORS.human },
  { key: 'pz', name: '丧尸玩家', color: COLORS.pzombie },
  { key: 'npc', name: '健康 NPC', color: COLORS.npc },
  { key: 'nz', name: 'NPC 丧尸', color: COLORS.nzombie },
];

function makeChart(container, height) {
  container.innerHTML = '';
  const legend = document.createElement('div');
  legend.className = 'legend';
  legend.innerHTML = SERIES.map(s => `<span><i style="background:${s.color}"></i>${s.name}</span>`).join('');
  const wrap = document.createElement('div');
  wrap.className = 'chart-wrap';
  const cv = document.createElement('canvas');
  cv.style.height = height + 'px';
  const tip = document.createElement('div');
  tip.className = 'chart-tip';
  wrap.append(cv, tip);
  container.append(legend, wrap);
  const ch = { cv, tip, samples: [], hoverX: null, tMax: CONFIG.seasonDays };
  cv.addEventListener('mousemove', ev => { const r = cv.getBoundingClientRect(); ch.hoverX = ev.clientX - r.left; drawChart(ch); });
  cv.addEventListener('mouseleave', () => { ch.hoverX = null; tip.style.display = 'none'; drawChart(ch); });
  return ch;
}

function drawChart(ch, samples) {
  if (samples) ch.samples = samples;
  const cv = ch.cv, dpr = Math.min(2, window.devicePixelRatio || 1);
  const w = cv.clientWidth, h = cv.clientHeight;
  if (!w || !h) return;
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  const ctx = cv.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const pad = { l: 34, r: 64, t: 8, b: 22 };
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const data = ch.samples;
  const tMax = ch.tMax;
  let yMax = 10;
  for (const s of data) for (const se of SERIES) yMax = Math.max(yMax, s[se.key]);
  yMax = Math.ceil(yMax / 10) * 10;
  const X = t => pad.l + (t / tMax) * pw, Y = v => pad.t + ph - (v / yMax) * ph;

  // 网格与坐标
  ctx.font = `11px ${FONT}`; ctx.fillStyle = '#898781'; ctx.strokeStyle = '#2c2c2a'; ctx.lineWidth = 1;
  ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  for (let i = 0; i <= 4; i++) {
    const v = yMax * i / 4, y = Y(v);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(pad.l + pw, y); ctx.stroke();
    ctx.fillText(String(Math.round(v)), pad.l - 6, y);
  }
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  for (const d of [1, 5, 10, 15, 20, 25, 30]) ctx.fillText('第' + d + '天', X(d - 1), pad.t + ph + 6);
  ctx.strokeStyle = '#383835';
  ctx.beginPath(); ctx.moveTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph); ctx.stroke();
  // 爆发线
  const xo = X(CONFIG.outbreakAt);
  ctx.setLineDash([3, 4]); ctx.strokeStyle = '#555';
  ctx.beginPath(); ctx.moveTo(xo, pad.t); ctx.lineTo(xo, pad.t + ph); ctx.stroke(); ctx.setLineDash([]);
  ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = '#898781';
  ctx.fillText('爆发', xo + 4, pad.t + 2);

  if (!data.length) return;
  // 折线
  ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  for (const se of SERIES) {
    ctx.strokeStyle = se.color;
    ctx.beginPath();
    data.forEach((s, i) => { const x = X(s.t), y = Y(s[se.key]); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
    ctx.stroke();
  }
  // 末端直接标注（错开避免重叠）
  const last = data[data.length - 1];
  const labels = SERIES.map(se => ({ se, y: Y(last[se.key]), v: last[se.key] })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < labels.length; i++) if (labels[i].y - labels[i - 1].y < 12) labels[i].y = labels[i - 1].y + 12;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.font = `11px ${FONT}`;
  for (const l of labels) {
    ctx.fillStyle = l.se.color; ctx.fillRect(X(last.t) + 6, l.y - 1, 6, 2);
    ctx.fillStyle = '#c3c2b7'; ctx.fillText(`${l.v} ${l.se.name.replace(' ', '')}`, X(last.t) + 14, l.y);
  }
  // 悬停十字线 + 提示
  if (ch.hoverX !== null) {
    const t = U.clamp((ch.hoverX - pad.l) / pw * tMax, 0, last.t);
    let s = data[0];
    for (const d of data) { if (Math.abs(d.t - t) < Math.abs(s.t - t)) s = d; }
    const x = X(s.t);
    ctx.strokeStyle = '#898781'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
    for (const se of SERIES) {
      ctx.fillStyle = se.color; ctx.strokeStyle = '#1a1a19'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x, Y(s[se.key]), 4, 0, 7); ctx.fill(); ctx.stroke();
    }
    const tip = ch.tip;
    tip.innerHTML = `<b>第 ${Math.floor(s.t) + 1} 天 ${String(Math.floor((s.t % 1) * 24)).padStart(2, '0')}:00</b>` +
      SERIES.map(se => `<div><i style="background:${se.color}"></i>${se.name}<span>${s[se.key]}</span></div>`).join('') +
      `<div class="muted">潜伏感染中（隐藏）<span>${s.inc}</span></div>`;
    tip.style.display = 'block';
    const tw = tip.offsetWidth;
    tip.style.left = (x + 12 + tw > w ? x - 12 - tw : x + 12) + 'px';
    tip.style.top = pad.t + 'px';
  }
}

function statsCSV() {
  const rows = [['赛季时间(天)', '第几天', '人类玩家', '丧尸玩家', '健康NPC', 'NPC丧尸', '潜伏感染中']];
  for (const s of W.samples) rows.push([s.t.toFixed(2), Math.floor(s.t) + 1, s.humans, s.pz, s.npc, s.nz, s.inc]);
  return '﻿' + rows.map(r => r.join(',')).join('\n');
}
function playersCSV() {
  const rows = [['玩家', '职业', '结局', '作为人类存活(天)', '感染玩家数', '感染NPC数', '击杀丧尸', '击杀玩家', '入狱次数', '是否母体']];
  for (const e of W.ents) {
    if (e.type !== 'player') continue;
    rows.push([e.name, PROFS[e.prof].name, e.alive ? (e.zombie ? '存活丧尸' : '存活人类') : e.cause,
      ((e.humanEnd !== null ? e.humanEnd : W.t)).toFixed(2), e.infections, e.infectionsNpc, e.zombieKills, e.kills, e.jailCount, e.mother ? '是' : '']);
  }
  return '﻿' + rows.map(r => r.join(',')).join('\n');
}
function downloadText(name, text) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
