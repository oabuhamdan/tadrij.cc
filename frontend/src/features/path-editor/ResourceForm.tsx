/** The detail form of one resource: kind, title, duration, main link, about, other links, steps (one per line), done-when and notes. Nothing is sent until "Save resource" and only when every field is valid; the server's field errors (`invalid_url`, `both_languages`, `url_not_allowed`) show on their fields until the field is edited. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Button, Field } from "../../design-system";
import type { AutosaveState } from "./autosave";
import { DeleteResourceButton } from "./DeleteResourceButton";
import { PairFields } from "./PairFields";
import styles from "./ResourceForm.module.css";
import { resourceErrorKey } from "./resourceErrors";
import { ResourceLinksEditor } from "./ResourceLinksEditor";
import {
  MAX_LENGTH,
  RESOURCE_KINDS,
  RESOURCE_LANGUAGES,
  resourceBody,
  serverErrorsOf,
  validateResource,
  type Pair,
  type ResourceDraft,
  type ResourceEdit,
  type ResourceErrors,
  type ResourceKind,
  type ResourceLanguage,
} from "./resourceRules";
import { SaveStatus } from "./SaveStatus";
import { MAX_STEP_LENGTH, MAX_STEPS } from "./stepLines";
import type { Depth } from "./levelRules";
import { useCreateResource, useReplaceResource } from "./useResourceWrites";

interface ResourceFormProps {
  slug: string;
  topic: string;
  depth: Depth;
  /** The stored resource, or null for one not saved yet. */
  stored: ResourceEdit | null;
  draft: ResourceDraft;
  /** Prefix of the field ids, unique per card. */
  idPrefix: string;
  onChange: (draft: ResourceDraft) => void;
  /** A new resource was created (its stored form). */
  onCreated: (resource: ResourceEdit) => void;
  /** A new resource the owner gives up before saving. */
  onDiscard: () => void;
}

/** The longest allowed text of a field key such as `about.ar` or `links.2.label.en`. */
function maxOf(key: string): number {
  if (key.startsWith("steps")) return MAX_STEP_LENGTH;
  if (key.startsWith("links")) return MAX_LENGTH.label;
  const field = key.split(".")[0] as keyof typeof MAX_LENGTH;
  return MAX_LENGTH[field];
}

