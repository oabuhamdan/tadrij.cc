/** The banner on top of both legal pages until the operator sets `LEGAL_REVIEWED=true` (roadmap item 23). */
import { useTranslation } from "react-i18next";
import { Alert } from "../../design-system";

export function DraftNotice() {
  const { t } = useTranslation("legal");
  return (
    <Alert tone="warning" title={t("draft.title")}>
      {t("draft.body")}
    </Alert>
  );
}
