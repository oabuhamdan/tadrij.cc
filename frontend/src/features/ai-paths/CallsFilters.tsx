/** The three filters of Recent calls (outcome, action, token); each is a labelled select and "all" clears it. */
import { useTranslation } from "react-i18next";
import { Field } from "../../design-system";
import styles from "./AiPathsPage.module.css";
import {
  type AiCallFilters,
  type AiCallOutcome,
  type AiCallTool,
} from "./useAiCalls";
import { useAiTokens } from "./useAiTokens";

const OUTCOMES: readonly AiCallOutcome[] = [
  "created",
  "listed",
  "changed",
  "rejected",
  "denied",
  "disabled",
];
const TOOLS: readonly AiCallTool[] = [
  "list_fields",
  "list_owners",
  "list_paths",
  "get_path",
  "create_path",
  "update_path",
  "set_path_links",
  "create_topic",
  "update_topic",
  "delete_topic",
  "put_level",
  "delete_level",
  "put_position",
  "create_resource",
  "replace_resource",
  "delete_resource",
  "set_path_status",
];

interface Props {
  filters: AiCallFilters;
  onChange: (filters: AiCallFilters) => void;
}

/** Filter selects; token options are the newest tokens' labels (user text, rendered as text). */
export function CallsFilters({ filters, onChange }: Props) {
  const { t } = useTranslation("ai-paths");
  const tokens = useAiTokens(true).data?.items ?? [];
  return (
    <div
      role="group"
      aria-label={t("calls.filters.legend")}
      className={styles.filters}
    >
      <Field
        as="select"
        label={t("calls.filters.outcome")}
        value={filters.outcome ?? ""}
        onChange={(event) =>
          onChange({
            ...filters,
            outcome: OUTCOMES.find((outcome) => outcome === event.target.value),
          })
        }
      >
        <option value="">{t("calls.filters.allOutcomes")}</option>
        {OUTCOMES.map((outcome) => (
          <option key={outcome} value={outcome}>
            {t(`calls.outcome.${outcome}`)}
          </option>
        ))}
      </Field>
      <Field
        as="select"
        label={t("calls.filters.tool")}
        value={filters.tool ?? ""}
        onChange={(event) =>
          onChange({
            ...filters,
            tool: TOOLS.find((tool) => tool === event.target.value),
          })
        }
      >
        <option value="">{t("calls.filters.allTools")}</option>
        {TOOLS.map((tool) => (
          <option key={tool} value={tool}>
            {t(`calls.tool.${tool}`)}
          </option>
        ))}
      </Field>
      <Field
        as="select"
        label={t("calls.filters.token")}
        value={filters.token === undefined ? "" : String(filters.token)}
        onChange={(event) =>
          onChange({
            ...filters,
            token:
              event.target.value === ""
                ? undefined
                : Number(event.target.value),
          })
        }
      >
        <option value="">{t("calls.filters.allTokens")}</option>
        {tokens.map((token) => (
          <option key={token.id} value={token.id}>
            {token.label}
          </option>
        ))}
      </Field>
    </div>
  );
}
