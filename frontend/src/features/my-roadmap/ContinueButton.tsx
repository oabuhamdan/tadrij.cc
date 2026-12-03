/** "Continue: <topic>": names the next topic (its page at the level to read) or the fork to choose at (its panel); "finished" note when nothing is left up to the target. */
import { useTranslation } from "react-i18next";
import { Button, DEPTHS, type Depth } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import type { MapNodeData } from "../roadmap-map/mapTypes";
import styles from "./ContinueButton.module.css";
import type { ProgressData } from "./types";

interface ContinueButtonProps {
  next: NonNullable<ProgressData["next"]> | null;
  nodes: readonly MapNodeData[];
  target: Depth;
  onOpen: (slug: string, depth: Depth | null) => void;
  /** Raises the saved target to the next depth (offered when the path is finished at this one). */
  onRaiseTarget: (depth: Depth) => void;
}

function NextTopic({
  next,
  node,
  onOpen,
}: {
  next: NonNullable<ContinueButtonProps["next"]>;
  node: MapNodeData | undefined;
  onOpen: ContinueButtonProps["onOpen"];
}) {
  const { t } = useTranslation();
  const title = useLocalized(node?.title ?? { ar: "", en: "" });
  const label =
    next.depth === null
      ? t("my-roadmap:continue.fork")
      : t("my-roadmap:continue.label", { topic: title });
  return (
    <Button
      variant="primary"
      size="lg"
      arrow
      onClick={() => {
        onOpen(next.slug, next.depth);
      }}
    >
      {label}
    </Button>
  );
}

export function ContinueButton({
  next,
  nodes,
  target,
  onOpen,
  onRaiseTarget,
}: ContinueButtonProps) {
  const { t } = useTranslation();
  if (next) {
    const node = nodes.find((item) => item.slug === next.slug);
    return <NextTopic next={next} node={node} onOpen={onOpen} />;
  }
  const deeper = DEPTHS[DEPTHS.indexOf(target) + 1];
  return (
    <div className={styles.finished} role="status">
      <span>
        {t("my-roadmap:continue.finished", {
          depth: t(`design-system:depth.${target}`),
        })}
      </span>
      {deeper ? (
        <Button
          variant="secondary"
          size="md"
          onClick={() => {
            onRaiseTarget(deeper);
          }}
        >
          {t("my-roadmap:continue.deeper", {
            depth: t(`design-system:depth.${deeper}`),
          })}
        </Button>
      ) : null}
    </div>
  );
}
