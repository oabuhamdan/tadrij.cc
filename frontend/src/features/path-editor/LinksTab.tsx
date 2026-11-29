/**
 * O03 "Path links": add, edit, reorder and remove the community buttons shown at the top of the
 * visitor's map, with a live preview. Valid changes are saved 800 ms after the last edit.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Button } from "../../design-system";
import type { Localized } from "../../i18n/localized";
import { LinkRow, type LinkField } from "./LinkRow";
import {
  hasErrors,
  MAX_LINKS,
  serverErrorsByRow,
  validateLink,
  type LinkDraft,
  type LinkErrors,
} from "./linkRules";
import styles from "./LinksTab.module.css";
import { LinksPreview } from "./LinksPreview";
import { SaveStatus } from "./SaveStatus";
import type { EditorOverview } from "./usePathEditor";
import { useAutosave } from "./useAutosave";
import { useSaveLinks } from "./useSaveLinks";

/** A link being edited: a stable id for React and focus, the fields the owner has touched, the server's verdict. */
interface Row {
  id: number;
  link: LinkDraft;
  touched: ReadonlySet<LinkField>;
  server: LinkErrors;
}

interface Snapshot {
  ids: number[];
  links: LinkDraft[];
}

let lastRowId = 0;
const newRow = (link: LinkDraft, touched: LinkField[] = []): Row => ({
  id: ++lastRowId,
  link,
  touched: new Set(touched),
  server: {},
});

const FIELDS: LinkField[] = ["labelAr", "labelEn", "url"];

/** The client errors of the fields the owner has touched, replaced by the server's where it answered. */
function visibleErrors(row: Row): LinkErrors {
  const client = validateLink(row.link);
  const shown: LinkErrors = {};
  for (const field of FIELDS) {
    const code =
      row.server[field] ?? (row.touched.has(field) ? client[field] : undefined);
    if (code) shown[field] = code;
  }
  return shown;
}

interface LinksTabProps {
  slug: string;
  title: Localized;
  initial: EditorOverview["links"];
}

export function LinksTab({ slug, title, initial }: LinksTabProps) {
  const { t } = useTranslation("path-editor");
  const [rows, setRows] = useState<Row[]>(() =>
    initial.map((link) =>
      newRow({ kind: link.kind, label: link.label, url: link.url }),
    ),
  );
  const [focusId, setFocusId] = useState<number | null>(null);
  const saveLinks = useSaveLinks(slug);

  const showServerErrors = (
    ids: number[],
    fields: Readonly<Record<string, string>>,
  ): void => {
    const byRow = serverErrorsByRow(fields);
    setRows((current) =>
      current.map((row) => {
        const index = ids.indexOf(row.id);
        return index === -1 ? row : { ...row, server: byRow.get(index) ?? {} };
      }),
    );
  };

  const { state, schedule } = useAutosave<Snapshot>(async (snapshot) => {
    try {
      await saveLinks.mutateAsync(snapshot.links);
    } catch (error) {
      if (error instanceof ApiError && error.status === 422)
        showServerErrors(snapshot.ids, error.fields);
      throw error;
    }
  });

  function update(next: Row[]): void {
    setRows(next);
    schedule(
      { ids: next.map((row) => row.id), links: next.map((row) => row.link) },
      next.every((row) => !hasErrors(validateLink(row.link))),
    );
  }

  function change(
    id: number,
    link: LinkDraft,
    field: LinkField | "kind",
  ): void {
    update(
      rows.map((row) => {
        if (row.id !== id) return row;
        const touched = new Set(row.touched);
        touched.add(field === "kind" ? "url" : field);
        return { ...row, link, touched, server: {} };
      }),
    );
  }

  function blur(id: number, field: LinkField): void {
    setRows((current) =>
      current.map((row) =>
        row.id === id
          ? { ...row, touched: new Set(row.touched).add(field) }
          : row,
      ),
    );
  }

  function move(index: number, delta: -1 | 1): void {
    const target = index + delta;
    const next = rows.slice();
    const moved = next[index];
    const other = next[target];
    if (!moved || !other) return;
    next[index] = other;
    next[target] = moved;
    update(next);
  }

  function add(): void {
    const row = newRow({
      kind: "link",
      label: { ar: "", en: "" },
      url: "https://",
    });
    setFocusId(row.id);
    update([...rows, row]);
  }

  const full = rows.length >= MAX_LINKS;
  const previewLinks = rows.map((row) => row.link);
  return (
    <div className={styles.tab}>
      <div className={styles.intro}>
        <p className={styles.lead}>{t("links.lead")}</p>
        <Button
          size="lg"
          onClick={add}
          disabled={full}
          aria-describedby={full ? "links-full" : undefined}
        >
          {t("links.add")}
        </Button>
      </div>
      {full ? (
        <p id="links-full" className={styles.note}>
          {t("links.full", { max: MAX_LINKS })}
        </p>
      ) : null}
      <LinksPreview title={title} links={previewLinks} />
      <SaveStatus state={state} />
      {rows.length === 0 ? (
        <p className={styles.empty}>{t("links.empty")}</p>
      ) : (
        <ol className={styles.list} aria-label={t("links.listLabel")}>
          {rows.map((row, index) => (
            <LinkRow
              key={row.id}
              position={index + 1}
              total={rows.length}
              link={row.link}
              errors={visibleErrors(row)}
              id={row.id}
              focusFirst={row.id === focusId}
              onChange={(link, field) => {
                change(row.id, link, field);
              }}
              onBlur={(field) => {
                blur(row.id, field);
              }}
              onMove={(delta) => {
                move(index, delta);
              }}
              onRemove={() => {
                update(rows.filter((other) => other.id !== row.id));
              }}
            />
          ))}
        </ol>
      )}
    </div>
  );
}
