/** The role labels of one account, in the order the API sends them (admin, trainer, owner, student). */
import { useTranslation } from "react-i18next";
import type { AdminUser } from "./useAdminUsers";
import styles from "./RoleTags.module.css";

/** design note A02: one small coloured pill per role; owner is read-only here (set on the path). */
export function RoleTags({ roles }: { roles: AdminUser["roles"] }) {
  const { t } = useTranslation();
  return (
    <span className={styles.tags}>
      {roles.map((role) => (
        <span key={role} className={`${styles.tag} ${styles[role]}`}>
          {t(`admin-users:users.role.${role}`)}
        </span>
      ))}
    </span>
  );
}
