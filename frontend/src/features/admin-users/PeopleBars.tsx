/** the "Who is on {{brand}}" block (A01): the four kinds of people as proportional bars with their counts. */
import { useTranslation } from "react-i18next";
import styles from "./PeopleBars.module.css";
import { formatCount } from "./numberFormat";
import { OverviewSection } from "./OverviewSection";
import type { Overview } from "./useOverview";

const KINDS = ["students", "trainers", "owners", "admins"] as const;

export function PeopleBars({ people }: { people: Overview["people"] }) {
  const { t } = useTranslation();
  const biggest = Math.max(1, ...KINDS.map((kind) => people[kind]));
  return (
    <OverviewSection title={t("admin-users:overview.people.title")} className={styles.section}>
      <ul className={styles.list}>
        {KINDS.map((kind) => (
          <li key={kind} className={styles.row}>
            <span>{t(`admin-users:overview.people.${kind}`)}</span>
            <span className={styles.track} aria-hidden="true">
              <span className={styles.bar} style={{ inlineSize: `${(people[kind] / biggest) * 100}%` }} />
            </span>
            <strong className={styles.count}>{formatCount(people[kind])}</strong>
          </li>
        ))}
      </ul>
    </OverviewSection>
  );
}
