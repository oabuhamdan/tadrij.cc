/** The small status chip of a student (O02): "May stop", "New", "Active" or "Steady", coloured by the API's flag. */
import { useTranslation } from "react-i18next";
import styles from "./FlagChip.module.css";
import type { StudentRow } from "./useStudents";

export function FlagChip({ flag, large = false }: { flag: StudentRow["flag"]; large?: boolean }) {
  const { t } = useTranslation("owner-overview");
  const classes = [styles.chip, styles[flag], large ? styles.large : ""].join(" ");
  return <span className={classes}>{t(`students.flag.${flag}`)}</span>;
}
