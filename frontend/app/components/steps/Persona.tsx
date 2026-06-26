"use client";

import { Textarea } from "ui-kit";

type Props = {
  systemPrompt: string;
  onChange: (value: string) => void;
};

export function Persona({ systemPrompt, onChange }: Props) {
  return (
    <div className="flex flex-col gap-group-lg">
      <Textarea
        label="시스템 프롬프트 (선택)"
        placeholder="예: 너는 우리 팀의 코드 리뷰를 돕는 친절한 AI 동료다…"
        helperText="봇의 역할·말투를 정의합니다. 비워두면 기본 프롬프트가 적용됩니다."
        rows={6}
        value={systemPrompt}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}
