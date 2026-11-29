/** One suggestion in the queue: avatar, title, author and topic, and the age or status tag. Only waiting rows open. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useNow } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./QueueRow.module.css";
import type { ReviewItem } from "./reviewTypes";
import { rowTag } from "./rowTag";

interface QueueRowProps {
  item: ReviewItem;
  /** The open row (waiting tab only). */
  current: boolean;
  /** Null when the row is read-only (snoozed and done tabs). */
  onOpen: (() => void) | null;
}

export function QueueRow({ item, current, onOpen }: QueueRowProps) {
  const { t } = useTranslation("review");
  const { lang } = useLanguage();
  const now = useNow(60_000);
  const tag = rowTag(item, now, lang, t);
  const body = (
    <>
      <Avatar name={item.author.name} size={38} decorative />
      <span className={styles.text}>
        <strong className={styles.title} dir="auto">
          {item.title}
        </strong>
        <span className={styles.by}>{t("queue.by", { author: item.author.name, topic: item.topic.title[lang] })}</span>
      </span>
      <span className={`${styles.tag} ${styles[tag.tone]}`}>{tag.text}</span>
    </>
  );
  if (onOpen === null) return <li className={styles.row}>{body}</li>;
  return (
    <li>
      <button type="button" className={`${styles.row} ${styles.open}`} aria-current={current || undefined} onClick={onOpen}>
        {body}
      </button>
    </li>
  );
}
