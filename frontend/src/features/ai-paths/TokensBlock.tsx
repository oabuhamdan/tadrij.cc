/** "Tokens": issue a token for a model's client, list them with their status, revoke one. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { EmptyState, ErrorState, LoadingState, Button, Tag } from "../../design-system";
import { toDate } from "../../clock/clockSource";
import { formatDayMonthYear } from "../../clock/format";
import { useTimeZone } from "../../clock/hooks";
import { useLanguage } from "../../i18n/useLanguage";
import { NewTokenModal } from "./NewTokenModal";
import { RevokeModal } from "./RevokeModal";
import { SecretModal } from "./SecretModal";
import styles from "./AiPathsPage.module.css";
import { type Scope, scopeName } from "./scopes";
import { type AiToken, useAiTokens } from "./useAiTokens";

const STATUS_TONE = { active: "level", expired: "soon", revoked: "soon" } as const;

/** A token's scopes in words; a token issued before scopes existed has Create. */
export function ScopeTags({ scopes }: { scopes: readonly Scope[] }) {
  const { t } = useTranslation("ai-paths");
  return (
    <span className={styles.scopeTags}>
      {scopes.map((scope) => (
        <Tag key={scope} tone="owner">
          {t(`scopes.${scopeName(scope)}.tag`)}
        </Tag>
      ))}
    </span>
  );
}

/** One token row; only an active token can be revoked. */
function TokenRow({ token, onRevoke }: { token: AiToken; onRevoke: (token: AiToken) => void }) {
  const { t } = useTranslation("ai-paths");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const day = (iso: string) => formatDayMonthYear(toDate(Date.parse(iso)), lang, zone);
  return (
    <li className={styles.tokenRow}>
      <div className={styles.text}>
        <strong className={styles.name}>{token.label}</strong>
        <span className={styles.meta}>
          <bdi dir="ltr" className={styles.prefix}>
            {token.prefix}
          </bdi>
        </span>
        <span className={styles.meta}>{t("tokens.row.issuedBy", { name: token.issued_by })}</span>
        <span className={styles.meta}>{t("tokens.row.expires", { date: day(token.expires_at) })}</span>
        <span className={styles.meta}>{token.last_used_at ? t("tokens.row.lastUsed", { date: day(token.last_used_at) }) : t("tokens.row.neverUsed")}</span>
      </div>
      <ScopeTags scopes={token.scopes} />
      <Tag tone={STATUS_TONE[token.status]}>{t(`tokens.status.${token.status}`)}</Tag>
      {token.status === "active" ? (
        <Button variant="secondary" size="sm" onClick={() => onRevoke(token)} aria-label={t("tokens.row.revokeNamed", { label: token.label })}>
          {t("tokens.row.revoke")}
        </Button>
      ) : null}
    </li>
  );
}

/** The block; "New token" is off while the switch is off, and enables as soon as the setting changes. */
export function TokensBlock({ enabled }: { enabled: boolean }) {
  const { t } = useTranslation("ai-paths");
  const query = useAiTokens(true);
  const [creating, setCreating] = useState(false);
  const [issued, setIssued] = useState<{ secret: string; scopes: Scope[] } | null>(null);
  const [revoking, setRevoking] = useState<AiToken | null>(null);
  const tokens = query.data?.items ?? [];

  return (
    <section className={styles.card} aria-labelledby="ai-tokens">
      <div className={styles.row}>
        <h2 id="ai-tokens" className={`${styles.heading} ${styles.text}`}>
          {t("tokens.title")}
        </h2>
        <Button onClick={() => setCreating(true)} disabled={!enabled} aria-describedby={enabled ? undefined : "ai-tokens-off"}>
          {t("tokens.new.open")}
        </Button>
      </div>
      {enabled ? null : (
        <p id="ai-tokens-off" className={styles.meta}>
          {t("tokens.offHint")}
        </p>
      )}
      {query.isError ? (
        <ErrorState title={t("tokens.error.title")} body={t("tokens.error.body")} onRetry={() => void query.refetch()} />
      ) : !query.data ? (
        <LoadingState />
      ) : tokens.length === 0 ? (
        <EmptyState title={t("tokens.empty.title")} body={t("tokens.empty.body")} headingLevel={3} />
      ) : (
        <ul className={styles.tokenList}>
          {tokens.map((token) => (
            <TokenRow key={token.id} token={token} onRevoke={setRevoking} />
          ))}
        </ul>
      )}
      <NewTokenModal
        open={creating}
        onClose={() => setCreating(false)}
        onIssued={(secret, scopes) => {
          setCreating(false);
          setIssued({ secret, scopes });
        }}
      />
      <SecretModal issued={issued} onClose={() => setIssued(null)} />
      <RevokeModal token={revoking} onClose={() => setRevoking(null)} />
    </section>
  );
}
