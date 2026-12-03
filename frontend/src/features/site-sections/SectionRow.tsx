/** One section: name, state tag, notes and the switch; saves at once and rolls back with an error toast. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { Tag, useToast } from "../../design-system";
import { ApiError } from "../../api/ApiError";
import styles from "./AdminSectionsPage.module.css";
import { type AdminSection, useSetSectionVisible } from "./useAdminSections";

/** The row of one section; `liveHidden` explains why Calendar is off though its own switch is on. */
export function SectionRow({ section, liveHidden }: { section: AdminSection; liveHidden: boolean }) {
  const { t } = useTranslation("site-sections");
  const { lang } = useLanguage();
  const toast = useToast();
  const save = useSetSectionVisible();
  const [announcement, setAnnouncement] = useState("");
  const name = t(`names.${section.key}`);
  const shown = save.isPending ? save.variables.visible : section.visible;
  const dependsOnLive = section.key === "calendar" && liveHidden && section.visible;

  const flip = () => {
    const visible = !shown;
    save.mutate(
      { key: section.key, visible },
      {
        onSuccess: () => {
          setAnnouncement(t(visible ? "announce.visible" : "announce.hidden", { name }));
        },
        onError: (error) => {
          toast.show({ message: error instanceof ApiError && error.code === "section_locked" ? t("error.locked") : t("error.save", { name }) });
        },
      },
    );
  };

  const changed =
    section.updated_by === null
      ? null
      : t("row.changedBy", {
          name: section.updated_by,
          date: new Intl.DateTimeFormat(lang, { dateStyle: "medium", numberingSystem: "latn" }).format(Date.parse(section.updated_at)),
        });

  return (
    <li className={styles.row}>
      <div className={styles.text}>
        <strong className={styles.name}>{name}</strong>
        <span className={styles.meta}>{t(`help.${section.key}`)}</span>
        {section.locked ? <span className={styles.meta}>{t("row.locked")}</span> : null}
        {dependsOnLive ? <span className={styles.meta}>{t("row.needsLive", { live: t("names.live") })}</span> : null}
        {changed ? <span className={styles.meta}>{changed}</span> : null}
      </div>
      <Tag tone={shown ? "level" : "soon"}>{t(shown ? "row.visible" : "row.hidden")}</Tag>
      <button
        type="button"
        role="switch"
        aria-checked={shown}
        aria-label={t("row.switch", { name })}
        disabled={section.locked || save.isPending}
        className={styles.switch}
        onClick={flip}
      >
        <span className={styles.knob} aria-hidden="true" />
      </button>
      <span role="status" className="visually-hidden">
        {announcement}
      </span>
    </li>
  );
}
