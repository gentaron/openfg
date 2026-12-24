// 合言葉を知っている人だけに見せる。合言葉は Netlify の環境変数 SITE_KEY に置く
const COOKIE = "pass";

async function digest(text) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

const PRIVATE = { "x-robots-tag": "noindex, nofollow", "referrer-policy": "no-referrer", "cache-control": "private, no-store" };

const page = (wrong) => `<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>合言葉を入力</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#ffe100;color:#1b2a6b;font:700 1.1rem system-ui,sans-serif}
form{display:grid;gap:.8rem;width:min(20rem,86vw)}input,button{font:inherit;padding:.7rem;border:3px solid #1b2a6b;border-radius:4px;background:#fff;color:inherit}
button{background:#1b2a6b;color:#fff;cursor:pointer}p{margin:0;color:#b80020}</style>
<form method="post" action="/"><label for="k">合言葉</label><input id="k" name="key" type="password" autocomplete="current-password" required autofocus>
${wrong ? "<p>合言葉が違います。もう一度入力してください。</p>" : ""}<button>開く</button></form></html>`;

export default async (request, context) => {
  const key = Netlify.env.get("SITE_KEY");
  if (!key) return new Response("SITE_KEY が設定されていません", { status: 503, headers: PRIVATE });
  const pass = await digest("free-catalog:" + key);
  const url = new URL(request.url);
  let given = url.searchParams.get("key");
  if (request.method === "POST") {
    try { given = String((await request.formData()).get("key") ?? ""); } catch { given = ""; }
  }
  if (given !== null) {
    if ((await digest("free-catalog:" + given)) !== pass) {
      return new Response(page(true), { status: 401, headers: { ...PRIVATE, "content-type": "text/html; charset=utf-8" } });
    }
    return new Response(null, { status: 303, headers: { ...PRIVATE, location: "/",
      "set-cookie": `${COOKIE}=${pass}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax` } });
  }
  if (context.cookies.get(COOKIE) !== pass) {
    return new Response(page(false), { status: 401, headers: { ...PRIVATE, "content-type": "text/html; charset=utf-8" } });
  }
  const response = await context.next();
  const headers = new Headers(response.headers);
  for (const [name, value] of Object.entries(PRIVATE)) headers.set(name, value);
  headers.set("content-security-policy", "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; frame-ancestors 'none'; base-uri 'none'");
  return new Response(response.body, { status: response.status, headers });
};

export const config = { path: "/*" };
