/** The search box and the role pills (with counts) above the table. */
import { useTranslation } from "react-i18next";
import { intlLocale } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./UsersToolbar.module.css";
import { ROLE_FILTERS, type RoleCounts, type RoleFilter } from "./useAdminUsers";

interface UsersToolbarProps {
  /** What is typed in the box (not yet the applied search). */
  search: string;
  onSearch: (text: string) => void;
  role: RoleFilter;
  onRole: (role: RoleFilter) => void;
  /** Accounts per pill; null until the first answer. */
  counts: RoleCounts | null;
}

export function UsersToolbar({ search, onSearch, role, onRole, counts }: UsersToolbarProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const numbers = new Intl.NumberFormat(intlLocale(lang));
  return (
    <div className={styles.toolbar}>
      <label className={styles.search}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-4-4" />
        </svg>
        <input
          type="search"
          aria-label={t("admin-users:users.search.label")}
          placeholder={t("admin-users:users.search.placeholder")}
          maxLength={80}
          value={search}
          onChange={(event) => {
            onSearch(event.target.value);
          }}
          className={styles.input}
        />
      </label>
      <div role="group" aria-label={t("admin-users:users.filter.label")} className={styles.pills}>
        {ROLE_FILTERS.map((filter) => (
          <button
            key={filter}
            type="button"
            aria-pressed={role === filter}
            onClick={() => {
              onRole(filter);
            }}
            className={styles.pill}
          >
            {counts
              ? t("admin-users:users.filter.withCount", {
                  label: t(`admin-users:users.filter.${filter}`),
                  n: numbers.format(counts[filter]),
                })
              : t(`admin-users:users.filter.${filter}`)}
          </button>
        ))}
      </div>
    </div>
  );
}
