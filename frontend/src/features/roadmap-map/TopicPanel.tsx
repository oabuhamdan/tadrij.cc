/**
 * The selected topic: an aside beside the map on desktop, a modal bottom sheet on a phone
 * (design `RoadmapMap` aside, M03). Loads the topic's detail; title and state come from the
 * map's node so the panel opens at once, the body shows a skeleton, an error with retry, or
 * the content. Escape and the close button close the aside and give focus back to the node.
 */
import { useEffect, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import {
  Alert,
  CloseIcon,
  ErrorState,
  Modal,
  type Depth,
} from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import type { MapNodeData, PathMapData, TopicDetailData } from "./mapTypes";
import type { StudentExtras } from "./studentExtras";
import { stateWord, visitorState, type NodeState } from "./nodeState";
import styles from "./TopicPanel.module.css";
import { TopicBody, type TopicContext } from "./TopicBody";
import { isTopicNotFound, useTopicDetail } from "./useTopicDetail";
import { usePhone } from "./usePhone";

interface TopicPanelProps {
  path: PathMapData;
  node: MapNodeData;
  tryOut: Depth;
  level: Depth | null;
  onSelect: (slug: string) => void;
  onLevel: (depth: Depth) => void;
  onClose: () => void;
  /** A student's state of this node; leave out for a visitor's. */
  state?: NodeState;
  /** Builds what a student's page adds once the topic's detail is loaded; leave out for a visitor. */
  student?: (detail: TopicDetailData) => StudentExtras;
  /** The extension area after the owner row (item 13 puts "From the community" here), told the open level. */
  children?: (context: TopicContext) => ReactNode;
}

/** Shown in place of the panel when the topic named in the address is not on this path. */
export function TopicMissing() {
  const { t } = useTranslation();
  return (
    <Alert tone="warning" title={t("roadmap-map:panel.missing.title")}>
      {t("roadmap-map:panel.missing.body")}
    </Alert>
  );
}

function StateChip({ state }: { state: NodeState }) {
  const { t } = useTranslation();
  return (
    <span className={`${styles.chip} ${styles[state] ?? ""}`}>
      {t(`roadmap-map:state.${stateWord(state)}`)}
    </span>
  );
}

function Skeleton() {
  const { t } = useTranslation();
  return (
    <div className={styles.skeleton} role="status" aria-busy="true">
      <span className="visually-hidden">{t("roadmap-map:panel.loading")}</span>
      <span className={styles.bar} />
      <span className={styles.bar} />
      <span className={styles.block} />
      <span className={styles.block} />
    </div>
  );
}

/** Closes on Escape while the aside is open (the sheet is a dialog and handles its own). */
function useEscape(active: boolean, onClose: () => void): void {
  useEffect(() => {
    if (!active) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !document.querySelector("dialog[open]")) {
        onClose();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
    };
  }, [active, onClose]);
}

export function TopicPanel(props: TopicPanelProps) {
  const { path, node, onClose } = props;
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const phone = usePhone();
  const query = useTopicDetail(path.slug, node.slug);
  const close = () => {
    onClose();
    requestAnimationFrame(() => {
      document
        .querySelector<HTMLElement>(`[data-node="${CSS.escape(node.slug)}"]`)
        ?.focus();
    });
  };
  useEscape(!phone, close);

  if (query.isError && isTopicNotFound(query.error)) return <TopicMissing />;

  const state = props.state ?? visitorState(node);
  const title = node.title[lang];
  const content = query.isPending ? (
    <Skeleton />
  ) : query.isError ? (
    <ErrorState
      headingLevel={3}
      title={t("roadmap-map:panel.error.title")}
      body={t("roadmap-map:panel.error.body")}
      onRetry={() => void query.refetch()}
    />
  ) : (
    <TopicBody
      path={path}
      node={node}
      state={props.state}
      detail={query.data}
      tryOut={props.tryOut}
      level={props.level}
      onSelect={props.onSelect}
      onLevel={props.onLevel}
      student={props.student?.(query.data)}
    >
      {props.children}
    </TopicBody>
  );

  if (phone) {
    return (
      <Modal
        open
        size="sheet"
        title={title}
        closeLabel={t("roadmap-map:panel.back")}
        onClose={onClose}
      >
        <div className={styles.sheetChip}>
          <StateChip state={state} />
        </div>
        {content}
      </Modal>
    );
  }
  return (
    <aside aria-label={t("roadmap-map:panel.label")} className={styles.aside}>
      <div className={styles.head}>
        <div className={styles.headRow}>
          <StateChip state={state} />
          <button type="button" className={styles.close} onClick={close}>
            <CloseIcon size={16} />
            {t("roadmap-map:panel.close")}
          </button>
        </div>
        <h2 className={styles.title}>{title}</h2>
      </div>
      <div className={styles.content}>{content}</div>
    </aside>
  );
}
