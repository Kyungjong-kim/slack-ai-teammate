"use client";

import { useState } from "react";
import { Button, Input, Text } from "ui-kit";
import { verifyLlm } from "@/app/lib/api";

type Props = {
  baseUrl: string;
  apiKey: string;
  model: string;
  onChange: (next: { baseUrl?: string; apiKey?: string; model?: string }) => void;
  verified: boolean;
  onVerified: (ok: boolean) => void;
};

export function LlmEndpoint({ baseUrl, apiKey, model, onChange, verified, onVerified }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<string | null>(null);

  const canVerify = baseUrl.trim() !== "" && model.trim() !== "" && !loading;

  const handleVerify = async () => {
    setLoading(true);
    setError(null);
    setDetail(null);
    const res = await verifyLlm(baseUrl.trim(), apiKey.trim(), model.trim());
    setLoading(false);
    if (res.ok) {
      setDetail(res.detail ?? "검증 성공");
      onVerified(true);
    } else {
      setError(res.error ?? "검증 실패");
      onVerified(false);
    }
  };

  const update = (next: { baseUrl?: string; apiKey?: string; model?: string }) => {
    if (verified) onVerified(false);
    setDetail(null);
    setError(null);
    onChange(next);
  };

  return (
    <div className="flex flex-col gap-group-lg">
      <Input
        label="Base URL"
        placeholder="https://your-llm-endpoint/v1"
        value={baseUrl}
        helperText="OpenAI 호환 엔드포인트 (vLLM/Ollama/사설 게이트웨이 등)"
        onChange={(e) => update({ baseUrl: e.target.value })}
      />
      <Input
        label="API Key"
        placeholder="sk-..."
        type="password"
        value={apiKey}
        onChange={(e) => update({ apiKey: e.target.value })}
      />
      <Input
        label="Model ID"
        placeholder="모델 식별자"
        value={model}
        onChange={(e) => update({ model: e.target.value })}
      />

      <div className="flex items-center gap-group-md">
        <Button variant="secondary" disabled={!canVerify} loading={loading} onClick={handleVerify}>
          엔드포인트 검증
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
