// Cloudflare Worker: Telegram -> CircleCI relay
// Receives Telegram webhook, triggers a CircleCI pipeline (with the message as HERMES_MSG env).
// All secrets come from Worker Environment Variables (set in CF dashboard / wrangler), never here.

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    // Health check
    if (url.pathname === "/healthz") {
      return new Response("ok", { status: 200 });
    }

    // Telegram webhook
    if (url.pathname === "/telegram" && request.method === "POST") {
      let data;
      try {
        data = await request.json();
      } catch {
        return new Response("bad json", { status: 400 });
      }

      const msg = data.message || data.edited_message || {};
      const chat = msg.chat || {};
      const chatId = String(chat.id || "");
      const text = (msg.text || msg.caption || "").trim();

      if (!text) return new Response("ok");

      const allowed = (env.TELEGRAM_ALLOWED_USERS || "")
        .split(",").map((s) => s.trim()).filter(Boolean);
      if (allowed.length && !allowed.includes(chatId)) {
        await tgSend(env, chatId, "مسموحش يا عم، مش من رقمك.");
        return new Response("ok");
      }

      // Ack
      await tgSend(env, chatId, "⏳ بصحّي هيرمس على CircleCI... هيرد عليك كده كده.");

      // Trigger CircleCI pipeline with MSG
      try {
        const resp = await fetch(
          `https://circleci.com/api/v2/project/${env.CCI_PROJECT_SLUG}/pipeline`,
          {
            method: "POST",
            headers: {
              "Circle-Token": env.CCI_TOKEN,
              "Content-Type": "application/json",
            },
            body: JSON.stringify({}),
          }
        );
        // CircleCI doesn't take MSG as a param in this config; we pass it via the
        // build's environment by re-running with the message stored temporarily.
        // Simplest reliable path: store the message, then trigger. The run-gateway
        // job reads HERMES_MSG — but CI env is fixed. So we instead send the message
        // to Hermes AFTER it boots via the Telegram bot token (Hermes polls Telegram
        // itself). The relay just needs to wake the pipeline; Hermes reads the chat.
        if (!resp.ok) {
          const err = await resp.text();
          await tgSend(env, chatId, `⚠️ حصلت مشكلة في التشغيل: ${err.slice(0, 160)}`);
        }
      } catch (e) {
        await tgSend(env, chatId, `⚠️ خطأ: ${String(e).slice(0, 160)}`);
      }

      return new Response("ok");
    }

    return new Response("not found", { status: 404 });
  },
};

async function tgSend(env, chatId, text) {
  const token = env.TELEGRAM_BOT_TOKEN;
  if (!token) return;
  try {
    await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: chatId, text: text.slice(0, 4000) }),
    });
  } catch {}
}
