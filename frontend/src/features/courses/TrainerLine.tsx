/** The trainer of a course: avatar, name and, when they own a live roadmap, "Owner of <roadmap>"; links to their profile. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./TrainerLine.module.css";
import type { CourseDetailData } from "./useCourse";

export function TrainerLine({
  trainer,
}: {
  trainer: CourseDetailData["trainer"];
}) {
  const { t } = useTranslation();
  const name = useLocalized(trainer.name);
  const ownedPath = useLocalized(
    trainer.owns_path?.title ?? { ar: "", en: "" },
  );
  return (
    <Link
      className={styles.line}
      to={`${PUBLIC_PATHS.trainers}/${trainer.slug}`}
    >
      <Avatar
        name={name}
        size={40}
        decorative
        portrait={trainer.portrait ?? undefined}
        photoUrl={trainer.photo_url}
      />
      <span className={styles.text}>
        <strong className={styles.name}>{name}</strong>
        {trainer.owns_path ? (
          <span className={styles.role}>
            {t("courses:course.ownerOf", { path: ownedPath })}
          </span>
        ) : null}
      </span>
    </Link>
  );
}
