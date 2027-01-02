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

// 7.9 (аудит 2): спільний ліміт — лише для перевірених записів: інакше 400 порожніх запитів із різних адрес на годину
// закривали дорогу всім справжнім
function full(now) {
  total = total.filter((t) => t > now - 3600_000);
  if (total.length >= PER_ISOLATE_HOUR) return true;
  total.push(now);
  return false;
}

function limited(ip, now) {
  const hour = now - 3600_000;
  const mine = (hits.get(ip) || []).filter((t) => t > hour);
  if (mine.length >= PER_IP_HOUR) return true;
  mine.push(now);
  hits.set(ip, mine);
  // 7.8 (аудит): не clear() усіх — інакше 5000 різних адрес обнуляли ліміт кожному; прибираємо найстаріші записи
  if (hits.size > 5000) {
    let drop = hits.size - 4000;
    for (const k of hits.keys()) { if (drop-- <= 0) break; hits.delete(k); }
  }
  return false;
}

const str = (v, n) => (typeof v === "string" && v.length <= n ? v : null);
// 7.8 (аудит): IPv6 — за мережею /64 (у кожного клієнта їх мільйони адрес /128). Скорочений запис («2001:db8::1»)
// спершу розгортаємо до 8 груп — інакше частина адреси вузла потрапляла в ключ і кожен вузол мав свій ліміт
function ipKey(ip) {
  if (!ip.includes(":")) return ip;
  const [head, tail] = ip.split("::");
  const a = head ? head.split(":") : [];
  const b = tail === undefined ? [] : (tail ? tail.split(":") : []);
  const groups = tail === undefined ? a : [...a, ...Array(Math.max(0, 8 - a.length - b.length)).fill("0"), ...b];
  return groups.slice(0, 4).map((g) => (parseInt(g, 16) || 0).toString(16)).join(":") + "::/64";
}
// назви процесора й відеокарти — лише ті символи, які лишає telemetry._NAME_RE, без «:» і «/» (посилання)
const NAME_OK = /^[\p{L}\p{N}_ .,()+\-@®™]*$/u;
const APP_OK = /^\d+(\.\d+){0,3}(-[a-z]+(\.\d+)?)?$/i;  // 7.9: «1.evil.com» Telegram зробив би посиланням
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
  // 7.8 (аудит): Object.hasOwn — «toString» / «__proto__» проходили перевірку «in» через прототип
  if (!p || typeof p !== "object" || p.v !== 1 || typeof p.kind !== "string" || !Object.hasOwn(KINDS, p.kind)) {
    return null;
  }
  const app = str(p.app, 16), cpu = str(p.cpu, 64), gpu = str(p.gpu, 64);
  if (app === null || cpu === null || gpu === null || !NAME_OK.test(cpu) || !NAME_OK.test(gpu)) return null;
  if (!APP_OK.test(app)) return null;
  const os = Number.isInteger(p.os) && p.os >= 0 && p.os < 1e6 ? p.os : null;
  const ram = Number.isInteger(p.ram) && p.ram >= 0 && p.ram < 4096 ? p.ram : null;
  if (os === null || ram === null) return null;
  const after = metric(p.after);
  const before = p.before === undefined ? {} : metric(p.before);
  if (!after || !before || !Object.keys(after).length) return null;
  const game = p.game === undefined || p.game === "" ? "" : str(p.game, 40);
  if (game === null || (game && !/^[\w.\- ()]+\.exe$/i.test(game))) return null;
  // аудит: лише рядок (масив чи об'єкт раніше проходили перевірку як "" і потрапляли в повідомлення цілими); цифри —
  // для режиму GPU-тесту («1080p», «4k»)
  const m = str(p.mode, 16);
  const mode = m !== null && /^[a-z0-9_]{0,16}$/i.test(m) ? m : "";
  const removed = Array.isArray(p.removed) ? p.removed.filter((i) => /^[a-z0-9_:.\-]{1,48}$/.test(i)).slice(0, 20) : [];
  return {
    kind: p.kind, app, cpu, gpu, os, ram, game, before, after,
    mode, pct: num(p.pct), margin: num(p.margin),
    // 7.10: похибка 1% low і контрольний замір після відкату
    mlow: num(p.mlow), chk: metric(p.chk) || {},
    chkres: typeof p.chkres === "string" && Object.hasOwn(CHECKS, p.chkres) ? p.chkres : null,
    sig: typeof p.sig === "boolean" ? p.sig : null,
    measures: Number.isInteger(p.measures) && p.measures >= 0 && p.measures < 1000 ? p.measures : 0,
    // 7.9: висновок тесту й автоматичний відкат (старі версії їх не надсилають — тоді null / 0)
    res: typeof p.res === "string" && Object.hasOwn(RESULTS, p.res) ? p.res : null,
    reverted: Number.isInteger(p.reverted) && p.reverted >= 0 && p.reverted < 1000 ? p.reverted : 0,
    kept: Number.isInteger(p.kept) && p.kept >= 0 && p.kept < 1000 ? p.kept : 0, removed,
    laptop: typeof p.laptop === "boolean" ? p.laptop : null, ac: typeof p.ac === "boolean" ? p.ac : null,
  };
}

