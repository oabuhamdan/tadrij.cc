/** Everything of a loaded topic under its title: description, neighbours, locked note, then the fork, the milestone or the levels, the sign-up prompt, the owner and the extension area. */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Avatar, ButtonLink, type Depth } from "../../design-system";
import { useViewer } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import { ForkPanel } from "./ForkPanel";
import { chosenDepth } from "./levelChoice";
import { DeeperComingSoon, LevelView } from "./LevelView";
import { LevelTabs } from "./LevelTabs";
import type {
  MapNodeData,
  NeighbourData,
  PathMapData,
  TopicDetailData,
} from "./mapTypes";
import { visitorState, type NodeState } from "./nodeState";
import type { StudentExtras } from "./studentExtras";
import styles from "./TopicPanel.module.css";
import { useSignUpHref } from "./useSignUpHref";

interface TopicBodyProps {
  path: PathMapData;
  node: MapNodeData;
  detail: TopicDetailData;
  /** The node's state for a student; a visitor's is worked out from the node. */
  state?: NodeState;
  tryOut: Depth;
  level: Depth | null;
  onSelect: (slug: string) => void;
  onLevel: (depth: Depth) => void;
  /** What a student's page adds: locked note, fork choice, level actions, checklist status. */
  student?: StudentExtras;
  /** The extension area after the owner row ("From the community", item 13), told the open level. */
  children?: (context: TopicContext) => ReactNode;
}

/** What the extension area needs to know about the open topic: the level tab showing (null for a fork or milestone). */
export interface TopicContext {
  depth: Depth | null;
}

function Neighbours({
  label,
  emptyLabel,
  items,
  onSelect,
}: {
  label: string;
  emptyLabel?: string;
  items: readonly NeighbourData[];
  onSelect: (slug: string) => void;
}) {
  const { lang } = useLanguage();
  if (items.length === 0 && !emptyLabel) return null;
  return (
    <div className={styles.neighbours}>
      <span className={styles.neighbourLabel}>{label}</span>
      {items.length === 0 ? <span>{emptyLabel}</span> : null}
      {items.map((item) => (
        <button
          key={item.slug}
          type="button"
          className={styles.neighbour}
          onClick={() => {
            onSelect(item.slug);
          }}
        >
          {item.title[lang]}
        </button>
      ))}
    </div>
  );
}

export function VisitorPrompt() {
  const { t } = useTranslation();
  const signUpHref = useSignUpHref();
  return (
    <div className={styles.prompt}>
      <p>{t("roadmap-map:panel.visitor.text")}</p>
      <ButtonLink to={signUpHref}>
        {t("roadmap-map:panel.visitor.cta")}
      </ButtonLink>
    </div>
  );
}

export function OwnerRow({ owner }: { owner: PathMapData["owner"] }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <div className={styles.owner}>
      <Avatar
        name={owner.name[lang]}
        size={44}
        decorative
        portrait={owner.portrait ?? undefined}
        photoUrl={owner.photo_url}
      />
      <span className={styles.ownerText}>
        <strong>{owner.name[lang]}</strong>
        <span className={styles.ownerRole}>
          {t("roadmap-map:panel.ownerRole")}
        </span>
      </span>
    </div>
  );
}

/** Level tabs and the open level (or its coming-soon note). */
function Levels({
  detail,
  tryOut,
  level,
  onLevel,
  student,
}: Pick<TopicBodyProps, "detail" | "tryOut" | "level" | "onLevel" | "student">) {
  const available = detail.levels.length;
  const chosen = chosenDepth(level, tryOut, available);
  const open = detail.levels.find((item) => item.depth === chosen);
  return (
    <>
      <LevelTabs
        chosen={chosen}
        tryOut={tryOut}
        available={available}
        onChange={onLevel}
      />
      <div
        id="level-panel"
        role="tabpanel"
        aria-labelledby={`level-tab-${chosen}`}
      >
        {open ? (
          <LevelView level={open} checklist={student?.checklist?.(open)} />
        ) : (
          <DeeperComingSoon />
        )}
        {open
          ? student?.levelFooter?.({ level: open, available, onLevel })
          : null}
      </div>
    </>
  );
}

export function TopicBody({
  path,
  node,
  state: studentNodeState,
  detail,
  tryOut,
  level,
  onSelect,
  onLevel,
  student,
  children,
}: TopicBodyProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const { viewer } = useViewer();
  const state = studentNodeState ?? visitorState(node);
  const isTopic = detail.kind === "topic";

  return (
    <div className={styles.body}>
      {detail.description ? (
        <p className={styles.description}>{detail.description[lang]}</p>
      ) : null}
      <Neighbours
        label={t("roadmap-map:panel.comesAfter")}
        emptyLabel={t("roadmap-map:panel.firstTopic")}
        items={detail.comes_after}
        onSelect={onSelect}
      />
      <Neighbours
        label={t("roadmap-map:panel.leadsTo")}
        items={detail.leads_to}
        onSelect={onSelect}
      />
      {state === "locked" && !studentNodeState ? (
        <div className={styles.lockedNote}>
          {t("roadmap-map:panel.lockedNote")}
        </div>
      ) : null}
      {student?.lockedNote ? (
        <div className={styles.lockedNote}>{student.lockedNote}</div>
      ) : null}
      {detail.kind === "fork" ? (
        <ForkPanel
          branches={detail.leads_to}
          nodes={path.nodes}
          isVisitor={!viewer}
          onSelect={onSelect}
          student={student?.fork}
        />
      ) : null}
      {isTopic ? (
        <Levels
          detail={detail}
          tryOut={tryOut}
          level={level}
          onLevel={onLevel}
          student={student}
        />
      ) : null}
      {isTopic && !viewer ? <VisitorPrompt /> : null}
      {isTopic ? <OwnerRow owner={path.owner} /> : null}
      {children?.({
        depth: isTopic ? chosenDepth(level, tryOut, detail.levels.length) : null,
      })}
    </div>
  );
}
