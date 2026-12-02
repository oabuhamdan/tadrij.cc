/**
 * Spec feature 3 `progress-card`: the learner's switch for a public progress card, on My roadmap.
 * Says plainly what becomes public (first name, path, level) before the card is turned on, shows
 * the link with Copy and the Share menu once it is on, and says the old link stops working at once
 * when it is turned off. With no completed level the switch is disabled with a hint.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized, type Localized } from "../../i18n/localized";
import { ShareMenu } from "../share/ShareMenu";
import { canonicalShareAddress } from "../share/shareUrls";
import { useCopy } from "../share/useCopy";
import styles from "./ShareProgressPanel.module.css";
import { useShareState, useShareToggle } from "./useProgressShare";

interface ShareProgressPanelProps {
  slug: string;
  title: Localized;
}

/** Renders nothing while loading or when the state cannot be read: sharing is optional, never a blocker. */
export function ShareProgressPanel({ slug, title }: ShareProgressPanelProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const pathTitle = useLocalized(title);
  const query = useShareState(slug);
  const toggle = useShareToggle(slug);
  const [stopped, setStopped] = useState(false);

  if (query.isPending) return null;
  if (query.isError) {
    return (
      <section className={styles.panel} aria-labelledby="share-progress-title">
        <h2 id="share-progress-title" className={styles.title}>{t("progress-card:panel.title")}</h2>
        <p role="alert" className={styles.note}>{t("progress-card:panel.loadFailed")}</p>
        <div>
          <Button size="sm" variant="secondary" onClick={() => void query.refetch()}>{t("design-system:retry")}</Button>
        </div>
      </section>
    );
  }

  const state = query.data;
  const needsLevel = toggle.refused && !state.enabled;
  const address = state.url ? canonicalShareAddress(new URL(state.url).origin, new URL(state.url).pathname, lang) : null;

  return (
    <section className={styles.panel} aria-labelledby="share-progress-title">
      <div className={styles.head}>
        <h2 id="share-progress-title" className={styles.title}>{t("progress-card:panel.title")}</h2>
        <button
          type="button"
          role="switch"
          aria-checked={state.enabled}
          aria-label={t("progress-card:panel.switch")}
          aria-describedby={needsLevel ? "share-progress-note share-progress-hint" : "share-progress-note"}
          disabled={needsLevel || toggle.pending}
          className={styles.switch}
          onClick={() => {
            if (state.enabled) {
              setStopped(true);
              toggle.disable();
            } else {
              setStopped(false);
              toggle.enable();
            }
          }}
        >
          <span className={styles.knob} aria-hidden="true" />
        </button>
      </div>
      <p id="share-progress-note" className={styles.note}>
        {t("progress-card:panel.public")}
      </p>
      {needsLevel ? (
        <p id="share-progress-hint" role="status" className={styles.hint}>
          {t("progress-card:panel.needsLevel")}
        </p>
      ) : null}
      {state.enabled && address ? (
        <div className={styles.link}>
          <CopyLink address={address} />
          <ShareMenu address={address} text={t("progress-card:share.text", { path: pathTitle })} subject={pathTitle} />
        </div>
      ) : null}
      <p role="status" className={stopped && !state.enabled ? styles.note : "visually-hidden"}>
        {stopped && !state.enabled ? t("progress-card:panel.stopped") : ""}
      </p>
    </section>
  );
}

/** The card's address as selectable text with a Copy button that confirms in a polite status. */
function CopyLink({ address }: { address: string }) {
  const { t } = useTranslation();
  const { state, copy } = useCopy();
  return (
    <>
      <code dir="ltr" className={styles.address}>{address}</code>
      <Button size="md" variant="secondary" onClick={() => void copy(address)}>
        {t("progress-card:panel.copy")}
      </Button>
      <span role="status" className={state === "idle" ? "visually-hidden" : styles.copied}>
        {state === "copied" ? t("progress-card:panel.copied") : state === "blocked" ? t("progress-card:panel.blocked") : ""}
      </span>
    </>
  );
}
