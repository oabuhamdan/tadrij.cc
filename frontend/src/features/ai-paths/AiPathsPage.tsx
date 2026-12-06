/** "AI path creation" in the admin panel: the switch and the addresses a model's client needs (roadmap item 28, ADR 0017). */
import { useTranslation } from "react-i18next";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState } from "../../design-system";
import { AiSwitch } from "./AiSwitch";
import styles from "./AiPathsPage.module.css";
import { CallsBlock } from "./CallsBlock";
import { ConnectBlock } from "./ConnectBlock";
import { TokensBlock } from "./TokensBlock";
import { useAiSetting } from "./useAiSetting";

/** The page: admin shell around the blocks. */
export function AiPathsPage() {
  const { t } = useTranslation("ai-paths");
  usePageTitle(t("page.title"));
  return (
    <PanelLayout panel="admin" active="aiPaths" back={{ to: "/admin", label: t("page.back") }} crumb={t("page.title")}>
      <Content />
    </PanelLayout>
  );
}

/** Waits for the viewer to be an admin before asking; the panel guard stands in front for everyone else. */
function Content() {
  const { t } = useTranslation("ai-paths");
  const { viewer } = useViewer();
  const query = useAiSetting(viewer?.panels.includes("admin") === true);
  return (
    <div className={styles.page}>
      <div>
        <h1 className={styles.title}>{t("page.title")}</h1>
        <p className={styles.lead}>{t("page.help")}</p>
      </div>
      {query.isError ? (
        <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void query.refetch()} />
      ) : !query.data ? (
        <LoadingState />
      ) : (
        <>
          <div className={styles.card}>
            <AiSwitch setting={query.data} />
          </div>
          <ConnectBlock setting={query.data} />
          <TokensBlock enabled={query.data.enabled} />
          <CallsBlock />
        </>
      )}
    </div>
  );
}
