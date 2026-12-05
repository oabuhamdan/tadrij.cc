/** The switch row: name, help, state tag and the switch; saves at once and rolls back with an error toast. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Tag, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AiPathsPage.module.css";
import { type AiSetting, useSetAiEnabled } from "./useAiSetting";

/** One row for the single switch; the displayed state follows the pending save, so a failure falls back by itself. */
export function AiSwitch({ setting }: { setting: AiSetting }) {
  const { t } = useTranslation("ai-paths");
  const { lang } = useLanguage();
  const toast = useToast();
  const save = useSetAiEnabled();
  const [announcement, setAnnouncement] = useState("");
  const shown = save.isPending ? save.variables : setting.enabled;

  const flip = () => {
    if (save.isPending) return;
    const enabled = !shown;
    save.mutate(enabled, {
      onSuccess: () => {
        setAnnouncement(t(enabled ? "announce.on" : "announce.off"));
      },
      onError: () => {
        toast.show({ message: t("error.save") });
      },
    });
  };

  const changed = setting.updated_by
    ? t("switch.changedBy", {
        name: setting.updated_by,
        date: new Intl.DateTimeFormat(lang, { dateStyle: "medium", numberingSystem: "latn" }).format(Date.parse(setting.updated_at)),
      })
    : null;

  return (
    <div className={styles.row}>
      <div className={styles.text}>
        <strong className={styles.name}>{t("switch.name")}</strong>
        <span className={styles.meta}>{t("switch.help")}</span>
        {changed ? <span className={styles.meta}>{changed}</span> : null}
      </div>
      <Tag tone={shown ? "level" : "soon"}>{t(shown ? "switch.on" : "switch.off")}</Tag>
      <button
        type="button"
        role="switch"
        aria-checked={shown}
        aria-label={t("switch.name")}
        aria-disabled={save.isPending}
        className={styles.switch}
        onClick={flip}
      >
        <span className={styles.knob} aria-hidden="true" />
      </button>
      <span role="status" className="visually-hidden">
        {announcement}
      </span>
    </div>
  );
}
