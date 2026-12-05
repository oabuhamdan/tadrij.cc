/** "Connect a model": the read-only MCP and REST addresses with a copy button each. */
import { useRef } from "react";
import { useTranslation } from "react-i18next";
import { useToast } from "../../design-system";
import { useCopy } from "../share/useCopy";
import styles from "./AiPathsPage.module.css";
import type { AiSetting } from "./useAiSetting";

/** One labelled address; when the clipboard is blocked the text is selected so it can be copied by hand. */
function AddressRow({ label, value }: { label: string; value: string }) {
  const { t } = useTranslation("ai-paths");
  const toast = useToast();
  const { copy } = useCopy();
  const input = useRef<HTMLInputElement>(null);
  const onCopy = async () => {
    if (await copy(value)) toast.show({ message: t("connect.copied") });
    else input.current?.select();
  };
  return (
    <div className={styles.address}>
      <label className={styles.addressLabel}>
        <span className={styles.name}>{label}</span>
        <input ref={input} className={styles.addressInput} dir="ltr" readOnly value={value} onFocus={(event) => event.currentTarget.select()} />
      </label>
      <button type="button" className={styles.copy} onClick={() => void onCopy()} aria-label={t("connect.copy", { name: label })}>
        {t("connect.copyButton")}
      </button>
    </div>
  );
}

/** The card with both addresses and the note that tokens are issued below. */
export function ConnectBlock({ setting }: { setting: AiSetting }) {
  const { t } = useTranslation("ai-paths");
  return (
    <section className={styles.card} aria-labelledby="ai-connect">
      <h2 id="ai-connect" className={styles.heading}>
        {t("connect.title")}
      </h2>
      <AddressRow label={t("connect.mcp")} value={setting.mcp_url} />
      <AddressRow label={t("connect.rest")} value={setting.api_url} />
      <p className={styles.meta}>{t("connect.note")}</p>
    </section>
  );
}
