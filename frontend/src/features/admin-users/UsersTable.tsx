/** The table of accounts: name and email, roles, owned paths and join month. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatDate, useTimeZone } from "../../clock";
import { toDate } from "../../clock/clockSource";
import { useLanguage } from "../../i18n/useLanguage";
import { Button } from "../../design-system";
import { RoleEditModal } from "./RoleEditModal";
import { RoleTags } from "./RoleTags";
import styles from "./UsersTable.module.css";
import type { AdminUser } from "./useAdminUsers";

/** "March 2026" / "مارس 2026" in the viewer's language and the app's display zone. */
function useJoined() {
  const { lang } = useLanguage();
  const zone = useTimeZone();
  return (iso: string) =>
    formatDate(toDate(Date.parse(iso)), lang, zone, {
      day: undefined,
      year: "numeric",
    });
}

/** Owned path titles in the viewer's language, or a dash for someone who owns none. */
function usePathsLabel() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (paths: AdminUser["paths"]) =>
    paths.length === 0
      ? t("admin-users:users.noPaths")
      : paths
          .map((path) => path.title[lang])
          .join(t("admin-users:users.listSeparator"));
}

export function UsersTable({ users }: { users: AdminUser[] }) {
  const { t } = useTranslation();
  const joined = useJoined();
  const pathsLabel = usePathsLabel();
  const [editing, setEditing] = useState<AdminUser | null>(null);
  return (
    <div className={styles.wrap}>
      <table className={styles.table}>
        <caption className={styles.caption}>
          {t("admin-users:users.title")}
        </caption>
        <thead>
          <tr>
            <th scope="col">{t("admin-users:users.columns.name")}</th>
            <th scope="col">{t("admin-users:users.columns.roles")}</th>
            <th scope="col">{t("admin-users:users.columns.paths")}</th>
            <th scope="col">{t("admin-users:users.columns.joined")}</th>
            <th scope="col">{t("admin-users:users.columns.action")}</th>
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <th scope="row" className={styles.person}>
                <strong>{user.display_name}</strong>
                <span dir="ltr" className={styles.email}>
                  {user.email}
                </span>
              </th>
              <td>
                <RoleTags roles={user.roles} />
              </td>
              <td>{pathsLabel(user.paths)}</td>
              <td>{joined(user.created_at)}</td>
              <td>
                <Button
                  size="sm"
                  variant="secondary"
                  aria-label={t("admin-users:roles.editOf", {
                    name: user.display_name,
                  })}
                  onClick={() => setEditing(user)}
                >
                  {t("admin-users:roles.edit")}
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <RoleEditModal user={editing} onClose={() => setEditing(null)} />
    </div>
  );
}
