/** The Edit roles dialog (A02): trainer and admin checkboxes, a read-only path owner line, the server's guard reasons. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./RoleEditModal.module.css";
import { canSave, choiceOf } from "./roleEdit";
import type { AdminUser } from "./useAdminUsers";
import { useSetRoles } from "./useSetRoles";

const GUARD_CODES = [
  "cannot_remove_own_admin",
  "last_admin",
  "owns_paths",
  "user_not_found",
];

/** The dialog for one account; `user` is null while it is closed. */
export function RoleEditModal({
  user,
  onClose,
}: {
  user: AdminUser | null;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Modal
      open={user !== null}
      onClose={onClose}
      title={t("admin-users:roles.title")}
    >
      {user ? <RoleForm key={user.id} user={user} onClose={onClose} /> : null}
    </Modal>
  );
}

function RoleForm({ user, onClose }: { user: AdminUser; onClose: () => void }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const toast = useToast();
  const before = choiceOf(user.roles);
  const [after, setAfter] = useState(before);
  const save = useSetRoles(user.id);
  // The server marks the caller's own row (`is_self`); it still enforces the rule itself.
  const isOwnAdminRow = before.admin && user.is_self;

  const submit = () => {
    save.mutate(after, {
      onSuccess: () => {
        onClose();
        toast.show({ message: t("admin-users:roles.saved") });
      },
    });
  };

  const failure = save.error;
  const failureText =
    failure instanceof ApiError && GUARD_CODES.includes(failure.code)
      ? t(`admin-users:roles.error.${failure.code}`)
      : failure
        ? t(errorKey(failure))
        : null;

  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <p className={styles.person}>
        <strong>{user.display_name}</strong>
        <span dir="ltr" className={styles.email}>
          {user.email}
        </span>
      </p>
      <fieldset className={styles.group}>
        <legend className={styles.legend}>
          {t("admin-users:roles.legend")}
        </legend>
        <label className={styles.option}>
          <input
            type="checkbox"
            checked={after.trainer}
            onChange={(event) =>
              setAfter({ ...after, trainer: event.target.checked })
            }
          />
          {t("admin-users:users.role.trainer")}
        </label>
        <label className={styles.option}>
          <input
            type="checkbox"
            checked={after.admin}
            disabled={isOwnAdminRow}
            aria-describedby={isOwnAdminRow ? "own-admin-hint" : undefined}
            onChange={(event) =>
              setAfter({ ...after, admin: event.target.checked })
            }
          />
          {t("admin-users:users.role.admin")}
        </label>
        {isOwnAdminRow ? (
          <span id="own-admin-hint" className={styles.hint}>
            {t("admin-users:roles.error.cannot_remove_own_admin")}
          </span>
        ) : null}
      </fieldset>
      <p className={styles.owner}>
        <strong>{t("admin-users:roles.owner.label")}</strong>{" "}
        {user.paths.length === 0
          ? t("admin-users:roles.owner.none")
          : user.paths
              .map((path) => path.title[lang])
              .join(t("admin-users:users.listSeparator"))}
      </p>
      {failureText ? <Alert tone="error" title={failureText} /> : null}
      <div className={styles.actions}>
        <Button
          type="submit"
          disabled={!canSave(before, after, save.isPending)}
          aria-busy={save.isPending}
        >
          {t("admin-users:roles.save")}
        </Button>
        <Button type="button" variant="secondary" onClick={onClose}>
          {t("admin-users:roles.cancel")}
        </Button>
      </div>
    </form>
  );
}
