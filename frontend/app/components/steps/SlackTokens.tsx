"use client";

import { useState } from "react";
import { Button, Input, Text } from "ui-kit";
import { verifySlack } from "@/app/lib/api";

type Props = {
  appToken: string;
  botToken: string;
  onChange: (next: { appToken?: string; botToken?: string }) => void;
  verified: boolean;
  onVerified: (ok: boolean, detail?: string) => void;
};

export function SlackTokens({ appToken, botToken, onChange, verified, onVerified }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<string | null>(null);

  const canVerify = appToken.trim() !== "" && botToken.trim() !== "" && !loading;

  const handleVerify = async () => {
    setLoading(true);
    setError(null);
    setDetail(null);
    const res = await verifySlack(botToken.trim(), appToken.trim());
    setLoading(false);
    if (res.ok) {
      setDetail(res.detail ?? "검증 성공");
      onVerified(true, res.detail ?? undefined);
    } else {
      setError(res.error ?? "검증 실패");
      onVerified(false);
    }
  };

  // 입력이 바뀌면 기존 검증 무효화
  const update = (next: { appToken?: string; botToken?: string }) => {
    if (verified) onVerified(false);
    setDetail(null);
    setError(null);
    onChange(next);
  };

  return (
    <div className="flex flex-col gap-group-lg">
      <Input
        label="App-Level Token (xapp-…)"
        placeholder="xapp-..."
        type="password"
        value={appToken}
        helperText="Basic Information → App-Level Tokens (scope: connections:write)"
        onChange={(e) => update({ appToken: e.target.value })}
      />
      <Input
        label="Bot User OAuth Token (xoxb-…)"
        placeholder="xoxb-..."
        type="password"
        value={botToken}
        helperText="Install App → Install to Workspace 후 발급"
        onChange={(e) => update({ botToken: e.target.value })}
      />

      <div className="flex items-center gap-group-md">
        <Button variant="secondary" disabled={!canVerify} loading={loading} onClick={handleVerify}>
          연결 검증
        </Button>
        {verified && detail && (
          <Text variant="typography-body-sm-medium" className="text-[var(--color-text-success-default)]">
            ✓ {detail}
          </Text>
        )}
        {error && (
          <Text variant="typography-body-sm-medium" className="text-[var(--color-text-danger-default)]">
            ✕ {error}
          </Text>
        )}
      </div>
    </div>
  );
}
