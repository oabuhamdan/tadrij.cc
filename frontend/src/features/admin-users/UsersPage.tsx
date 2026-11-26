/** Users and roles (A02): searchable, role-filtered directory of accounts, admin panel only. */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, usePageTitle } from "../../app/shell";
import { Alert, Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { InviteTrainerModal } from "./InviteTrainerModal";
import { UsersTable } from "./UsersTable";
import { UsersToolbar } from "./UsersToolbar";
import styles from "./UsersPage.module.css";
import { ROLE_FILTERS, useAdminUsers, type RoleFilter } from "./useAdminUsers";

const SEARCH_DELAY_MS = 300;

/** The `?role=` value, or "all" when missing or unknown. */
function roleParam(value: string | null): RoleFilter {
  return ROLE_FILTERS.find((role) => role === value) ?? "all";
}

export function UsersPage() {
  const { t } = useTranslation();
  usePageTitle(t("admin-users:users.title"));
  return (
    <PanelLayout
      panel="admin"
      active="users"
      back={{ to: "/admin", label: t("admin-users:users.back") }}
      crumb={t("admin-users:users.title")}
    >
      <Directory />
    </PanelLayout>
  );
}

/** Only rendered for an admin (the panel guard stands in front), so the request is never made for anyone else. */
function Directory() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const role = roleParam(params.get("role"));
  const [typed, setTyped] = useState(q);
  const [inviting, setInviting] = useState(false);

  // A search typed in the box is applied to the address after a short pause.
  useEffect(() => {
    const trimmed = typed.trim();
    if (trimmed === q) return;
    const timer = window.setTimeout(() => {
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous);
          if (trimmed) next.set("q", trimmed);
          else next.delete("q");
          return next;
        },
        { replace: true },
      );
    }, SEARCH_DELAY_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [typed, q, setParams]);

  const chooseRole = (next: RoleFilter) => {
    setParams((previous) => {
      const merged = new URLSearchParams(previous);
      if (next === "all") merged.delete("role");
      else merged.set("role", next);
      return merged;
    });
  };
  const clearFilters = () => {
    setTyped("");
    setParams({});
  };

  const query = useAdminUsers(q, role);
  const counts = query.data?.pages[0]?.counts ?? null;

  return (
    <div className={styles.page}>
      <div className={styles.head}>
        <div>
          <h1 className={styles.title}>{t("admin-users:users.title")}</h1>
          <p className={styles.lead}>{t("admin-users:users.subtitle")}</p>
        </div>
        <Button size="md" onClick={() => setInviting(true)}>
          {t("admin-users:invite.open")}
        </Button>
      </div>
      <InviteTrainerModal open={inviting} onClose={() => setInviting(false)} />
      <UsersToolbar search={typed} onSearch={setTyped} role={role} onRole={chooseRole} counts={counts} />
      <Results query={query} onClear={clearFilters} />
      <span className={styles.hint}>{t("admin-users:users.hint")}</span>
    </div>
  );
}

/** The table and its loading, error, empty and "show more" states. */
function Results({ query, onClear }: { query: ReturnType<typeof useAdminUsers>; onClear: () => void }) {
  const { t } = useTranslation();
  if (query.isPending) return <LoadingState label={t("admin-users:users.loading")} />;
  if (query.isError && !query.data) {
    return (
      <ErrorState
        title={t("admin-users:users.error.title")}
        body={t("admin-users:users.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const users = query.data?.pages.flatMap((page) => page.items) ?? [];
  if (users.length === 0) {
    return (
      <EmptyState
        illustration="trail"
        title={t("admin-users:users.empty.title")}
        body={t("admin-users:users.empty.body")}
        primaryAction={<Button onClick={onClear}>{t("admin-users:users.empty.clear")}</Button>}
      />
    );
  }
  return (
    <>
      <div aria-busy={query.isPlaceholderData} className={query.isPlaceholderData ? styles.stale : undefined}>
        <UsersTable users={users} />
      </div>
      {query.isFetchNextPageError ? (
        <Alert
          tone="error"
          title={t("admin-users:users.moreError")}
          action={
            <Button size="sm" variant="secondary" onClick={() => void query.fetchNextPage()}>
              {t("design-system:retry")}
            </Button>
          }
        />
      ) : null}
      {query.hasNextPage && !query.isFetchNextPageError ? (
        <div className={styles.more}>
          <Button
            variant="secondary"
            aria-busy={query.isFetchingNextPage}
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("admin-users:users.more")}
          </Button>
        </div>
      ) : null}
    </>
  );
}
