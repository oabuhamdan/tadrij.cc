/**
 * Overlapping avatars followed by a label (`Main.dc.html` "مجموعة صور"): the avatars are
 * decorative, so the stack is read once, by its label.
 */
import { Avatar, type AvatarPerson } from "./Avatar";
import styles from "./AvatarStack.module.css";

interface AvatarStackProps {
  people: readonly AvatarPerson[];
  size: number;
  /** The visible text after the avatars ("120 learners"); the stack's only accessible text. */
  label: string;
}

/** Each avatar after the first overlaps the previous one by 14px with a 3px surface ring. */
export function AvatarStack({ people, size, label }: AvatarStackProps) {
  return (
    <div className={styles.stack}>
      <span className={styles.faces} aria-hidden="true">
        {people.map((person, index) => (
          <span key={`${index}-${person.name}`} className={styles.ring}>
            <Avatar {...person} size={size} decorative />
          </span>
        ))}
      </span>
      <span className={styles.label}>{label}</span>
    </div>
  );
}
