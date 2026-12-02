/**
 * The consent banner (ADR 0013): no design exists for it, so it is built from design-system
 * buttons and tokens. A labelled, non-modal region at the top of the page, in the flow so it never
 * covers content on a phone. Accept and Decline have the same look. Not rendered while analytics is
 * off; shown until a choice is made and again when "Cookie settings" reopens it (focus moves to it).
 */
import { useEffect, useId, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Button } from "../../design-system";
import { useSiteQuery } from "../seo/useBrand";
import styles from "./ConsentBanner.module.css";
import { consent } from "./consent";
import { isMeasurementId } from "./tag";
import { useConsent } from "./useConsent";

const PRIVACY_PATH = "/privacy";

export function ConsentBanner() {
  const { t } = useTranslation("analytics");
  const id = useSiteQuery().data?.ga_measurement_id ?? "";
  const { choice, reopened } = useConsent();
  const titleId = useId();
  const regionRef = useRef<HTMLElement>(null);
  const visible = isMeasurementId(id) && (choice === null || reopened);

  useEffect(() => {
    if (visible && reopened) regionRef.current?.focus();
  }, [visible, reopened]);

  if (!visible) return null;
  return (
    <section ref={regionRef} tabIndex={-1} aria-labelledby={titleId} className={styles.banner}>
      <div className={styles.text}>
        <p id={titleId} className={styles.title}>
          {t("title")}
        </p>
        <p className={styles.body}>
          {t("body")} <Link to={PRIVACY_PATH}>{t("privacy")}</Link>
        </p>
      </div>
      <div className={styles.actions}>
        <Button variant="secondary" size="md" onClick={() => { consent.choose("granted"); }}>
          {t("accept")}
        </Button>
        <Button variant="secondary" size="md" onClick={() => { consent.choose("denied"); }}>
          {t("decline")}
        </Button>
      </div>
    </section>
  );
}
