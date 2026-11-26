/**
 * The suggestion form in a modal with topic and level selects fed by `useTargets`, for screens
 * outside a topic panel (My contributions, the path's contributions page). Levels above the
 * topic's `available_levels` are not offered.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  DEPTHS,
  Field,
  LoadingState,
  ErrorState,
  Modal,
} from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import { ContributeForm } from "./ContributeForm";
import { SuggestionSent } from "./SuggestionSent";
import styles from "./ContributeForm.module.css";
import { useTargets } from "./useTargets";

interface ContributeDialogProps {
  open: boolean;
  onClose: () => void;
  /** Start on this path's topic, when the opener knows it. */
  initialPath?: string;
}

export function ContributeDialog({
  open,
  onClose,
  initialPath,
}: ContributeDialogProps) {
  const { t } = useTranslation("contributions");
  const targets = useTargets(open);
  return (
    <Modal open={open} onClose={onClose} title={t("dialog.title")}>
      {targets.isPending ? (
        <LoadingState label={t("dialog.loading")} />
      ) : targets.isError ? (
        <ErrorState
          title={t("dialog.error")}
          onRetry={() => void targets.refetch()}
        />
      ) : (
        <DialogForm
          targets={targets.data}
          initialPath={initialPath}
          onClose={onClose}
        />
      )}
    </Modal>
  );
}

type Targets = NonNullable<ReturnType<typeof useTargets>["data"]>;

function DialogForm({
  targets,
  initialPath,
  onClose,
}: {
  targets: Targets;
  initialPath?: string;
  onClose: () => void;
}) {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  const [pathSlug, setPathSlug] = useState(
    initialPath ?? targets[0]?.slug ?? "",
  );
  const path =
    targets.find((candidate) => candidate.slug === pathSlug) ?? targets[0];
  const [topicSlug, setTopicSlug] = useState("");
  const topic =
    path?.topics.find((candidate) => candidate.slug === topicSlug) ??
    path?.topics[0];
  const [chosenDepth, setDepth] = useState(1);
  const levels = topic?.available_levels ?? [];
  const depth = levels.includes(chosenDepth) ? chosenDepth : (levels[0] ?? 1);
  const [sent, setSent] = useState(false);
  const levelLabel = (level: number) =>
    t(`design-system:depth.${DEPTHS[level - 1] ?? "essentials"}`);
  const topicTitle = useLocalized(topic?.title ?? { ar: "", en: "" });

  if (sent) return <SuggestionSent />;
  if (!path || !topic) return <p>{t("dialog.empty")}</p>;
  const picker = (
    <div className={styles.picker}>
      <Field
        as="select"
        name="path"
        label={t("dialog.path")}
        value={path.slug}
        onChange={(event) => setPathSlug(event.target.value)}
      >
        {targets.map((option) => (
          <option key={option.slug} value={option.slug}>
            {option.title[lang]}
          </option>
        ))}
      </Field>
      <Field
        as="select"
        name="topic"
        label={t("dialog.topic")}
        value={topic.slug}
        onChange={(event) => setTopicSlug(event.target.value)}
      >
        {path.topics.map((option) => (
          <option key={option.slug} value={option.slug}>
            {option.title[lang]}
          </option>
        ))}
      </Field>
      <Field
        as="select"
        name="level"
        label={t("dialog.level")}
        value={String(depth)}
        onChange={(event) => setDepth(Number(event.target.value))}
      >
        {levels.map((level) => (
          <option key={level} value={level}>
            {levelLabel(level)}
          </option>
        ))}
      </Field>
    </div>
  );
  return (
    <ContributeForm
      pathSlug={path.slug}
      topicSlug={topic.slug}
      depth={depth}
      heading={t("form.heading", {
        topic: topicTitle,
        level: levelLabel(depth),
      })}
      ownerName={null}
      picker={picker}
      onSent={() => setSent(true)}
      onCancel={onClose}
    />
  );
}