export function ResourceForm({ slug, topic, depth, stored, draft, idPrefix, onChange, onCreated, onDiscard }: ResourceFormProps) {
  const { t } = useTranslation("path-editor");
  const create = useCreateResource(slug, topic, depth);
  const replace = useReplaceResource(slug, topic, depth, stored?.id ?? 0);
  const [touched, setTouched] = useState<ReadonlySet<string>>(new Set());
  const [attempted, setAttempted] = useState(false);
  const [server, setServer] = useState<ResourceErrors>({});
  const [status, setStatus] = useState<AutosaveState>("idle");
  const [refusal, setRefusal] = useState<unknown>(null);
  const client = validateResource(draft);
  const isProject = draft.kind === "project";

  const codeOf = (key: string): string | undefined =>
    server[key] ?? (attempted || touched.has(key) ? client[key] : undefined);
  const messageOf = (key: string): string | undefined => {
    const code = codeOf(key);
    if (!code) return undefined;
    return t([`resource.errors.field.${code}`, "resource.errors.field.invalid"], { max: maxOf(key) });
  };
  const pairErrors = (key: string) => ({ ar: messageOf(`${key}.ar`), en: messageOf(`${key}.en`) });
  const touch = (key: string) => { setTouched((current) => new Set(current).add(key)); };
  const touchPair = (key: string) => (lang: keyof Pair) => { touch(`${key}.${lang}`); };

  /** Applies an edit; the server's errors on the edited group no longer apply. */
  function edit(next: ResourceDraft, group: string): void {
    onChange(next);
    setStatus("idle");
    setServer((current) =>
      Object.fromEntries(Object.entries(current).filter(([key]) => !key.startsWith(group))),
    );
  }

  async function save(): Promise<void> {
    setAttempted(true);
    setRefusal(null);
    if (Object.keys(client).length > 0) {
      setStatus("blocked");
      return;
    }
    setStatus("saving");
    try {
      const body = resourceBody(draft);
      const saved = stored ? await replace.mutateAsync(body) : await create.mutateAsync(body);
      setServer({});
      setStatus("saved");
      if (!stored) onCreated(saved);
    } catch (error) {
      const fields = error instanceof ApiError ? serverErrorsOf(error.fields) : {};
      setServer(fields);
      setRefusal(Object.keys(fields).length === 0 ? error : null);
      setStatus(Object.keys(fields).length > 0 ? "blocked" : "failed");
    }
  }

  const stepsError = (lang: "ar" | "en") =>
    messageOf(`steps.${lang}`) ?? (lang === "ar" ? messageOf("steps") : undefined);

  return (
    <form
      className={styles.form}
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        void save();
      }}
    >
      <div className={styles.kind}>
        <Field
          as="select"
          id={`${idPrefix}-kind`}
          label={t("resource.kind.label")}
          value={draft.kind}
          onChange={(event) => { edit({ ...draft, kind: event.target.value as ResourceKind }, "url"); }}
        >
          {RESOURCE_KINDS.map((kind) => (
            <option key={kind} value={kind}>{t(`resource.kind.${kind}`)}</option>
          ))}
        </Field>
      </div>
      {isProject ? null : (
        <div className={styles.kind}>
          <Field
            as="select"
            id={`${idPrefix}-language`}
            label={t("resource.language.label")}
            hint={t("resource.language.hint")}
            value={draft.language}
            onChange={(event) => { edit({ ...draft, language: event.target.value as ResourceLanguage }, "language"); }}
          >
            {RESOURCE_LANGUAGES.map((language) => (
              <option key={language} value={language}>{t(`resource.language.${language}`)}</option>
            ))}
          </Field>
        </div>
      )}
      <PairFields
        label={t("resource.title.label")}
        id={`${idPrefix}-title`}
        value={draft.title}
        maxLength={MAX_LENGTH.title}
        errors={pairErrors("title")}
        onChange={(title) => { edit({ ...draft, title }, "title"); }}
        onTouch={touchPair("title")}
      />
      <PairFields
        label={t("resource.meta.label")}
        id={`${idPrefix}-meta`}
        value={draft.meta}
        hint={t("resource.meta.hint")}
        maxLength={MAX_LENGTH.meta}
        errors={pairErrors("meta")}
        onChange={(meta) => { edit({ ...draft, meta }, "meta"); }}
        onTouch={touchPair("meta")}
      />
      {isProject ? (
        <p className={styles.note}>{t("resource.url.projectNote")}</p>
      ) : (
        <Field
          id={`${idPrefix}-url`}
          label={t("resource.url.label")}
          hint={t("resource.url.hint")}
          value={draft.url}
          dir="ltr"
          inputMode="url"
          placeholder="https://"
          autoComplete="off"
          error={messageOf("url")}
          onChange={(event) => { edit({ ...draft, url: event.target.value }, "url"); }}
          onBlur={() => { touch("url"); }}
        />
      )}
      <PairFields
        label={t("resource.about.label")}
        id={`${idPrefix}-about`}
        multiline
        rows={3}
        value={draft.about}
        maxLength={MAX_LENGTH.about}
        errors={pairErrors("about")}
        onChange={(about) => { edit({ ...draft, about }, "about"); }}
        onTouch={touchPair("about")}
      />
      <ResourceLinksEditor
        idPrefix={idPrefix}
        links={draft.links}
        errorOf={messageOf}
        onChange={(links) => { edit({ ...draft, links }, "links"); }}
        onTouch={touch}
      />
      <div className={styles.steps}>
        <Field
          as="textarea"
          id={`${idPrefix}-steps-ar`}
          label={t("resource.steps.labelAr")}
          hint={t("resource.steps.hint", { max: MAX_STEPS })}
          rows={5}
          dir="rtl"
          value={draft.stepsAr}
          error={stepsError("ar")}
          onChange={(event) => { edit({ ...draft, stepsAr: event.target.value }, "steps"); }}
          onBlur={() => { touch("steps.ar"); touch("steps"); }}
        />
        <Field
          as="textarea"
          id={`${idPrefix}-steps-en`}
          label={t("resource.steps.labelEn")}
          rows={5}
          dir="ltr"
          value={draft.stepsEn}
          error={stepsError("en")}
          onChange={(event) => { edit({ ...draft, stepsEn: event.target.value }, "steps"); }}
          onBlur={() => { touch("steps.en"); touch("steps"); }}
        />
      </div>
      <PairFields
        label={t("resource.doneWhen.label")}
        id={`${idPrefix}-done`}
        value={draft.doneWhen}
        maxLength={MAX_LENGTH.done_when}
        errors={pairErrors("done_when")}
        onChange={(doneWhen) => { edit({ ...draft, doneWhen }, "done_when"); }}
        onTouch={touchPair("done_when")}
      />
      <PairFields
        label={t("resource.tip.label")}
        id={`${idPrefix}-tip`}
        multiline
        rows={2}
        value={draft.tip}
        hint={t("resource.tip.hint")}
        maxLength={MAX_LENGTH.tip}
        errors={pairErrors("tip")}
        onChange={(tip) => { edit({ ...draft, tip }, "tip"); }}
        onTouch={touchPair("tip")}
      />
      <div className={styles.actions}>
        <Button variant="primary" size="md" type="submit" disabled={status === "saving"}>
          {t("resource.save")}
        </Button>
        {stored ? (
          <DeleteResourceButton slug={slug} topic={topic} depth={depth} id={stored.id} title={draft.title[draft.title.ar ? "ar" : "en"] || t("resource.untitled")} />
        ) : (
          <Button variant="secondary" size="md" onClick={onDiscard}>
            {t("resource.discard")}
          </Button>
        )}
        <SaveStatus state={status} />
      </div>
      {refusal ? (
        <p role="alert" className={styles.error}>
          {t(resourceErrorKey(refusal))}
        </p>
      ) : null}
    </form>
  );
}
