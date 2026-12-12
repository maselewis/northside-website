// Live Santa tracker API (Vercel Function).
//   GET    /api/santa  -> public: Santa's latest position, recent trail and status note
//   POST   /api/santa  -> driver only (x-santa-pin header): send a position update and/or note
//   DELETE /api/santa  -> driver only: end the run and clear the location
//
// Storage: Upstash Redis via its REST API (add "Upstash for Redis" from the Vercel Marketplace to
// the "northside" project; it sets KV_REST_API_URL + KV_REST_API_TOKEN).
// Driver PIN: set SANTA_PIN in the northside project's environment variables.

const POS_TTL = 10 * 60;        // position disappears 10 min after the last update (phone died, forgot to end)
const TRAIL_TTL = 12 * 60 * 60; // trail lasts the evening
const TRAIL_MAX = 600;          // ~1.5 hours of points at one per 10 s

const ALLOWED = [/^https:\/\/(www\.)?northsideenginecompany\.org$/, /^https:\/\/[a-z0-9-]+\.vercel\.app$/, /^http:\/\/localhost(:\d+)?$/];

function cors(req) {
  const o = req.headers.get("origin") || "";
  const h = { "Content-Type": "application/json", "Vary": "Origin" };
  if (ALLOWED.some((r) => r.test(o))) {
    h["Access-Control-Allow-Origin"] = o;
    h["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS";
    h["Access-Control-Allow-Headers"] = "Content-Type, x-santa-pin";
  }
  return h;
}

async function redis(commands) {
  const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
  const token = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token) throw new Error("Redis is not configured");
  const r = await fetch(`${url}/pipeline`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(commands),
    cache: "no-store",
  });
  if (!r.ok) throw new Error(`Redis ${r.status}`);
  return (await r.json()).map((x) => x.result);
}

function pinOk(req) {
  const want = process.env.SANTA_PIN || "";
  const got = req.headers.get("x-santa-pin") || "";
  if (!want || got.length !== want.length) return false;
  let d = 0;
  for (let i = 0; i < want.length; i++) d |= want.charCodeAt(i) ^ got.charCodeAt(i);
  return d === 0;
}

const json = (req, body, status = 200, extra = {}) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors(req), ...extra } });
const num = (v, lo, hi) => (typeof v === "number" && isFinite(v) && v >= lo && v <= hi ? v : null);

export function OPTIONS(req) {
  return new Response(null, { status: 204, headers: cors(req) });
}

export async function GET(req) {
  try {
    const [pos, trail, note] = await redis([["GET", "santa:pos"], ["LRANGE", "santa:trail", 0, -1], ["GET", "santa:note"]]);
    const p = pos ? JSON.parse(pos) : null;
    return json(req, {
      live: !!p && !p.paused,
      paused: !!p && !!p.paused,
      pos: p && !p.paused ? p : null,
      trail: p && !p.paused ? (trail || []).map((s) => JSON.parse(s)) : [],
      note: p ? note || "" : "",
      now: Date.now(),
    }, 200, { "Cache-Control": "public, s-maxage=3, stale-while-revalidate=5" });
  } catch (e) {
    return json(req, { live: false, error: "unavailable" }, 503);
  }
}

export async function POST(req) {
  if (!pinOk(req)) return json(req, { error: "Wrong PIN" }, 401);
  let b;
  try { b = await req.json(); } catch { return json(req, { error: "Bad JSON" }, 400); }
  if (b.check === true) return json(req, { ok: true });
  const cmds = [];
  if (b.paused === true) {
    cmds.push(["SET", "santa:pos", JSON.stringify({ paused: true, ts: Date.now() }), "EX", POS_TTL]);
  } else {
    const lat = num(b.lat, -90, 90), lng = num(b.lng, -180, 180);
    if (lat === null || lng === null) return json(req, { error: "Missing lat/lng" }, 400);
    const p = { lat, lng, heading: num(b.heading, 0, 360), speed: num(b.speed, 0, 100), acc: num(b.acc, 0, 100000), ts: Date.now() };
    cmds.push(["SET", "santa:pos", JSON.stringify(p), "EX", POS_TTL]);
    cmds.push(["RPUSH", "santa:trail", JSON.stringify([+lat.toFixed(5), +lng.toFixed(5)])]);
    cmds.push(["LTRIM", "santa:trail", -TRAIL_MAX, -1], ["EXPIRE", "santa:trail", TRAIL_TTL]);
  }
  if (typeof b.note === "string") {
    const note = b.note.replace(/[<>]/g, "").trim().slice(0, 120);
    cmds.push(note ? ["SET", "santa:note", note, "EX", TRAIL_TTL] : ["DEL", "santa:note"]);
  }
  try { await redis(cmds); } catch { return json(req, { error: "Storage unavailable" }, 503); }
  return json(req, { ok: true });
}

export async function DELETE(req) {
  if (!pinOk(req)) return json(req, { error: "Wrong PIN" }, 401);
  try { await redis([["DEL", "santa:pos", "santa:trail", "santa:note"]]); } catch { return json(req, { error: "Storage unavailable" }, 503); }
  return json(req, { ok: true });
}
