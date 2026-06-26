"use client";

import { Text } from "ui-kit";

export type StepMeta = { title: string; hint: string; subtitle: string };

type Props = {
  steps: StepMeta[];
  activeStep: number;
  onSelect: (index: number) => void;
};

export function StepRail({ steps, activeStep, onSelect }: Props) {
  return (
    <aside
      className="flex flex-col gap-group-xl border-b border-[var(--color-border-default)] bg-[var(--color-bg-secondary)] p-stack-xl md:w-2/5 md:max-w-xs md:min-h-screen md:border-r md:border-b-0"
    >
      <div className="flex flex-col gap-group-xs">
        <Text variant="typography-body-lg-bold">🤖 Slack Agent Builder</Text>
        <Text variant="typography-body-sm-base" style={{ color: "var(--color-text-secondary)" }}>
          단계별로 값을 입력하면 Slack 봇이 라이브로 기동됩니다.
        </Text>
      </div>

      <ol className="flex flex-col gap-group-md">
        {steps.map((step, i) => {
          const done = i < activeStep;
          const current = i === activeStep;
          const clickable = i <= activeStep;
          return (
            <li key={step.title}>
              <button
                type="button"
                disabled={!clickable}
                onClick={() => clickable && onSelect(i)}
                className="flex w-full items-start gap-group-md rounded-md p-inline-sm text-left transition-colors disabled:cursor-default enabled:hover:bg-[var(--color-bg-tertiary)]"
              >
                <span
                  aria-hidden
                  className="flex h-size-control-xs w-size-control-xs shrink-0 items-center justify-center rounded-full typography-label-sm-bold"
                  style={{
                    background: done ? "var(--color-bg-brand-default)" : "transparent",
                    color: done
                      ? "var(--color-neutral-900)"
                      : current
                        ? "var(--color-text-brand-default)"
                        : "var(--color-text-tertiary)",
                    border: done
                      ? "none"
                      : current
                        ? "2px solid var(--color-border-brand-default)"
                        : "2px solid var(--color-border-default)",
                  }}
                >
                  {done ? "✓" : i + 1}
                </span>
                <span className="flex flex-col gap-group-xxs pt-[2px]">
                  <Text
                    variant={current ? "typography-body-sm-bold" : "typography-body-sm-medium"}
                    style={{
                      color: current || done
                        ? "var(--color-text-primary)"
                        : "var(--color-text-tertiary)",
                    }}
                  >
                    {step.title}
                  </Text>
                  {current && (
                    <Text variant="typography-label-xs" style={{ color: "var(--color-text-secondary)" }}>
                      {step.hint}
                    </Text>
                  )}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </aside>
  );
}
