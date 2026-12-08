/** "What may this model do?": the scope checkboxes of the issue dialog, with the reach option indented under them. */
import { useTranslation } from "react-i18next";
import { Alert } from "../../design-system";
import styles from "./AiPathsPage.module.css";
import { type Scope, SCOPES, needsWarning, reachAllowed, scopeName } from "./scopes";

interface Props {
  value: Scope[];
  onChange: (value: Scope[]) => void;
  /** Inline message beside the chooser (nothing chosen, or the server's `fields.scopes`). */
  error?: string;
}

/** Controlled fieldset; unchecking both edit and publish clears reach, since reach would then do nothing. */
export function ScopeChooser({ value, onChange, error }: Props) {
  const { t } = useTranslation("ai-paths");
  const reachOn = reachAllowed(value);
  const toggle = (scope: Scope, checked: boolean) => {
    const next = checked ? [...value, scope] : value.filter((item) => item !== scope);
    onChange(reachAllowed(next) ? next : next.filter((item) => item !== "paths:all"));
  };
  return (
    <fieldset className={styles.scopes} aria-describedby={error ? "ai-scopes-error" : undefined}>
      <legend className={styles.scopesLegend}>{t("scopes.legend")}</legend>
      {SCOPES.map((scope) => {
        const name = scopeName(scope);
        const disabled = scope === "paths:all" && !reachOn;
        return (
          <div key={scope} className={`${styles.scope} ${scope === "paths:all" ? styles.scopeReach : ""}`}>
            <input id={`ai-scope-${name}`} type="checkbox" checked={value.includes(scope)} disabled={disabled} aria-describedby={`ai-scope-${name}-help`} onChange={(event) => toggle(scope, event.target.checked)} />
            <span>
              <label htmlFor={`ai-scope-${name}`} className={styles.name}>
                {t(`scopes.${name}.label`)}
              </label>
              <span id={`ai-scope-${name}-help`} className={styles.meta}>
                {t(`scopes.${name}.help`)}
              </span>
            </span>
          </div>
        );
      })}
      {error ? (
        <p id="ai-scopes-error" role="alert" className={styles.scopesError}>
          {error}
        </p>
      ) : null}
      {needsWarning(value) ? <Alert tone="warning" title={t("scopes.warning.title")}>{t(value.includes("paths:all") ? "scopes.warning.reach" : "scopes.warning.live")}</Alert> : null}
    </fieldset>
  );
}
