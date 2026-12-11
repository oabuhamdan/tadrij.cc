/** The English-only resources as cards, grouped by path, by topic or by path with its topics inside; rows link to the English source and to the step. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath } from "../../app/shell";
import { Card } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import { groupByPath, groupByTopic, type MissingView, type TopicGroup } from "./groupings";
import styles from "./Groups.module.css";
import type { MissingArabicItem } from "./useMissingArabic";

interface MissingGroupsProps {
  items: readonly MissingArabicItem[];
  view: MissingView;
  /** The path's contributions page is linked only while the community section is visible. */
  canContribute: boolean;
}

/** One list item per card for the chosen `view`. */
export function MissingGroups({ items, view, canContribute }: MissingGroupsProps) {
  if (view === "topic") {
    return (
      <ul className={styles.groups}>
        {groupByTopic(items).map((group) => (
          <li key={`${group.path.slug}/${group.topic.slug}`}>
            <TopicCard group={group} />
          </li>
        ))}
      </ul>
    );
  }
  return (
    <ul className={styles.groups}>
      {groupByPath(items).map((group) => (
        <li key={group.path.slug}>
          <PathCard path={group.path} items={group.items} canContribute={canContribute} nested={view === "both"} />
        </li>
      ))}
    </ul>
  );
}

/** A path's card: its title and contribute link, then flat rows, or (`nested`) one block per topic. */
function PathCard({
  path,
  items,
  canContribute,
  nested,
}: {
  path: MissingArabicItem["path"];
  items: MissingArabicItem[];
  canContribute: boolean;
  nested: boolean;
}) {
  const { t } = useTranslation("missing-arabic");
  const { lang } = useLanguage();
  const headingId = `missing-${path.slug}`;
  const pathTitle = path.title[lang];
  return (
    <Card className={styles.card}>
      <div className={styles.header}>
        <h2 id={headingId} className={styles.title} dir="auto">
          <Link to={roadmapPath(path.slug)} className={styles.titleLink}>
            {pathTitle}
          </Link>
        </h2>
        {canContribute ? (
          <Link to={`${roadmapPath(path.slug)}/contributions`} className={styles.contribute}>
            {t("help.contribute")}
            <span className="visually-hidden"> {pathTitle}</span>
          </Link>
        ) : null}
      </div>
      {nested ? (
        <TopicBlocks items={items} />
      ) : (
        <ul className={styles.rows} aria-labelledby={headingId}>
          {items.map((item, index) => (
            <ResourceRow key={`${item.topic.slug}-${item.depth}-${index}`} item={item} where="step" />
          ))}
        </ul>
      )}
    </Card>
  );
}

/** A topic's card for the by-topic view: the topic title (links to the step), its path, then the rows. */
function TopicCard({ group }: { group: TopicGroup }) {
  const { lang } = useLanguage();
  const headingId = `missing-${group.path.slug}-${group.topic.slug}`;
  return (
    <Card className={styles.card}>
      <div className={styles.header}>
        <h2 id={headingId} className={styles.title} dir="auto">
          <Link to={`${roadmapPath(group.path.slug)}/${group.topic.slug}`} className={styles.titleLink}>
            {group.topic.title[lang]}
          </Link>
        </h2>
      </div>
      <ul className={styles.rows} aria-labelledby={headingId}>
        {group.items.map((item, index) => (
          <ResourceRow key={`${item.depth}-${index}`} item={item} where="path" />
        ))}
      </ul>
    </Card>
  );
}

/** The rows of one path split into a block per topic (a level-3 heading each); used inside a path's card and on the path page. */
export function TopicBlocks({ items }: { items: readonly MissingArabicItem[] }) {
  const { lang } = useLanguage();
  return (
    <div className={styles.blocks}>
      {groupByTopic(items).map((group) => {
        const headingId = `missing-${group.path.slug}-${group.topic.slug}`;
        return (
          <div key={headingId} className={styles.block}>
            <h3 id={headingId} className={styles.subtitle} dir="auto">
              <Link to={`${roadmapPath(group.path.slug)}/${group.topic.slug}`} className={styles.titleLink}>
                {group.topic.title[lang]}
              </Link>
            </h3>
            <ul className={styles.rows} aria-labelledby={headingId}>
              {group.items.map((item, index) => (
                <ResourceRow key={`${item.depth}-${index}`} item={item} where="depth" />
              ))}
            </ul>
          </div>
        );
      })}
    </div>
  );
}

/** What the row says under its title: the step and depth, the path and depth, or the depth alone. */
type RowWhere = "step" | "path" | "depth";

/** A resource: kind, title, where it sits, the link to the English source and the link to the step. */
function ResourceRow({ item, where }: { item: MissingArabicItem; where: RowWhere }) {
  const { t } = useTranslation("missing-arabic");
  const { lang } = useLanguage();
  const source = safeHttpsUrl(item.resource.url);
  const title = item.resource.title[lang];
  const stepTitle = item.topic.title[lang];
  const depth = t(`depth.${item.depth}`);
  return (
    <li className={styles.row}>
      <span className={styles.text}>
        <span className={styles.kind}>{t(`kind.${item.resource.kind}`)}</span>
        <strong className={styles.resource} dir="auto">
          {title}
        </strong>
        <span className={styles.where}>
          {where === "step" ? (
            <>
              {t("row.topic")}: <span dir="auto">{stepTitle}</span> · {depth}
            </>
          ) : null}
          {where === "path" ? (
            <>
              {t("row.path")}: <span dir="auto">{item.path.title[lang]}</span> · {depth}
            </>
          ) : null}
          {where === "depth" ? depth : null}
        </span>
      </span>
      <span className={styles.actions}>
        {source ? (
          <a href={source} target="_blank" rel="noopener noreferrer" className={styles.action}>
            {t("row.source")}
            <span className="visually-hidden">
              {" "}
              {title} {t("row.opensNewTab")}
            </span>
          </a>
        ) : null}
        <Link to={`${roadmapPath(item.path.slug)}/${item.topic.slug}`} className={styles.step}>
          {t("row.step")}
          <span className="visually-hidden"> {stepTitle}</span>
        </Link>
      </span>
    </li>
  );
}