// 7.9: «Неправильно визначило?» — миша чи клавіатура, яку OptimaX розпізнала не так: що це насправді й як її бачить Windows
const TYPES = { mouse: "миша", keyboard: "клавіатура", both: "набір (миша + клавіатура)" };
const LABEL_OK = /^[\p{L}\p{N}_ .,+\-()/®™·]{0,60}$/u;

function validateDevice(p) {
  if (!p || typeof p !== "object" || p.v !== 1 || p.kind !== "device") return null;
  const app = str(p.app, 16);
  if (app === null || !APP_OK.test(app)) return null;
  if (typeof p.id !== "string" || !/^[0-9a-f]{4}:[0-9a-f]{4}$/.test(p.id)) return null;
  if (typeof p.is !== "string" || !Object.hasOwn(TYPES, p.is)) return null;
  const was = typeof p.was === "string" && Object.hasOwn(TYPES, p.was) ? p.was : null;
  const label = {};
  for (const k of ["brand", "name", "was_brand", "usb"]) {
    if (typeof p[k] !== "string" || !LABEL_OK.test(p[k])) return null;
    label[k] = p[k];
  }
  const caps = Array.isArray(p.caps) ? p.caps.filter((c) => typeof c === "string" &&
    /^-?\d{1,3}:[0-9a-f]{4}:[0-9a-f]{4}:\d{1,5}\/\d{1,5}\/\d{1,5}$/.test(c)).slice(0, 16) : [];
  const raw = typeof p.raw === "string" && /^[0-9A-Za-z\-]{1,8}:[0-9a-f]{2,64}$/.test(p.raw) ? p.raw : "";
  return { app, id: p.id, is: p.is, was, caps, raw, bus: p.bus === "bt" ? "Bluetooth" : "USB", ...label };
}

function deviceMessage(r) {
  const lines = [`🖱 <b>OptimaX ${esc(r.app)}</b> · пристрій <code>${r.id}</code> · ${r.bus}`];
  lines.push(`Насправді: <b>${TYPES[r.is]}</b> <code>${esc(r.brand || "?")} ${esc(r.name || "")}</code>`);
  lines.push(`OptimaX: ${r.was ? TYPES[r.was] : "?"} <code>${esc(r.was_brand || "?")}</code>` +
    (r.usb ? ` · назва <code>${esc(r.usb)}</code>` : ""));
  if (r.raw) lines.push(`Байти: <code>${esc(r.raw)}</code>`);
  if (r.caps.length) lines.push(`<code>${r.caps.join("\n")}</code>`);
  return lines.join("\n");
}

const RESULTS = {
  better: "✅ краще", same: "≈ без змін", fixed: "🔧 шкідливі прибрано", unexplained: "❌ гірше",
  worse: "❌ гірше", mismatch: "❔ заміри несумісні (генерація кадрів)", unstable: "〰 нестабільно",
  blind: "❔ тест не бачить різниці",
};

const CHECKS = { back: "FPS повернувся", low: "FPS не повернувся — винні не відкочені зміни", unclear: "заміри надто різні" };

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const f1 = (x) => (x === null || x === undefined ? "—" : (Math.round(x * 10) / 10).toString());

