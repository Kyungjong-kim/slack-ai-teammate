"use client";

import { useState } from "react";
import { Button, Text } from "ui-kit";

const MANIFEST = `display_information:
  name: <앱이름>
  description: <앱 설명>
features:
  bot_user:
    display_name: <봇 표시이름>
    always_online: true
oauth_config:
  scopes:
    bot:
      - app_mentions:read
      - chat:write
      - channels:history
      - groups:history
settings:
  event_subscriptions:
    bot_events:
      - app_mention
  socket_mode_enabled: true
  org_deploy_enabled: false`;

export function SlackAppGuide() {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    await navigator.clipboard.writeText(MANIFEST);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="flex flex-col gap-group-lg">
      <ol className="flex flex-col gap-group-sm">
        <Text as="li" variant="typography-body-sm-base">
          <span className="font-bold text-[var(--color-text-brand-default)]">1</span>{"  "}
          아래 manifest 복사 후 <code>{"<앱이름>"}</code> 등 꺾쇠 값을 원하는 이름으로 교체
        </Text>
        <Text as="li" variant="typography-body-sm-base">
          <span className="font-bold text-[var(--color-text-brand-default)]">2</span>{"  "}
          api.slack.com/apps → Create New App → From an app manifest
        </Text>
        <Text as="li" variant="typography-body-sm-base">
          <span className="font-bold text-[var(--color-text-brand-default)]">3</span>{"  "}
          테스트 워크스페이스 선택 → manifest 붙여넣기 → Create
        </Text>
      </ol>

      <pre className="overflow-auto rounded-md border border-[var(--color-border-default)] bg-[var(--color-bg-secondary)] p-inline-md typography-code">
        {MANIFEST}
      </pre>

      <div className="flex gap-group-sm">
        <Button variant="secondary" onClick={copy}>
          {copied ? "복사됨 ✓" : "manifest 복사"}
        </Button>
        <Button
          variant="ghost"
          onClick={() =>
            window.open("https://api.slack.com/apps", "_blank", "noreferrer")
          }
        >
          api.slack.com/apps 열기 ↗
        </Button>
      </div>
    </div>
  );
}
