"use client";

import { Button, Text } from "ui-kit";

type Props = {
  model: string;
  baseUrl: string;
  org: string;
  hasPersona: boolean;
  created: boolean;
  status: string | null;
  logs: string[];
  onStop: () => void;
  onRecreate: () => void;
};

const STATUS_COLOR: Record<string, string> = {
  running: "var(--color-text-success-default)",
  spawning: "var(--color-text-warning-default)",
  crashed: "var(--color-text-danger-default)",
  error: "var(--color-text-danger-default)",
  stopped: "var(--color-text-tertiary)",
};

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-group-md">
      <Text variant="typography-body-sm-medium" className="text-[var(--color-text-secondary)]">
        {label}
      </Text>
      <Text variant="typography-body-sm-medium">{value}</Text>
    </div>
  );
}

export function ReviewCreate({
  model,
  baseUrl,
  org,
  hasPersona,
  created,
  status,
  logs,
  onStop,
  onRecreate,
}: Props) {
  return (
    <div className="flex flex-col gap-group-lg">
      <div className="flex flex-col gap-group-sm rounded-md border border-[var(--color-border-default)] p-inline-md">
        <Row label="Slack" value="검증됨 ✓" />
        <Row label="LLM" value={`${model} @ ${baseUrl}`} />
        <Row label="GitHub org" value={org} />
        <Row label="페르소나" value={hasPersona ? "커스텀" : "기본"} />
      </div>

      {!created && (
        <Text variant="typography-body-sm-base" className="text-[var(--color-text-tertiary)]">
          아래 “봇 생성”을 누르면 설정이 저장되고 워커가 기동됩니다.
        </Text>
      )}

      {created && status && (
        <div className="flex flex-col gap-group-md">
          <div className="flex items-center gap-group-md">
            <Text variant="typography-body-md-bold" style={{ color: STATUS_COLOR[status] ?? "inherit" }}>
              상태: {status}
            </Text>
            <Button variant="secondary" size="sm" onClick={onStop}>
              중지
            </Button>
            <Button variant="ghost" size="sm" onClick={onRecreate}>
              재기동
            </Button>
          </div>
          {logs.length > 0 && (
            <pre className="max-h-48 overflow-auto rounded-md border border-[var(--color-border-default)] bg-[var(--color-bg-secondary)] p-inline-md typography-code">
              {logs.join("\n")}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
