"use client";

import { useEffect, useState } from "react";
import { Button, Text } from "ui-kit";
import { GithubConfig } from "@/app/components/steps/GithubConfig";
import { LlmEndpoint } from "@/app/components/steps/LlmEndpoint";
import { Persona } from "@/app/components/steps/Persona";
import { ReviewCreate } from "@/app/components/steps/ReviewCreate";
import { SlackAppGuide } from "@/app/components/steps/SlackAppGuide";
import { SlackTokens } from "@/app/components/steps/SlackTokens";
import { StepRail, type StepMeta } from "@/app/components/StepRail";
import { createBot, getBotStatus, stopBot } from "@/app/lib/api";

const STEPS: StepMeta[] = [
  {
    title: "Slack 앱 생성",
    hint: "manifest로 앱을 만들어요",
    subtitle: "manifest로 Slack 앱을 만들고 워크스페이스에 설치하세요.",
  },
  {
    title: "Slack 토큰",
    hint: "앱·봇 토큰 검증",
    subtitle: "생성한 앱에서 발급한 두 토큰을 입력하고 연결을 검증하세요.",
  },
  {
    title: "LLM 엔드포인트",
    hint: "봇의 두뇌 연결",
    subtitle: "OpenAI 호환 LLM 엔드포인트를 연결하고 응답을 확인하세요.",
  },
  {
    title: "GitHub",
    hint: "검색할 org 연결",
    subtitle: "봇이 코드·이슈를 검색할 GitHub org와 토큰을 연결하세요.",
  },
  {
    title: "페르소나",
    hint: "봇의 말투 설정",
    subtitle: "봇의 역할과 말투를 정의합니다. 비워두면 기본값이 적용됩니다.",
  },
  {
    title: "리뷰·생성",
    hint: "확인하고 봇 생성",
    subtitle: "설정을 확인하고 봇을 생성하면 워커가 기동됩니다.",
  },
];

export default function Home() {
  const [activeStep, setActiveStep] = useState(0);
  const [appToken, setAppToken] = useState("");
  const [botToken, setBotToken] = useState("");
  const [slackVerified, setSlackVerified] = useState(false);
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [llmVerified, setLlmVerified] = useState(false);
  const [org, setOrg] = useState("");
  const [ghToken, setGhToken] = useState("");
  const [githubVerified, setGithubVerified] = useState(false);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [created, setCreated] = useState(false);
  const [botStatus, setBotStatus] = useState<string | null>(null);
  const [botLogs, setBotLogs] = useState<string[]>([]);

  const isLast = activeStep === STEPS.length - 1;
  const gates: Record<number, boolean> = {
    1: !slackVerified,
    2: !llmVerified,
    3: !githubVerified,
  };
  const isNextDisabled = gates[activeStep] ?? false;

  useEffect(() => {
    if (!created) return;
    const tick = async () => {
      const s = await getBotStatus();
      setBotStatus(s.status);
      setBotLogs(s.logs ?? []);
    };
    tick();
    const id = setInterval(tick, 2000);
    return () => clearInterval(id);
  }, [created]);

  const handleCreate = async () => {
    const res = await createBot({
      bot_token: botToken.trim(),
      app_token: appToken.trim(),
      base_url: baseUrl.trim(),
      api_key: apiKey.trim(),
      model: model.trim(),
      org: org.trim(),
      gh_token: ghToken.trim(),
      system_prompt: systemPrompt.trim(),
    });
    setCreated(true);
    setBotStatus(res.status);
  };

  const handleStop = async () => {
    const res = await stopBot();
    setBotStatus(res.status);
  };

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <StepRail steps={STEPS} activeStep={activeStep} onSelect={setActiveStep} />

      <main className="flex flex-1 items-start justify-center p-stack-xl">
        <div className="flex w-full max-w-xl flex-col gap-group-xl">
          <header className="flex flex-col gap-group-sm">
            <Text
              variant="typography-label-sm-bold"
              style={{ color: "var(--color-text-brand-default)", letterSpacing: "0.08em" }}
            >
              STEP {activeStep + 1} / {STEPS.length}
            </Text>
            <Text as="h1" variant="typography-headline-lg">
              {STEPS[activeStep].title}
            </Text>
            <Text variant="typography-body-md-base" style={{ color: "var(--color-text-secondary)" }}>
              {STEPS[activeStep].subtitle}
            </Text>
          </header>

          <div className="flex flex-col gap-group-lg">
            {activeStep === 0 && <SlackAppGuide />}
            {activeStep === 1 && (
              <SlackTokens
                appToken={appToken}
                botToken={botToken}
                verified={slackVerified}
                onChange={({ appToken: a, botToken: b }) => {
                  if (a !== undefined) setAppToken(a);
                  if (b !== undefined) setBotToken(b);
                }}
                onVerified={(ok) => setSlackVerified(ok)}
              />
            )}
            {activeStep === 2 && (
              <LlmEndpoint
                baseUrl={baseUrl}
                apiKey={apiKey}
                model={model}
                verified={llmVerified}
                onChange={({ baseUrl: u, apiKey: k, model: m }) => {
                  if (u !== undefined) setBaseUrl(u);
                  if (k !== undefined) setApiKey(k);
                  if (m !== undefined) setModel(m);
                }}
                onVerified={(ok) => setLlmVerified(ok)}
              />
            )}
            {activeStep === 3 && (
              <GithubConfig
                org={org}
                token={ghToken}
                verified={githubVerified}
                onChange={({ org: o, token: t }) => {
                  if (o !== undefined) setOrg(o);
                  if (t !== undefined) setGhToken(t);
                }}
                onVerified={(ok) => setGithubVerified(ok)}
              />
            )}
            {activeStep === 4 && (
              <Persona systemPrompt={systemPrompt} onChange={setSystemPrompt} />
            )}
            {activeStep === 5 && (
              <ReviewCreate
                model={model}
                baseUrl={baseUrl}
                org={org}
                hasPersona={systemPrompt.trim() !== ""}
                created={created}
                status={botStatus}
                logs={botLogs}
                onStop={handleStop}
                onRecreate={handleCreate}
              />
            )}
          </div>

          <footer className="flex items-center justify-between border-t border-[var(--color-border-default)] pt-stack-md">
            <Button
              variant="ghost"
              disabled={activeStep === 0}
              onClick={() => setActiveStep((s) => Math.max(s - 1, 0))}
            >
              이전
            </Button>
            {isLast ? (
              <Button onClick={handleCreate}>{created ? "재기동" : "봇 생성"}</Button>
            ) : (
              <Button
                disabled={isNextDisabled}
                onClick={() => setActiveStep((s) => Math.min(s + 1, STEPS.length - 1))}
              >
                다음
              </Button>
            )}
          </footer>
        </div>
      </main>
    </div>
  );
}
