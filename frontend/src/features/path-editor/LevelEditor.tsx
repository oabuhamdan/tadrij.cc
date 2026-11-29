/** O03 levels of the selected topic: three tabs with state chips (`?level=`), the offer switch and the level's form. A level switched on stays unsaved until its summary and hours are valid. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { DEPTHS, ErrorState, LoadingState } from "../../design-system";
import { LevelForm } from "./LevelForm";
import styles from "./LevelEditor.module.css";
import { parseDepth, mayOffer, type Depth } from "./levelRules";
import { LEVEL_PANEL_ID, LevelTabs, levelTabId } from "./LevelTabs";
import { OfferSwitch } from "./OfferSwitch";
import { ResourceList } from "./ResourceList";
import { TurnOffLevel } from "./TurnOffLevel";
import { useTopicEditor } from "./useTopicEditor";

interface LevelEditorProps {
  slug: string;
  topic: string;
}

/** Render with `key={topic}` so the unsaved switches reset per topic. */
export function LevelEditor({ slug, topic }: LevelEditorProps) {
  const { t } = useTranslation("path-editor");
  const [params, setParams] = useSearchParams();
  const editor = useTopicEditor(slug, topic);
  const [starting, setStarting] = useState<ReadonlySet<Depth>>(new Set());
  const [orderBlocked, setOrderBlocked] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const depth = parseDepth(params.get("level"));

  if (editor.isPending) return <LoadingState label={t("level.loading")} />;
  if (editor.isError) {
    return <ErrorState title={t("level.error.title")} body={t("level.error.body")} onRetry={() => void editor.refetch()} />;
  }
  const levels = editor.data.levels;
  const level = levels.find((item) => item.depth === depth);
  if (editor.data.kind !== "topic" || !level) return null;
  const offered = level.offered || starting.has(depth);
  const name = t(`design-system:depth.${DEPTHS[depth - 1] ?? "essentials"}`);

  function selectDepth(next: Depth): void {
    const copy = new URLSearchParams(params);
    copy.set("level", String(next));
    setParams(copy, { replace: true });
    setOrderBlocked(false);
  }

  function toggle(): void {
    if (!level) return;
    if (offered) {
      if (level.offered) setConfirming(true);
      else setStarting(new Set([...starting].filter((item) => item !== depth)));
      return;
    }
    if (!mayOffer(levels, depth)) {
      setOrderBlocked(true);
      return;
    }
    setOrderBlocked(false);
    setStarting(new Set(starting).add(depth));
  }

  return (
    <section className={styles.levels} aria-labelledby="level-heading">
      <h3 id="level-heading" className={styles.heading}>{t("level.title")}</h3>
      <LevelTabs levels={levels} selected={depth} onSelect={selectDepth} />
      <div role="tabpanel" id={LEVEL_PANEL_ID} aria-labelledby={levelTabId(depth)} className={styles.panel}>
        <OfferSwitch offered={offered} onToggle={toggle} />
        {orderBlocked ? (
          <p role="alert" className={styles.error}>
            {t("level.errors.level_order")}
          </p>
        ) : null}
        {offered ? <LevelForm key={`${topic}-${depth}`} slug={slug} topic={topic} level={level} /> : null}
        {level.offered ? (
          <ResourceList key={`${topic}-${depth}-resources`} slug={slug} topic={topic} depth={depth} resources={level.resources} />
        ) : null}
      </div>
      <TurnOffLevel
        slug={slug}
        topic={topic}
        level={level}
        name={name}
        open={confirming}
        onClose={() => { setConfirming(false); }}
      />
    </section>
  );
}
