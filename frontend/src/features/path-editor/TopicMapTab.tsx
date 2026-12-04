/** O03 "Topic map": the nodes as a map (a list under 860 px), three add buttons, and the selected topic's fields. `?topic=` holds the selection. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { Button } from "../../design-system";
import { AddNodeModal } from "./AddNodeModal";
import { DepthPlacementBar } from "./DepthPlacementBar";
import type { MapDepth } from "./depthPlacement";
import { MapDepthSwitch } from "./MapDepthSwitch";
import { EditorMap } from "./EditorMap";
import { EditorNodeList } from "./EditorNodeList";
import { LevelEditor } from "./LevelEditor";
import styles from "./TopicMapTab.module.css";
import { TopicHeader } from "./TopicHeader";
import type { EditorNode, NodeKind } from "./topicRules";
import { useNarrowEditor } from "./useNarrowEditor";
import { useSetPosition } from "./useTopicWrites";

const ADD_KINDS: readonly NodeKind[] = ["topic", "fork", "milestone"];

interface TopicMapTabProps {
  slug: string;
  nodes: readonly EditorNode[];
}

export function TopicMapTab({ slug, nodes }: TopicMapTabProps) {
  const { t } = useTranslation("path-editor");
  const narrow = useNarrowEditor();
  const [params, setParams] = useSearchParams();
  const [adding, setAdding] = useState<NodeKind | null>(null);
  const [depth, setDepth] = useState<MapDepth>(0);
  const setPosition = useSetPosition(slug);
  const selected = nodes.find((node) => node.slug === params.get("topic")) ?? nodes[0];

  function select(topicSlug: string | null): void {
    const next = new URLSearchParams(params);
    if (topicSlug === null) next.delete("topic");
    else next.set("topic", topicSlug);
    setParams(next, { replace: true });
  }

  return (
    <div className={styles.tab}>
      <div className={styles.top}>
        <div className={styles.intro}>
          <h2 className={styles.title}>{t("map.title")}</h2>
          <p className={styles.hint}>{t("map.hint")}</p>
        </div>
        <div role="group" aria-label={t("map.addGroup")} className={styles.add}>
          {ADD_KINDS.map((kind) => (
            <Button
              key={kind}
              variant="secondary"
              size="sm"
              disabled={kind !== "topic" && nodes.length === 0}
              onClick={() => { setAdding(kind); }}
            >
              {t(`map.add.button.${kind}`)}
            </Button>
          ))}
        </div>
      </div>
      {selected ? (
        <>
          {narrow ? (
            <EditorNodeList nodes={nodes} selected={selected.slug} onSelect={select} />
          ) : (
            <>
              <div className={styles.depth}>
                <MapDepthSwitch value={depth} onChange={setDepth} />
              </div>
              <EditorMap
                nodes={nodes}
                selected={selected.slug}
                onSelect={select}
                depth={depth}
                onMove={(moves) => {
                  void (async () => {
                    for (const { slug: topic, point } of moves) {
                      await setPosition.mutateAsync({ topic, depth, map_x: point.x, map_y: point.y });
                    }
                  })().catch(() => undefined);
                }}
              />
              <DepthPlacementBar slug={slug} depth={depth} selected={selected} failed={setPosition.isError} />
            </>
          )}
          <TopicHeader
            key={selected.slug}
            slug={slug}
            topic={selected}
            nodes={nodes}
            onDeleted={() => { select(null); }}
          />
          {selected.kind === "topic" ? <LevelEditor key={`levels-${selected.slug}`} slug={slug} topic={selected.slug} /> : null}
        </>
      ) : (
        <p className={styles.empty}>{t("map.empty")}</p>
      )}
      <AddNodeModal
        kind={adding}
        slug={slug}
        nodes={nodes}
        suggestedParent={selected?.slug ?? null}
        onClose={() => { setAdding(null); }}
        onCreated={(topicSlug) => {
          setAdding(null);
          select(topicSlug);
        }}
      />
    </div>
  );
}
