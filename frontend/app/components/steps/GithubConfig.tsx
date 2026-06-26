"use client";

import { useState } from "react";
import { Button, Input, Text } from "ui-kit";
import { verifyGithub } from "@/app/lib/api";

type Props = {
  org: string;
  token: string;
  onChange: (next: { org?: string; token?: string }) => void;
  verified: boolean;
  onVerified: (ok: boolean) => void;
};

export function GithubConfig({ org, token, onChange, verified, onVerified }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<string | null>(null);

  const canVerify = org.trim() !== "" && token.trim() !== "" && !loading;

  const handleVerify = async () => {
    setLoading(true);
    setError(null);
    setDetail(null);
    const res = await verifyGithub(org.trim(), token.trim());
    setLoading(false);
    if (res.ok) {
      setDetail(res.detail ?? "검증 성공");
      onVerified(true);
    } else {
      setError(res.error ?? "검증 실패");
      onVerified(false);
    }
  };

  const update = (next: { org?: string; token?: string }) => {
    if (verified) onVerified(false);
    setDetail(null);
    setError(null);
    onChange(next);
  };

  return (
    <div className="flex flex-col gap-group-lg">
      <Input
        label="GitHub Org"
        placeholder="your-org"
        value={org}
        helperText="봇이 검색할 대상 GitHub organization"
        onChange={(e) => update({ org: e.target.value })}
      />
      <Input
        label="Personal Access Token"
        placeholder="ghp-... / github_pat_..."
        type="password"
        value={token}
        helperText="read-only fine-grained PAT 권장"
        onChange={(e) => update({ token: e.target.value })}
      />

      <div className="flex items-center gap-group-md">
        <Button variant="secondary" disabled={!canVerify} loading={loading} onClick={handleVerify}>
          GitHub 검증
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
