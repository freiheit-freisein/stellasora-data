// 計算ツール（stellasora-calc）のロスレコのデータから、v1/records.json（ロスレコ）と v1/notes.json（音符）を作る。
//   使い方: node tools/import_calc_records.js [../stellasora-calc]
//   読むもの: 計算ツールの data.js・data/lr_auto.js・sim_lr.js（計算ツールが画面で使うのと同じデータ）、
//             sources/confirmed-records.json（画面で確かめた記録）、sources/record-ids.json（ロスレコの名前 → キー。一度付けたキーは変えない）
//   Wiki の文章（効果の説明文）は、配るデータに入れない（数値と、効果の分類だけ）。
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, "..");
const CALC = process.argv[2] || path.join(ROOT, "..", "stellasora-calc");
const today = new Date().toISOString().slice(0, 10);

const ctx = { console };
ctx.window = ctx; ctx.SIM = {};
vm.createContext(ctx);
// data/lr_new.js は、日本語Wikiにまだ無い新しいロスレコ（LR_AUTO に足す。2026-12-09 から）
for (const f of ["est.js", "data.js", "data/lr_auto.js", "data/lr_new.js", "sim_lr.js"]) vm.runInContext(fs.readFileSync(path.join(CALC, f), "utf8"), ctx, { filename: f });
const L = ctx.LOSTRECORDS, FX = ctx.SIM.LR_FX, AUTO = ctx.LR_AUTO, NOTES = ctx.NOTES;

const EL = { 水: "Aqua", 風: "Ventus", 光: "Lux", 火: "Ignis", 地: "Terra", 闇: "Umbra" };
// 音符のキー（名前はキーにしない）
const NOTE = { 強撃: "strike", 幸運: "luck", 爆発: "burst", 体力: "vital", 集中: "focus", 器用: "dex", 必殺: "ult",
  水: "aqua", 風: "ventus", 光: "lux", 火: "ignis", 地: "terra", 闇: "umbra" };
const problems = [];
const noteKey = (ja, where) => {
  const m = String(ja).replace("強擊", "強撃").match(/^(.+)の音符$/);
  const k = m && NOTE[m[1]];
  // 分からない音符（Wikiの「解放条件」「〇〇の音符」など）は書かない。足りないもの一覧に「解放の音符が分からない」と出る
  return k;
};
const r6 = x => x == null || isNaN(x) ? null : +(+x).toFixed(6);

// キー（一度付けたら変えない）
const idsPath = path.join(ROOT, "sources", "record-ids.json");
const ids = fs.existsSync(idsPath) ? JSON.parse(fs.readFileSync(idsPath, "utf8")) : { about: "ロスレコの日本語名 → キー。一度付けたキーは変えない（tools/import_calc_records.js が足していく）", items: {} };
for (const r of L) {
  const had = ids.items[r.name];
  if (had && had !== r.id) throw new Error(`ロスレコ ${r.name} のキーが ${had} から ${r.id} に変わっています。計算ツールのキーを戻してください`);
  ids.items[r.name] = r.id;
}
const now = new Set(L.map(r => r.id));
for (const [n, k] of Object.entries(ids.items)) if (!now.has(k)) problems.push(`公開したキー ${k}（${n}）が計算ツールから消えています`);

const conf = JSON.parse(fs.readFileSync(path.join(ROOT, "sources", "confirmed-records.json"), "utf8")).items;
const confOf = (rid, part, aid) => conf.filter(c => c.record === rid && c.part === part && (aid == null || c.assist === aid));
for (const c of conf) if (!now.has(c.record)) problems.push(`confirmed-records.json：ロスレコ ${c.record} がありません`);

const ROMAN = { I: 1, II: 2, III: 3, IV: 4, V: 5, VI: 6 };
const mapE = e => {
  const o = { k: e.k, to: e.to };
  if (e.el) o.el = EL[e.el] || e.el;
  if (e.stk) o.stk = e.stk;
  return o;
};
// 1つの効果（core なら突破1〜6、assist なら Lv1〜5）
function item(it, n, src, okLv, where) {
  const o = {};
  if (it.off) o.off = true;
  if (it.skip || !(it.e || []).length) {
    o.e = [];
    o.missing = "数値と分類がまだありません";
    return o;
  }
  o.e = it.e.map(e => {
    const v = [];
    for (let lv = 1; lv <= n; lv++) {
      const x = typeof e.v === "function" ? e.v(lv) : Array.isArray(e.v) ? e.v[lv - 1] : e.v;
      v.push(x == null ? null : r6(x));
    }
    return Object.assign(mapE(e), { v });
  });
  o.source = [];
  for (let lv = 1; lv <= n; lv++) o.source.push(okLv.includes(lv) ? "game" : (typeof src === "function" ? src(lv) : src));
  return o;
}

