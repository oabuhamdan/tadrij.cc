/** The button and dialog listing the ordered steps of a live path; alternatives after a fork share a step and read "A or B". Open state is local to the card. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Modal } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./PathStops.module.css";
import type { PathCardData } from "./usePathCards";

interface PathStopsProps {
  steps: PathCardData["steps"];
  pathTitle: string;
}

export function PathStops({ steps, pathTitle }: PathStopsProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const [open, setOpen] = useState(false);
  if (steps.length === 0) return null;
  const join = new Intl.ListFormat(lang, { type: "disjunction" });

  return (
    <>
      <button type="button" className={styles.toggle} aria-haspopup="dialog" onClick={() => setOpen(true)}>
        {t("roadmaps:showStops")}
      </button>
      <Modal open={open} onClose={() => setOpen(false)} title={pathTitle}>
        {/* Focusable so the scrolling list can be read with the arrow keys. */}
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
        <ol className={styles.list} tabIndex={0} aria-label={t("roadmaps:stopsList", { title: pathTitle })}>
          {steps.map((step) => (
            <li key={step.topics.map((topic) => topic.slug).join("+")} className={styles.chip} dir="auto">
              {join.format(step.topics.map((topic) => topic.short_title[lang]))}
            </li>
          ))}
        </ol>
      </Modal>
    </>
  );
}
