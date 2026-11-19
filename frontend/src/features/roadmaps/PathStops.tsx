/** The toggle and the ordered steps of a live path; alternatives after a fork share a step and read "A or B". Open state is local to the card. */
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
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
  const listId = useId();
  if (steps.length === 0) return null;
  const join = new Intl.ListFormat(lang, { type: "disjunction" });

  return (
    <>
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen(!open)}
      >
        {t(open ? "roadmaps:hideStops" : "roadmaps:showStops")}
      </button>
      <ol id={listId} className={styles.list} hidden={!open} aria-label={t("roadmaps:stopsList", { title: pathTitle })}>
        {steps.map((step) => (
          <li key={step.topics.map((topic) => topic.slug).join("+")} className={styles.chip} dir="auto">
            {join.format(step.topics.map((topic) => topic.short_title[lang]))}
          </li>
        ))}
      </ol>
    </>
  );
}