const autoByName = Object.fromEntries(AUTO.map(r => [r.name, r]));
const records = L.map(r => {
  const fx = FX[r.id], a = autoByName[r.name];
  const out = { id: r.id, ja: r.name };
  if (r.rarity) out.rarity = r.rarity;
  if (EL[r.element]) out.element = EL[r.element];
  // 基礎ステータス（突破で変わる。画面の値は、そのときの突破つき）
  out.stats = [];
  if (!r.auto) {
    const c = confOf(r.id, "stats")[0];
    const s = { values: r.stats, source: c ? "game" : "calc" };
    if (c && c.rank) s.rank = c.rank;
    out.stats.push(s);
  }
  // data/lr_new.js のもの（seen あり）は、ゲームの画面と推定。Wiki の値ではない
  const sn = a && a.seen;
  if (a && a.stats && Object.keys(a.stats).length) out.stats.push(sn ? (sn.stats ? { values: a.stats, source: "game", rank: 6 } : { values: a.stats, source: "interp", note: "仮（同じ種類のロスレコの値。ゲームでは未確認）" }) : { values: a.stats, source: "wiki_ja", note: "Wikiの値（突破・Lvは最大と見られる）" });
  // サブに付けたときの音符
  const sub = (r.sub && r.sub.startNotes) || (a && a.sub) || [];
  if (sub.length) out.sub = { notes: sub.map(x => ({ note: noteKey(x.note, r.name), lv: x.lv })).filter(x => x.note), source: confOf(r.id, "sub").length ? "game" : sn ? (sn.sub ? "game" : "interp") : (r.auto ? "wiki_ja" : "calc") };
  // コア効果（突破 1〜6）・アシスト効果（Lv1〜5）
  const coreOk = confOf(r.id, "core").flatMap(c => c.levels || []);
  if (fx && !fx.auto && !r.autoFx) {
    // 手で入れたもの: 画面で見た突破（r0）の値。ほかの突破は「突破1つごとに 突破1の値の+20%」で伸ばした値（星5だけ）
    const r0 = ROMAN[(r.core && r.core.rank) || ""] || 1;
    const mul = n => 1 + 0.2 * (n - 1);
    out.core = { ja: (r.core && r.core.name) || r.name, items: (fx.core || []).map(c => {
      const it = { e: (c.e || []).map(e => Object.assign({}, e, { v: lv => r.rarity >= 5 ? (typeof e.v === "function" ? e.v(lv) : e.v) * mul(lv) / mul(r0) : (lv === r0 ? (typeof e.v === "function" ? e.v(lv) : e.v) : null) })), off: c.off };
      return item(it, 6, lv => r.rarity >= 5 ? "interp" : null, coreOk, r.name);
    }) };
    out.assists = (fx.assists || []).map(x => ({ id: x.id, ja: x.name, notes: x.notes.map(n => noteKey(n, r.name)), base: x.base,
      items: x.items.map(it => item(it, 5, "interp", confOf(r.id, "assist", x.id).flatMap(c => c.levels || []), r.name)) }));
  } else if (sn && fx) {
    // 画面で見た段だけ game、ほかは計算ノートの推定（sim_lr.js が est.js で埋めた値）で interp
    const est = it => ({ off: it.off, skip: it.skip, e: (it.e || []).map(e => Object.assign({}, e, { v: lv => e.v(lv) / (e.stk || 1) })) });
    out.core = { ja: a.coreName || r.name, items: fx.core.map(c => item(est(c), 6, "interp", sn.core || [], r.name)) };
    out.assists = fx.assists.map(x => ({ id: x.id, ja: x.name, notes: x.notes.map(n => noteKey(n, r.name)).filter(Boolean), base: x.base,
      items: x.items.map(it => item(est(it), 5, "interp", sn.assist || [], r.name)) }));
  } else if (a) {
    out.core = { ja: a.coreName || r.name, items: a.core.map(c => item(c, 6, "wiki_ja", coreOk, r.name)) };
    out.assists = a.assists.map(x => ({ id: x.id, ja: x.name, notes: x.notes.map(n => noteKey(n, r.name)).filter(Boolean), base: x.base,
      items: x.items.map(it => item(it, 5, "wiki_ja", confOf(r.id, "assist", x.id).flatMap(c => c.levels || []), r.name)) }));
  }
  if (r.core && r.core.rank && ROMAN[r.core.rank] && !r.auto) out.seenRank = ROMAN[r.core.rank];
  return out;
});

const notes = Object.entries(NOTE).map(([ja, id]) => {
  const n = NOTES[ja + "の音符"];
  const o = { id, ja: ja + "の音符" };
  if (n) Object.assign(o, { stat: n.stat.replace(/^elemDmg:.+/, "elemDmg"), perLv: n.perLv, source: "game" });
  if (EL[ja]) o.element = EL[ja];
  return o;
});

function write(name, source, items) {
  const head = { schema: 1, updated: today, license: "CC-BY-4.0", source };
  let s = "{\n" + Object.entries(head).map(([k, v]) => `  ${JSON.stringify(k)}: ${JSON.stringify(v)},\n`).join("") + '  "items": [\n';
  s += items.map(x => "    " + JSON.stringify(x)).join(",\n") + "\n  ]\n}\n";
  fs.writeFileSync(path.join(ROOT, "v1", name + ".json"), s);
  console.log(name, items.length);
}
write("records", "stellasora-calc（計算ツール）のロスレコ：ゲームの画面で確かめた値と、日本語Wikiの数値", records);
write("notes", "ゲームの画面（星ノ塔のバッグの「音符効果」）", notes);
fs.writeFileSync(idsPath, JSON.stringify(ids, null, 1) + "\n");
const uniq = [...new Set(problems)];
fs.writeFileSync(path.join(ROOT, "sources", "import-problems.txt"), uniq.join("\n") + (uniq.length ? "\n" : ""));
console.log("気になるところ", uniq.length, "件（sources/import-problems.txt）");
