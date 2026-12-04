/** Under the map at a depth: says how to move a topic there, and offers "Reset to base position" when the selected topic has its own place at this depth (depth-maps). */
import { useTranslation } from "react-i18next";
import { Button } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./DepthPlacementBar.module.css";
import { hasOverride, type MapDepth } from "./depthPlacement";
import type { EditorNode } from "./topicRules";
import { useResetPosition } from "./useTopicWrites";

interface DepthPlacementBarProps {
  slug: string;
  depth: MapDepth;
  selected: EditorNode;
  /** True when a position write failed. */
  failed: boolean;
}

export function DepthPlacementBar({ slug, depth, selected, failed }: DepthPlacementBarProps) {
  const { t } = useTranslation("path-editor");
  const { lang } = useLanguage();
  const reset = useResetPosition(slug);
  if (depth === 0) return null;
  const own = hasOverride(selected, depth);
  const hiddenHere = selected.from_depth > depth;
  return (
    <div className={styles.bar}>
      <p className={styles.hint}>{t("depthMap.hint")}</p>
      {hiddenHere ? <p className={styles.note}>{t("depthMap.hiddenHere", { title: selected.title[lang] })}</p> : null}
      {own ? (
        <Button
          variant="secondary"
          size="sm"
          disabled={reset.isPending}
          onClick={() => {
            reset.mutate({ topic: selected.slug, depth });
          }}
        >
          {t("depthMap.reset", { title: selected.title[lang] })}
        </Button>
      ) : null}
      {failed || reset.isError ? (
        <p role="alert" className={styles.error}>
          {t("depthMap.error")}
        </p>
      ) : null}
    </div>
  );
}
