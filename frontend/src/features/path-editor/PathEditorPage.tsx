/**
 * O03 Path editor, page frame (owner panel): header with readiness, publish and stats, the two
 * section tabs and the path choice. `?tab=content|links` and `?path=` live in the address.
 */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PANEL_PATHS, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState, useToast } from "../../design-system";
import { OwnerPanelPage } from "../owner-panel/OwnerPanelPage";
import { EditorHeader } from "./EditorHeader";
import { EditorTabs, parseTab, type EditorTab } from "./EditorTabs";
import styles from "./PathEditorPage.module.css";
import { TabPanel } from "./TabPanels";
import { usePathEditor } from "./usePathEditor";
import { usePublish } from "./usePublish";

function EditorFor({ slug }: { slug: string }) {
  const { t } = useTranslation("path-editor");
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const tab = parseTab(params.get("tab"));
  const editor = usePathEditor(slug);
  const publish = usePublish(slug);

  function selectTab(next: EditorTab): void {
    const copy = new URLSearchParams(params);
    if (next === "content") copy.delete("tab");
    else copy.set("tab", next);
    setParams(copy, { replace: true });
  }

  function onPublish(): void {
    publish.mutate(undefined, { onSuccess: () => { toast.show({ message: t("header.published") }); } });
  }

  if (editor.isPending) return <LoadingState label={t("editor.loading")} />;
  if (editor.isError) {
    return <ErrorState title={t("editor.error.title")} body={t("editor.error.body")} onRetry={() => void editor.refetch()} />;
  }
  const overview = editor.data;
  return (
    <div className={styles.page}>
      <EditorHeader overview={overview} publishing={publish.isPending} publishFailed={publish.isError} onPublish={onPublish} />
      <EditorTabs
        selected={tab}
        counts={{ content: overview.stats.topics, links: overview.links.length }}
        onSelect={selectTab}
      />
      <TabPanel tab={tab} slug={slug} overview={overview} />
    </div>
  );
}

export function PathEditorPage() {
  const { t } = useTranslation("path-editor");
  usePageTitle(t("editor.title"));
  return (
    <OwnerPanelPage active="editor" back={{ to: PANEL_PATHS.owner.overview, label: t("editor.back") }} crumb={t("editor.title")}>
      {(slug) => <EditorFor key={slug} slug={slug} />}
    </OwnerPanelPage>
  );
}
