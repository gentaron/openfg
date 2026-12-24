const $ = (id) => document.getElementById(id);
const CATS = ["AI", "開発・サーバー", "API・データ", "素材・デザイン", "学ぶ・読む", "仕事の道具", "自分で動かす", "期間限定"];
const FLAGS = { noreg: "登録なし", nocard: "カード不要" };
const PAGE = 40;
const state = { items: [], q: "", cat: "", flag: new Set(), only: "", shown: PAGE };
let kept = new Set();
try { kept = new Set(JSON.parse(localStorage.getItem("kept") || "[]")); } catch { /* 保存できない環境では、その場かぎり */ }

// 日本語で探しても英語の説明に当たるようにする
const WORDS = { 天気: "weather", フォント: "font", メール: "email mail", ゲーム: "game", 写真: "photo", 画像: "image", 音楽: "music", 動画: "video",
  地図: "map geo", 翻訳: "translat", 本: "book", 論文: "paper research", 株: "stock market", 為替: "currency exchange", 仮想通貨: "crypto",
  サーバー: "server hosting", データベース: "database", ドメイン: "domain", アイコン: "icon", イラスト: "illustration", 監視: "monitor", 認証: "auth",
  ニュース: "news", スポーツ: "sport", 料理: "food recipe", 動物: "animal", 健康: "health", 予定: "calendar", 家計: "money budget", 検索: "search",
  音声: "speech voice audio", 効果音: "sound", 宇宙: "space nasa", 交通: "transport", 統計: "statistic", 政府: "government", パスワード: "password",
  メモ: "note", 写経: "tutorial", 講座: "course", 色: "color palette", 分析: "analytic", 決済: "payment", ストレージ: "storage", 自動化: "automation" };

