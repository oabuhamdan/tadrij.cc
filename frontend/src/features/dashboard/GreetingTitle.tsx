/** The page heading: time-of-day word, first name and what comes next (spec "S02 Dashboard"). */
import { useTranslation } from "react-i18next";
import { useNow, useTimeZone } from "../../clock";
import { useLocalized } from "../../i18n/localized";
import { greetingWord, hourInZone } from "./greetingWord";
import styles from "./DashboardPage.module.css";
import type { DashboardData } from "./useDashboard";

interface GreetingTitleProps {
  displayName: string;
  focus: DashboardData["focus"];
}

export function GreetingTitle({ displayName, focus }: GreetingTitleProps) {
  const { t } = useTranslation();
  const word = greetingWord(hourInZone(useNow(), useTimeZone()));
  const name = displayName.trim().split(/\s+/)[0] ?? "";
  const pathTitle = useLocalized(focus?.path.title ?? { ar: "", en: "" });
  const nextTitle = useLocalized(focus?.next?.title ?? { ar: "", en: "" });
  const greeting = t(`dashboard:greeting.${word}`, { name });
  let tail: string;
  if (!focus) tail = t("dashboard:greeting.noPath");
  else if (!focus.next)
    tail = t("dashboard:greeting.finished", {
      path: pathTitle,
      depth: t(`design-system:depth.${focus.effective_target}`),
    });
  else tail = t("dashboard:greeting.next", { topic: nextTitle });
  return (
    <h1 className={styles.title} dir="auto">
      {greeting}, {tail}
    </h1>
  );
}
