/** The selected topic: its title in both languages (autosaved when valid), "Comes after", and delete. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { DEPTHS, Field } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { DeleteTopicButton } from "./DeleteTopicButton";
import { NodeTile } from "./NodeTile";
import { SaveStatus } from "./SaveStatus";
import styles from "./TopicHeader.module.css";
import { topicErrorKey } from "./topicErrors";
import {
  canBeFirst,
  hasTitleErrors,
  parentOptions,
  parentSlugOf,
  trimmedTitle,
  validateTitle,
  type EditorNode,
  type TitleDraft,
} from "./topicRules";
import { useAutosave } from "./useAutosave";
import { useUpdateTopic } from "./useTopicWrites";

interface TopicHeaderProps {
  slug: string;
  topic: EditorNode;
  nodes: readonly EditorNode[];
  onDeleted: () => void;
}

/** Everything about one topic that the owner edits; render it with `key={topic.slug}` so its drafts reset per topic. */
export function TopicHeader({ slug, topic, nodes, onDeleted }: TopicHeaderProps) {
  const { t } = useTranslation("path-editor");
  const { t: common } = useTranslation();
  const { lang } = useLanguage();
  const update = useUpdateTopic(slug, topic.slug);
  const [title, setTitle] = useState<TitleDraft>(topic.title);
  const [touched, setTouched] = useState({ ar: false, en: false });
  const { state, schedule } = useAutosave<TitleDraft>(async (value) => {
    await update.mutateAsync({ title: value });
  });
  const errors = validateTitle(title);
  const shown = (field: "ar" | "en") => {
    const code = touched[field] ? errors[field] : undefined;
    return code ? t(`topic.titleErrors.${code}`) : undefined;
  };

  function edit(next: TitleDraft, field: "ar" | "en"): void {
    setTitle(next);
    setTouched({ ...touched, [field]: true });
    schedule(trimmedTitle(next), !hasTitleErrors(validateTitle(next)));
  }

  const options = parentOptions(nodes, topic);
  const first = canBeFirst(nodes, topic);

  return (
    <div className={styles.header}>
      <div className={styles.top}>
        <NodeTile node={topic} selected />
        <div className={styles.name}>
          <span className={styles.eyebrow}>{t("topic.selected")}</span>
          <h3 className={styles.heading}>{topic.title[lang]}</h3>
        </div>
        <Field
          as="select"
          label={t("topic.comesAfter")}
          value={parentSlugOf(topic) ?? ""}
          disabled={update.isPending}
          onChange={(event) => {
            update.mutate({ comes_after: event.target.value || null });
          }}
        >
          {first ? <option value="">{t("topic.noneFirst")}</option> : null}
          {options.map((node) => (
            <option key={node.slug} value={node.slug}>
              {node.title[lang]}
            </option>
          ))}
        </Field>
        {topic.kind === "topic" ? (
          <Field
            as="select"
            label={t("topic.appearsFrom")}
            hint={t("topic.appearsFromHint")}
            value={String(topic.from_depth)}
            disabled={update.isPending}
            onChange={(event) => {
              update.mutate({ from_depth: Number(event.target.value) });
            }}
          >
            {DEPTHS.map((depth, index) => (
              <option key={depth} value={index + 1}>
                {common(`design-system:depth.${depth}`)}
              </option>
            ))}
          </Field>
        ) : null}
      </div>
      <div className={styles.titles}>
        <Field
          label={t("topic.titleAr")}
          value={title.ar}
          dir="rtl"
          maxLength={200}
          autoComplete="off"
          error={shown("ar")}
          onChange={(event) => { edit({ ...title, ar: event.target.value }, "ar"); }}
          onBlur={() => { setTouched({ ...touched, ar: true }); }}
        />
        <Field
          label={t("topic.titleEn")}
          value={title.en}
          dir="ltr"
          maxLength={200}
          autoComplete="off"
          error={shown("en")}
          onChange={(event) => { edit({ ...title, en: event.target.value }, "en"); }}
          onBlur={() => { setTouched({ ...touched, en: true }); }}
        />
      </div>
      <div className={styles.footer}>
        <SaveStatus state={state} />
        <DeleteTopicButton slug={slug} topicSlug={topic.slug} title={topic.title[lang]} onDeleted={onDeleted} />
      </div>
      {update.isError ? (
        <p role="alert" className={styles.error}>
          {t(topicErrorKey(update.error))}
        </p>
      ) : null}
    </div>
  );
}