const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== ""));
  return node;
};
const link = (x) => el("a", { href: /^https?:\/\//.test(x.url) ? x.url : "#", target: "_blank", rel: "noopener noreferrer", textContent: x.name });
const isNew = (x) => x.first && Date.now() - Date.parse(x.first) < 8 * 864e5;
const yen = new Intl.NumberFormat("ja-JP");

function daysLeft(until) {
  const [y, m, d] = until.slice(0, 10).split("-").map(Number);
  const now = new Date();
  return Math.round((new Date(y, m - 1, d) - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
}
function deadline(x) {
  if (!x.until) return el("p", { className: "until", textContent: "終了日の記載なし" });
  const left = daysLeft(x.until), [, m, d] = x.until.slice(0, 10).split("-").map(Number);
  return el("p", { className: left <= 2 ? "until soon" : "until",
    textContent: `${m}月${d}日まで（${left < 0 ? "終了間近" : left === 0 ? "今日まで" : `あと${left}日`}）` });
}

function keepButton(x) {
  const button = el("button", { type: "button", className: "keep" });
  const paint = () => {
    const on = kept.has(x.id);
    button.setAttribute("aria-pressed", on);
    button.setAttribute("aria-label", `${x.name}を${on ? "とっておくのをやめる" : "とっておく"}`);
    button.textContent = on ? "★" : "☆";
  };
  button.addEventListener("click", () => {
    kept.has(x.id) ? kept.delete(x.id) : kept.add(x.id);
    try { localStorage.setItem("kept", JSON.stringify([...kept])); } catch { /* 上と同じ */ }
    paint();
    controls();
  });
  paint();
  return button;
}

function row(x, tag = "li") {
  const meta = el("p", { className: "meta" });
  if (isNew(x)) meta.append(el("span", { className: "new", textContent: "新入荷" }));
  for (const f of Object.keys(FLAGS)) if (x.flags.includes(f)) meta.append(el("span", { className: "good", textContent: FLAGS[f] }));
  if (x.flags.includes("card")) meta.append(el("span", { className: "warn", textContent: "カードが必要" }));
  meta.append(el("span", { textContent: x.cat }));
  if (x.section) meta.append(el("span", { textContent: x.section }));
  return el(tag, { className: "row" }, link(x), el("div", {}, el("p", { textContent: x.ja || x.desc }), x.until ? deadline(x) : "", meta), keepButton(x));
}

function matches(x) {
  if (state.cat && x.cat !== state.cat) return false;
  if (state.only === "new" && !isNew(x)) return false;
  if (state.only === "kept" && !kept.has(x.id)) return false;
  for (const f of state.flag) if (!x.flags.includes(f)) return false;
  return state.terms.every((options) => options.some((t) => x.text.includes(t)));
}
function score(x) {
  const name = x.name.toLowerCase();
  return state.terms.reduce((n, options) => n + (options.some((t) => name.includes(t)) ? 2 : 0), 0) + (x.pick ? 3 : 0);
}

function render() {
  state.terms = state.q.toLowerCase().split(/[\s　]+/).filter(Boolean).map((t) => [t, ...(WORDS[t] || "").split(" ").filter(Boolean)]);
  let found = state.items.filter(matches);
  if (state.terms.length) found = found.map((x) => [score(x), x]).sort((a, b) => b[0] - a[0]).map(([, x]) => x);
  $("count").textContent = found.length ? `${yen.format(found.length)}件` : state.only === "kept" && !kept.size
    ? "まだ何もありません。☆を押すと、ここに並びます。" : "見つかりませんでした。言葉を短くするか、条件を外してください。";
  $("rows").replaceChildren(...found.slice(0, state.shown).map((x) => row(x)));
  $("more").hidden = found.length <= state.shown;
  const browsing = !state.q && !state.cat && !state.only && !state.flag.size;
  $("today").hidden = !browsing || !$("today-list").children.length;
  $("limited").hidden = !browsing || !$("limited-list").children.length;
  $("picks").hidden = !browsing || !$("pick-list").children.length;
  $("all-title").textContent = browsing ? "全品" : "探した結果";
}
const update = () => { state.shown = PAGE; controls(); render(); };

function toggle(label, on, act) {
  const b = el("button", { type: "button", textContent: label });
  b.setAttribute("aria-pressed", on);
  b.addEventListener("click", () => { act(); update(); });
  return b;
}
function controls() {
  const focused = document.activeElement?.closest?.(".filters") ? document.activeElement.textContent.replace(/（.*/, "") : null;
  $("cats").replaceChildren(toggle("全部", !state.cat, () => { state.cat = ""; }),
    ...CATS.map((c) => toggle(c, state.cat === c, () => { state.cat = state.cat === c ? "" : c; })));
  const fresh = state.items.filter(isNew).length;
  const only = (id, label) => toggle(label, state.only === id, () => { state.only = state.only === id ? "" : id; });
  $("flags").replaceChildren(only("new", `新入荷（${yen.format(fresh)}）`), only("kept", `とっておき（${kept.size}）`),
    ...Object.entries(FLAGS).map(([f, label]) => toggle(label, state.flag.has(f), () => { state.flag.has(f) ? state.flag.delete(f) : state.flag.add(f); })));
  if (focused) [...document.querySelectorAll(".filters button")].find((b) => b.textContent.replace(/（.*/, "") === focused)?.focus();
}

function drawOne() {
  const pool = state.items.filter((x) => x.desc || x.ja);
  if (!pool.length) return;
  $("prize-body").replaceChildren(row(pool[Math.floor(Math.random() * pool.length)], "div"));
  if (!$("prize").open) $("prize").showModal();
}

async function load(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

async function start() {
  const [catalog, picks] = await Promise.all([load("catalog.json"), load("picks.json").catch(() => [])]);
  const picked = picks.map(([cat, name, url, ja, flags]) => ({ id: "pick:" + url, cat, name, url, ja, desc: ja, flags, section: "", first: "", pick: true }));
  const names = new Set(picked.map((x) => x.url.replace(/\/$/, "")));
  state.items = [...picked, ...catalog.items.filter((x) => !names.has(x.url.replace(/\/$/, "")))];
  for (const x of state.items) x.text = `${x.name} ${x.ja || ""} ${x.desc} ${x.section} ${x.cat}`.toLowerCase();

  const at = new Date(catalog.updated);
  $("edition").textContent = `${at.getMonth() + 1}月${at.getDate()}日号　世界の無料品 ${yen.format(state.items.length)}点`;
  const age = Math.floor((Date.now() - at) / 864e5);
  if (age >= 2) $("edition").append(el("strong", { textContent: `　更新が${age}日止まっています` }));

  const byId = new Map(state.items.map((x) => [x.id, x]));
  const { date = "", picks: chosen = [] } = catalog.today || {};
  $("today-list").replaceChildren(...chosen.filter((p) => byId.has(p.id)).map((p) => {
    const x = byId.get(p.id);
    return el("li", {}, link(x), el("p", { textContent: p.why }), x.until ? deadline(x) : "", el("p", { className: "meta", textContent: x.cat }));
  }));
  if (date && date !== catalog.updated.slice(0, 10)) $("today-title").textContent = `${Number(date.slice(5, 7))}月${Number(date.slice(8))}日の目玉`;
  const ai = catalog.ai || {};
  $("ai").textContent = !ai.on ? "AIはまだ動いていません。鍵の入れ方はREADMEにあります。" : ai.error ? `AIが止まりました（${ai.error}）。次の更新でもう一度試します。`
    : `AI: ${ai.models.join("、")}。今回${yen.format(ai.translated)}件を日本語にしました。残りは${yen.format(ai.left)}件です。`;

  const worth = (x) => Number((x.worth || "").replace(/[^\d.]/g, "")) || 0;
  $("limited-list").replaceChildren(...state.items.filter((x) => x.cat === "期間限定" && worth(x) && (!x.until || daysLeft(x.until) >= 0))
    .sort((a, b) => Boolean(b.until) - Boolean(a.until) || worth(b) - worth(a)).slice(0, 8).map((x) => el("li", { className: "tag" }, link(x), deadline(x),
      el("p", { className: "price" }, el("s", { textContent: x.worth }), el("b", { textContent: "0円" })))));
  $("pick-list").replaceChildren(...CATS.map((c) => [c, picked.filter((x) => x.cat === c)]).filter(([, list]) => list.length)
    .map(([c, list]) => el("section", {}, el("h3", { textContent: c }), el("ul", {}, ...list.map((x) => el("li", {}, link(x), el("p", { textContent: x.ja })))))));
  $("sources").replaceChildren(...catalog.sources.map((s) => el("li", { textContent: `${s.name}　${yen.format(s.count)}件${s.error ? `　今回は読めず、前回の分を表示（${s.error}）` : ""}` })));
  update();
}

let timer;
$("q").addEventListener("input", (e) => { clearTimeout(timer); timer = setTimeout(() => { state.q = e.target.value.trim(); update(); }, 120); });
document.querySelector(".search").addEventListener("submit", (e) => { e.preventDefault(); $("all").scrollIntoView(); });
$("more").addEventListener("click", () => { state.shown += PAGE; render(); });
$("limited-more").addEventListener("click", () => { state.cat = "期間限定"; update(); $("all").scrollIntoView(); });
$("draw").addEventListener("click", drawOne);
$("again").addEventListener("click", drawOne);
$("close").addEventListener("click", () => $("prize").close());
start().catch((e) => {
  console.error(e);
  $("edition").textContent = "データを読み込めませんでした。少し待ってから、ページを開き直してください。";
});
