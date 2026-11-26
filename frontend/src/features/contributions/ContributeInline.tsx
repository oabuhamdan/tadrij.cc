/**
 * The contribute button of the topic panel and the inline form it opens, then the "sent" message
 * (design `RoadmapMap`, block "من المجتمع"). Goes into `CommunityBlock`'s `action` slot for a
 * signed-in student; the caller keys it by topic and level so a new one starts closed. The sent suggestion is in review, so the public list does not change.
 */
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, type Depth } from "../../design-system";
import { ContributeForm } from "./ContributeForm";
import { SuggestionSent } from "./SuggestionSent";
import { depthNumber } from "./useCommunity";

interface ContributeInlineProps {
  pathSlug: string;
  topicSlug: string;
  /** Already localized. */
  topicTitle: string;
  depth: Depth;
  ownerName: string | null;
}

type Step = "closed" | "open" | "sent";

export function ContributeInline({
  pathSlug,
  topicSlug,
  topicTitle,
  depth,
  ownerName,
}: ContributeInlineProps) {
  const { t } = useTranslation();
  const [step, setStep] = useState<Step>("closed");
  const wrap = useRef<HTMLDivElement>(null);
  const cancelled = useRef(false);

  useEffect(() => {
    if (step === "open")
      wrap.current?.querySelector<HTMLElement>("select, input")?.focus();
    if (step === "closed" && cancelled.current) {
      cancelled.current = false;
      wrap.current?.querySelector<HTMLElement>("button")?.focus();
    }
  }, [step]);

  if (step === "sent") return <SuggestionSent />;
  if (step === "closed") {
    return (
      <div ref={wrap}>
        <Button
          variant="contribute"
          size="md"
          onClick={() => {
            setStep("open");
          }}
        >
          {t("contributions:form.open")}
        </Button>
      </div>
    );
  }
  return (
    <div ref={wrap}>
      <ContributeForm
        pathSlug={pathSlug}
        topicSlug={topicSlug}
        depth={depthNumber(depth)}
        heading={t("contributions:form.heading", {
          topic: topicTitle,
          level: t(`design-system:depth.${depth}`),
        })}
        ownerName={ownerName}
        onSent={() => {
          setStep("sent");
        }}
        onCancel={() => {
          cancelled.current = true;
          setStep("closed");
        }}
      />
    </div>
  );
}
