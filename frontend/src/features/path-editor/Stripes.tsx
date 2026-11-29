/** The three level stripes of a topic: amber for each level written, dashed for each not yet (design O03 legend). */
import styles from "./Stripes.module.css";
import { LEVELS_PER_TOPIC } from "./topicRules";

export function Stripes({ written }: { written: number }) {
  return (
    <span className={styles.stripes} aria-hidden="true">
      {Array.from({ length: LEVELS_PER_TOPIC }, (_, index) => (
        <span key={index} className={index < written ? styles.on : styles.off} />
      ))}
    </span>
  );
}
