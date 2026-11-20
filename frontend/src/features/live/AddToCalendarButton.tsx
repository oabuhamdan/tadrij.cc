/** "Add to calendar": downloads the session's `.ics` and then reads "Added" for the rest of the visit (client state only). */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AddToCalendarButton.module.css";
import { calendarFileUrl } from "./calendarUrl";

interface AddToCalendarButtonProps {
  slug: string;
  /** "onInk" for the dark hero, "outline" elsewhere. */
  tone?: "outline" | "onInk";
}

export function AddToCalendarButton({
  slug,
  tone = "outline",
}: AddToCalendarButtonProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const [added, setAdded] = useState(false);
  const download = () => {
    window.location.assign(calendarFileUrl(slug, lang));
    setAdded(true);
  };
  return (
    <button
      type="button"
      aria-pressed={added}
      className={`${styles.button} ${tone === "onInk" ? styles.onInk : ""}`}
      onClick={download}
    >
      {added ? t("live:added") : t("live:addToCalendar")}
    </button>
  );
}
