// OptimaX — ретранслятор анонімних результатів тестів у Telegram (Cloudflare Worker).
//
// Програма надсилає сюди JSON (src/core/telemetry.py), ретранслятор перевіряє формат, обмежує частоту й пересилає
// коротке повідомлення в Telegram автора. Токен бота й chat_id — секрети Worker'а (BOT_TOKEN, CHAT_ID), у програмі
// їх немає. IP використовується лише в пам'яті для обмеження частоти й нікуди не пересилається.

const MAX_BYTES = 2048;
const KINDS = { smart: "Розумна оптимізація", fps: "Замір FPS у грі", bench: "GPU-тест" };
const PER_IP_HOUR = 20;
const PER_ISOLATE_HOUR = 400;
const hits = new Map(); // ip -> [мітки часу]
let total = [];

function limited(ip, now) {
  const hour = now - 3600_000;
  total = total.filter((t) => t > hour);
  const mine = (hits.get(ip) || []).filter((t) => t > hour);
  if (mine.length >= PER_IP_HOUR || total.length >= PER_ISOLATE_HOUR) return true;
  mine.push(now);
  total.push(now);
  hits.set(ip, mine);
  if (hits.size > 5000) hits.clear();
  return false;
}

const str = (v, n) => (typeof v === "string" && v.length <= n ? v : null);
const num = (v) => (typeof v === "number" && Number.isFinite(v) && Math.abs(v) < 1e7 ? v : null);

function metric(m) {
  if (!m || typeof m !== "object" || Array.isArray(m)) return null;
  const out = {};
  for (const k of ["avg", "low1", "low01", "score"]) {
    if (k in m) {
      if (num(m[k]) === null) return null;
      out[k] = m[k];
    }
  }
  return out;
}

// Лише відомі поля відомих типів — усе інше відкидаємо цілим записом
function validate(p) {
  if (!p || typeof p !== "object" || p.v !== 1 || !(p.kind in KINDS)) return null;
  const app = str(p.app, 16), cpu = str(p.cpu, 64), gpu = str(p.gpu, 64);
  if (app === null || cpu === null || gpu === null) return null;
  if (!/^[0-9][0-9a-z.\-]*$/i.test(app)) return null;
  const os = Number.isInteger(p.os) && p.os >= 0 && p.os < 1e6 ? p.os : null;
  const ram = Number.isInteger(p.ram) && p.ram >= 0 && p.ram < 4096 ? p.ram : null;
  if (os === null || ram === null) return null;
  const after = metric(p.after);
  const before = p.before === undefined ? {} : metric(p.before);
  if (!after || !before || !Object.keys(after).length) return null;
  const game = p.game === undefined || p.game === "" ? "" : str(p.game, 40);
  if (game === null || (game && !/^[\w.\- ()]+\.exe$/i.test(game))) return null;
  const removed = Array.isArray(p.removed) ? p.removed.filter((i) => /^[a-z0-9_:.\-]{1,48}$/.test(i)).slice(0, 20) : [];
  return {
    kind: p.kind, app, cpu, gpu, os, ram, game, before, after,
    mode: str(p.mode, 16) || "", pct: num(p.pct), margin: num(p.margin),
    sig: typeof p.sig === "boolean" ? p.sig : null,
    measures: Number.isInteger(p.measures) && p.measures >= 0 && p.measures < 1000 ? p.measures : 0,
    kept: Number.isInteger(p.kept) && p.kept >= 0 && p.kept < 1000 ? p.kept : 0, removed,
  };
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const f1 = (x) => (x === null || x === undefined ? "—" : (Math.round(x * 10) / 10).toString());

function message(r) {
  const lines = [`📊 <b>OptimaX ${esc(r.app)}</b> · ${KINDS[r.kind]}${r.mode ? ` (${esc(r.mode)})` : ""}`];
  lines.push(`🖥 ${esc(r.cpu || "?")} · ${esc(r.gpu || "?")} · ${r.ram} ГБ · Windows ${r.os || "?"}`);
  if (r.game) lines.push(`🎮 ${esc(r.game)}`);
  const key = "score" in r.after ? "score" : "avg";
  const unit = key === "score" ? "балів" : "FPS";
  const b = r.before[key], a = r.after[key];
  let res = b !== undefined ? `${f1(b)} → <b>${f1(a)}</b> ${unit}` : `<b>${f1(a)}</b> ${unit}`;
  if (r.pct !== null) res += ` (${r.pct > 0 ? "+" : ""}${f1(r.pct)}%)`;
  lines.push(res);
  if (r.before.low1 !== undefined && r.after.low1 !== undefined) {
    lines.push(`1% low: ${f1(r.before.low1)} → ${f1(r.after.low1)}`);
  }
  const extra = [];
  if (r.margin !== null) extra.push(`похибка ±${f1(r.margin)}%`);
  if (r.sig !== null) extra.push(r.sig ? "✅ значущий" : "≈ в межах похибки");
  if (r.measures) extra.push(`замірів ${r.measures}`);
  if (r.kind === "smart") extra.push(`змін лишилось ${r.kept}`);
  if (extra.length) lines.push(extra.join(" · "));
  if (r.removed.length) lines.push(`🗑 прибрано як шкідливі: ${r.removed.map(esc).join(", ")}`);
  return lines.join("\n");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== "POST" || url.pathname !== "/v1/result") return new Response(null, { status: 404 });
    const len = Number(request.headers.get("content-length") || 0);
    if (!len || len > MAX_BYTES) return new Response(null, { status: 413 });
    const ip = request.headers.get("cf-connecting-ip") || "?";
    if (limited(ip, Date.now())) return new Response(null, { status: 429 });
    let p;
    try {
      const raw = await request.text();
      if (raw.length > MAX_BYTES) return new Response(null, { status: 413 });
      p = JSON.parse(raw);
    } catch {
      return new Response(null, { status: 400 });
    }
    const r = validate(p);
    if (!r) return new Response(null, { status: 422 });
    const tg = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.CHAT_ID, text: message(r), parse_mode: "HTML",
                             disable_web_page_preview: true }),
    });
    return new Response(null, { status: tg.ok ? 204 : 502 });
  },
};
