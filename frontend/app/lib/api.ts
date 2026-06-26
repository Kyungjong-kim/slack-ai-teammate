const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type VerifyResult = {
  ok: boolean;
  detail?: string | null;
  error?: string | null;
};

async function post(path: string, body: unknown): Promise<VerifyResult> {
  try {
    const r = await fetch(`${BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) return { ok: false, error: `요청 실패 (${r.status})` };
    return (await r.json()) as VerifyResult;
  } catch {
    return { ok: false, error: "백엔드 연결 실패" };
  }
}

export function verifySlack(botToken: string, appToken: string) {
  return post("/verify/slack", { bot_token: botToken, app_token: appToken });
}

export function verifyLlm(baseUrl: string, apiKey: string, model: string) {
  return post("/verify/llm", { base_url: baseUrl, api_key: apiKey, model });
}

export function verifyGithub(org: string, token: string) {
  return post("/verify/github", { org, token });
}

export type BotPayload = {
  bot_token: string;
  app_token: string;
  base_url: string;
  api_key: string;
  model: string;
  org: string;
  gh_token: string;
  system_prompt: string;
};

export type BotStatus = {
  status: string;
  configured?: boolean;
  logs?: string[];
  error?: string;
};

async function botCall(path: string, init: RequestInit): Promise<BotStatus> {
  try {
    const r = await fetch(`${BASE}${path}`, init);
    if (!r.ok) return { status: "error", error: `요청 실패 (${r.status})` };
    return (await r.json()) as BotStatus;
  } catch {
    return { status: "error", error: "백엔드 연결 실패" };
  }
}

export function createBot(payload: BotPayload) {
  return botCall("/bot", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getBotStatus() {
  return botCall("/bot", { method: "GET" });
}

export function stopBot() {
  return botCall("/bot/stop", { method: "POST" });
}
