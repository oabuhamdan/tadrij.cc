/** "From the community" of the viewed level; a signed-in viewer's contribute form is keyed by topic and level so it is tied to, and resets with, the level on screen. */
import { useViewer } from "../../app/shell";
import type { Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { CommunityBlock } from "../contributions/CommunityBlock";
import { ContributeInline } from "../contributions/ContributeInline";
import type { MapNodeData, PathMapData } from "../roadmap-map/mapTypes";

interface LevelCommunityProps {
  path: PathMapData;
  node: MapNodeData;
  depth: Depth;
}

export function LevelCommunity({ path, node, depth }: LevelCommunityProps) {
  const { viewer } = useViewer();
  const { lang } = useLanguage();
  return (
    <CommunityBlock
      pathSlug={path.slug}
      topicSlug={node.slug}
      depth={depth}
      action={
        viewer ? (
          <ContributeInline
            key={`${node.slug}-${depth}`}
            pathSlug={path.slug}
            topicSlug={node.slug}
            topicTitle={node.title[lang]}
            depth={depth}
            ownerName={path.owner?.name[lang] ?? null}
          />
        ) : null
      }
    />
  );
}
