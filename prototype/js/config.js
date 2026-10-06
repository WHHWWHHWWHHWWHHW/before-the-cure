'use strict';
// ============================================================
// Before the Cure —— 网页原型 · 可调参数
// 所有"天"均为赛季日（= 现实日，原型中被压缩为 daySeconds 秒）
// ============================================================
const CONFIG = {
  // ---- 规模 ----
  players: 32,               // 玩家人数（含你自己）
  npcRatio: 1.2,             // NPC 数量 = 玩家人数 × npcRatio
  daySeconds: 120,           // 1 赛季日 = 多少现实秒（原型时间压缩）
  seasonDays: 30,

  // ---- 赛季节点（以赛季开始后经过的天数计，0 = 第 1 天开始）----
  lawDayStart: 1,            // 第 2 天：法治期
  panicDayStart: 2,          // 第 3 天：恐慌期
  outbreakAt: 3,             // 第 4 天：爆发
  outbreakRatio: 0.10,       // 爆发时变异的玩家比例

  // ---- 感染 ----
  firstBiteChance: 0.5,      // 伤口未处理时：第 1 次被咬感染概率；第 2 次必感染
  biteIncubationDays: 0.5,   // 被咬后潜伏期（12 小时）
  zombieLifespanDays: 7,     // 丧尸寿命
  incubRunMult: 1.3,         // 奔跑时潜伏期推进加快（蛇毒思路）
  incubRestMult: 0.8,        // 静止时推进变慢

  // ---- 抗生素浓度 ----
  abxDose: 0.5,              // 每次服药增加的浓度
  abxDosePharm: 0.6,         // 药剂师
  abxDecayPerDay: 2.4,       // 每天下降（约 4 小时从 0.8 降到 0.4）
  abxBandLow: 0.4,           // 建议区间下限
  abxBandHigh: 1.0,          // 建议区间上限（超过 = 过量，有副作用）
  abxMaxSlow: 0.6,           // 区间内潜伏期最多减速 60%

  // ---- 经济 ----
  startMoneyMin: 800,
  startMoneyMax: 1200,
  sellRatio: 0.5,            // 卖给系统的价格比例
  policeGunDiscount: 0.2,

  // ---- 监狱 ----
  attacksToJail: 3,
  finePerAttack: 100,
  bailRatio: 0.5, bailMin: 500,
  bailRepeatRatio: 1.0, bailRepeatMin: 1000,
  confiscateWeapons: true,

  // ---- 生存 ----
  hungerPerDay: 20,
  starveHpPerDay: 25,
  regenPerDay: 10,
  foodValue: 40,
  foodTradePrice: 40,       // AI 玩家之间买卖食物的价格
  boundaryCountdown: 26,     // 越界倒计时（秒）

  // ---- 移动 / 战斗（单位：像素、秒）----
  humanWalk: 80, humanRun: 118,
  zombieBaseSpeed: 84,       // 丧尸玩家基础速度，能力峰值时 × (1 + zombiePeakBonus)
  zombiePeakBonus: 0.3,
  zombieVaultAbility: 0.8,   // 能力高于此值时可翻越路障（攀爬跳跃）
  zombieHp: 180, zombieBite: 15, zombieDoorDps: 5,
  npcZombieSpeed: 46, npcZombieHp: 100, npcZombieBite: 10, npcZombieDoorDps: 2.5, npcZombieSense: 120,
  zombieSense: 200,          // 丧尸玩家（AI）的感知范围
  doorHp: 400, cellDoorHp: 600, barricadeHp: 400,

  // ---- AI 玩家在线模拟（模拟真人离线睡觉）----
  botOnline: [0.05, 0.15],   // 每次在线时长（天）
  botOffline: [0.15, 0.45],  // 每次离线时长（天）
};

const PROFS = {
  doctor:      { name: '医生',       income: 200, desc: '换血、截肢更快；治疗量更高' },
  nurse:       { name: '护士',       income: 150, desc: '包扎极快；换血较快' },
  pharmacist:  { name: '药剂师',     income: 150, desc: '能看到抗生素浓度数值；服药效果更好、代谢更慢' },
  police:      { name: '警察',       income: 150, desc: '开局带手枪和 12 发子弹；枪店 8 折' },
  veteran:     { name: '退伍军人',   income: 150, desc: '枪法更准，伤害 +20%' },
  hunter:      { name: '猎人',       income: 100, desc: '霰弹枪更准；每天狩猎获得 1 份食物' },
  firefighter: { name: '消防员',     income: 150, desc: '生命值 130；近战伤害高；撬锁越狱更快' },
  electrician: { name: '电气工程师', income: 200, desc: '破解银行金库更快；收音机电池更耐用' },
  mechanic:    { name: '机修工',     income: 150, desc: '搜刮、抢劫等操作更快；开枪间隔更短' },
  carpenter:   { name: '木匠',       income: 100, desc: '路障耐久翻倍，放置更快' },
  farmer:      { name: '农夫',       income: 100, desc: '每天收获 2 份食物' },
  cook:        { name: '厨师',       income: 100, desc: '吃东西回复翻倍' },
  fisher:      { name: '渔夫',       income: 100, desc: '每天钓到 2 份食物' },
};
const PROF_KEYS = Object.keys(PROFS);

const ITEMS = {
  pistol:     { name: '手枪',     price: 500 },
  shotgun:    { name: '霰弹枪',   price: 800 },
  ammo:       { name: '子弹×10',  price: 40, qty: 10 },
  bandage:    { name: '绷带',     price: 30 },
  antibiotic: { name: '抗生素',   price: 80 },
  bloodbag:   { name: '血袋',     price: 250 },
  food:       { name: '食物',     price: 15 },
  radio:      { name: '收音机',   price: 100 },
  battery:    { name: '电池',     price: 20 },
  barricade:  { name: '路障',     price: 50 },
};

const WEAPONS = {
  melee:   { name: '近战', range: 30, cone: 0.75, dmg: 10, cd: 0.6 },
  pistol:  { name: '手枪', range: 380, spread: 0.07, dmg: 28, cd: 0.45, pellets: 1 },
  shotgun: { name: '霰弹枪', range: 220, spread: 0.24, dmg: 13, cd: 1.0, pellets: 6 },
};

// 图表/实体配色（深色主题，取自已验证的分类色板）
const COLORS = {
  human: '#3987e5',      // 人类玩家
  pzombie: '#d95926',    // 丧尸玩家
  npc: '#199e70',        // 健康 NPC
  nzombie: '#c98500',    // NPC 丧尸
};
