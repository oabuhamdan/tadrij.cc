/** "Resources" of an offered level (design O03, section 3): the cards with their detail rings, "+ Add resource" which appends a new open card, and the empty note. A new card exists only here until its first save. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../design-system";
import type { Depth } from "./levelRules";
import styles from "./ResourceList.module.css";
import { ResourceEditorCard } from "./ResourceEditorCard";
import { MAX_RESOURCES, type ResourceEdit } from "./resourceRules";

interface ResourceListProps {
  slug: string;
  topic: string;
  depth: Depth;
  resources: readonly ResourceEdit[];
}

interface Item {
  /** The card's key: `r-<id>` for a stored resource, `n-<number>` while new and after its first save, so the card keeps its state. */
  key: string;
  stored: ResourceEdit | null;
  /** The number a new card was given. */
  number: number | null;
}

export function ResourceList({ slug, topic, depth, resources }: ResourceListProps) {
  const { t } = useTranslation("path-editor");
  const [fresh, setFresh] = useState<number[]>([]);
  const [counter, setCounter] = useState(0);
  /** Stored id to the number its card was added with. */
  const [created, setCreated] = useState<Readonly<Record<number, number>>>({});
  const [open, setOpen] = useState<string | null>(null);
  const [justAdded, setJustAdded] = useState<string | null>(null);
  const items: Item[] = [
    ...resources.map((resource) => {
      const number = created[resource.id];
      return { key: number === undefined ? `r-${resource.id}` : `n-${number}`, stored: resource, number: number ?? null };
    }),
    ...fresh.map((number) => ({ key: `n-${number}`, stored: null, number })),
  ];

  function add(): void {
    const key = `n-${counter + 1}`;
    setCounter(counter + 1);
    setFresh([...fresh, counter + 1]);
    setOpen(key);
    setJustAdded(key);
  }

  function toggle(key: string): void {
    setJustAdded(null);
    setOpen(open === key ? null : key);
  }

  function saved(number: number, resource: ResourceEdit): void {
    setFresh(fresh.filter((item) => item !== number));
    setCreated({ ...created, [resource.id]: number });
  }

  function discard(number: number): void {
    setFresh(fresh.filter((item) => item !== number));
    setOpen(null);
  }

  const total = items.length;
  return (
    <section className={styles.card} aria-labelledby={`resources-${depth}`}>
      <div className={styles.head}>
        <h4 id={`resources-${depth}`} className={styles.heading}>
          <span className={styles.badge} aria-hidden="true">{"3"}</span>
          <span className={styles.titles}>
            <span>{t("resource.title.section")}</span>
            <span className={styles.lead}>{t("resource.lead")}</span>
          </span>
        </h4>
        <Button variant="primary" size="md" disabled={total >= MAX_RESOURCES} onClick={add}>
          {t("resource.add")}
        </Button>
      </div>
      {total >= MAX_RESOURCES ? <p className={styles.note}>{t("resource.full", { max: MAX_RESOURCES })}</p> : null}
      {total === 0 ? (
        <p className={styles.empty}>{t("resource.empty")}</p>
      ) : (
        <ul className={styles.list} aria-label={t("resource.title.section")}>
          {items.map((item) => (
            <ResourceEditorCard
              key={item.key}
              slug={slug}
              topic={topic}
              depth={depth}
              stored={item.stored}
              open={open === item.key}
              focusTitle={justAdded === item.key}
              onToggle={() => { toggle(item.key); }}
              onCreated={(resource) => { if (item.number !== null) saved(item.number, resource); }}
              onDiscard={() => { if (item.number !== null) discard(item.number); }}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