function message(r) {
  const lines = [`📊 <b>OptimaX ${esc(r.app)}</b> · ${KINDS[r.kind]}${r.mode ? ` (${esc(r.mode)})` : ""}`];
  // у <code> Telegram не робить посилань із тексту на кшталт «site.example»
  lines.push(`🖥 <code>${esc(r.cpu || "?")}</code> · <code>${esc(r.gpu || "?")}</code> · ` +
    `${r.ram} ГБ · Windows ${r.os || "?"}`);
  if (r.laptop) lines.push(`💻 Ноутбук${r.ac === null ? "" : r.ac ? " · від мережі" : " · 🔋 від батареї"}`);
  if (r.game) lines.push(`🎮 <code>${esc(r.game)}</code>`);  // аудит: у <code> — без посилань із «evil.co.exe»
  const key = "score" in r.after ? "score" : "avg";
  const cpu = r.kind === "smart" && r.mode.endsWith("_cpu");  // 7.10: кадри процесорного тесту — не FPS у грі
  const unit = key === "score" ? "балів" : cpu ? "кадрів/с (процесорний тест)" : "FPS";
  const b = r.before[key], a = r.after[key];
  let res = b !== undefined ? `${f1(b)} → <b>${f1(a)}</b> ${unit}` : `<b>${f1(a)}</b> ${unit}`;
  if (r.pct !== null) res += ` (${r.pct > 0 ? "+" : ""}${f1(r.pct)}%)`;
  lines.push(res);
  if (r.before.low1 !== undefined && r.after.low1 !== undefined) {
    lines.push(`1% low: ${f1(r.before.low1)} → ${f1(r.after.low1)}` +
      (r.mlow === null ? "" : ` (похибка ±${f1(r.mlow)}%)`));
  }
  const extra = [];
  if (r.margin !== null) extra.push(`похибка ±${f1(r.margin)}%`);
  if (r.res) extra.push(RESULTS[r.res]);
  else if (r.sig !== null) extra.push(r.sig ? "✅ значущий" : "≈ в межах похибки");
  if (r.measures) extra.push(`замірів ${r.measures}`);
  if (r.reverted) extra.push(`↩ відкочено ${r.reverted}`);
  if (r.kind === "smart") extra.push(`змін лишилось ${r.kept}`);
  if (extra.length) lines.push(extra.join(" · "));
  if (r.chkres && r.chk.avg !== undefined) {
    lines.push(`🔁 після відкату: <b>${f1(r.chk.avg)}</b> FPS · ${CHECKS[r.chkres]}`);
  }
  if (r.removed.length) {
    lines.push(`🗑 прибрано як шкідливі: ${r.removed.map((x) => `<code>${esc(x)}</code>`).join(", ")}`);
  }
  return lines.join("\n");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== "POST" || url.pathname !== "/v1/result") return new Response(null, { status: 404 });
    const len = Number(request.headers.get("content-length") || 0);
    if (!len || len > MAX_BYTES) return new Response(null, { status: 413 });
    const ip = request.headers.get("cf-connecting-ip") || "?";
    if (limited(ipKey(ip), Date.now())) return new Response(null, { status: 429 });
    let p;
    try {
      const raw = await request.text();
      if (raw.length > MAX_BYTES) return new Response(null, { status: 413 });
      p = JSON.parse(raw);
    } catch {
      return new Response(null, { status: 400 });
    }
    const device = p && p.kind === "device";
    const r = device ? validateDevice(p) : validate(p);
    if (!r) return new Response(null, { status: 422 });
    if (full(Date.now())) return new Response(null, { status: 429 });
    const tg = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.CHAT_ID, text: device ? deviceMessage(r) : message(r), parse_mode: "HTML",
                             disable_web_page_preview: true }),
    });
    if (tg.ok) return new Response(null, { status: 204 });
    // 7.8 (аудит): чому Telegram відмовив (401 — токен, 400 chat not found — CHAT_ID, 403 — бота заблоковано) — лише в
    // журнал Worker'а (Cloudflare → Workers → Logs), а не будь-кому у відповіді: стан бота й «byte offset» помилки
    // розбору HTML підказували б, що змінити в запиті
    let why = String(tg.status);
    try {
      const j = await tg.json();
      why = `${j.error_code || tg.status} ${j.description || ""}`;
    } catch {}
    console.error("telegram:", why.slice(0, 200));
    return new Response(null, { status: 502 });
  },
};
