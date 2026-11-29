/** One resource of a level in the editor: a row (icon, kind, title, duration, detail ring) that opens into the form and the student preview. The draft lives here so the row and the ring follow what is typed. */
import { useEffect, useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { KindIcon } from "../roadmap-map/ResourceCard";
import { DetailRing } from "./DetailRing";
import type { Depth } from "./levelRules";
import styles from "./ResourceEditorCard.module.css";
import { ResourceForm } from "./ResourceForm";
import { ResourcePreview } from "./ResourcePreview";
import { draftDetailCount, draftOf, emptyDraft, type ResourceEdit } from "./resourceRules";

interface ResourceEditorCardProps {
  slug: string;
  topic: string;
  depth: Depth;
  /** The stored resource, or null for a new one not saved yet. */
  stored: ResourceEdit | null;
  open: boolean;
  /** A card just added: its title takes focus. */
  focusTitle: boolean;
  onToggle: () => void;
  onCreated: (resource: ResourceEdit) => void;
  onDiscard: () => void;
}

export function ResourceEditorCard({ slug, topic, depth, stored, open, focusTitle, onToggle, onCreated, onDiscard }: ResourceEditorCardProps) {
  const { t } = useTranslation("path-editor");
  const { lang } = useLanguage();
  const [draft, setDraft] = useState(() => (stored ? draftOf(stored) : emptyDraft()));
  const prefix = useId();
  const panelId = `${prefix}-panel`;
  const titleId = `${prefix}-title-ar`;

  useEffect(() => {
    if (focusTitle) document.getElementById(titleId)?.focus();
  }, [focusTitle, titleId]);

  const title = draft.title[lang] || draft.title.ar || draft.title.en || t("resource.untitled");
  return (
    <li className={`${styles.card} ${open ? styles.open : ""}`}>
      <button type="button" className={styles.row} aria-expanded={open} aria-controls={panelId} onClick={onToggle}>
        <KindIcon kind={draft.kind} />
        <span className={styles.text}>
          <span className={styles.kind}>{t(`resource.kind.${draft.kind}`)}</span>
          <strong className={styles.title} dir="auto">{title}</strong>
        </span>
        {draft.meta[lang] ? <span className={styles.meta} dir="auto">{draft.meta[lang]}</span> : null}
        {stored ? null : <span className={styles.unsaved}>{t("resource.unsaved")}</span>}
        <DetailRing count={draftDetailCount(draft)} />
        <span className={styles.chevron} aria-hidden="true">{open ? "▴" : "▾"}</span>
      </button>
      <div id={panelId} hidden={!open} className={styles.panel}>
        {open ? (
          <>
            <ResourceForm
              slug={slug}
              topic={topic}
              depth={depth}
              stored={stored}
              draft={draft}
              idPrefix={prefix}
              onChange={setDraft}
              onCreated={onCreated}
              onDiscard={onDiscard}
            />
            <ResourcePreview draft={draft} />
          </>
        ) : null}
      </div>
    </li>
  );
}
