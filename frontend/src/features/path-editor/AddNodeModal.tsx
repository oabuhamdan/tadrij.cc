/** The "add a topic, fork or milestone" dialog: a title in both languages and the node it comes after. */
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Button, Field, Modal } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AddNodeModal.module.css";
import { topicErrorKey } from "./topicErrors";
import {
  hasTitleErrors,
  newParentOptions,
  trimmedTitle,
  validateTitle,
  type EditorNode,
  type NodeKind,
} from "./topicRules";
import { useCreateTopic } from "./useTopicWrites";

interface AddNodeModalProps {
  /** The kind being added; null keeps the dialog closed. */
  kind: NodeKind | null;
  slug: string;
  nodes: readonly EditorNode[];
  /** The selected topic: the first choice of "Comes after". */
  suggestedParent: string | null;
  onClose: () => void;
  onCreated: (topicSlug: string) => void;
}

interface FormProps extends Omit<AddNodeModalProps, "kind"> {
  kind: NodeKind;
}

function AddNodeForm({ kind, slug, nodes, suggestedParent, onClose, onCreated }: FormProps) {
  const { t } = useTranslation("path-editor");
  const { lang } = useLanguage();
  const create = useCreateTopic(slug);
  const options = newParentOptions(nodes, kind);
  const firstTopic = nodes.length === 0;
  const preferred = options.find((node) => node.slug === suggestedParent) ?? options[0];
  const [parent, setParent] = useState(preferred?.slug ?? "");
  const [title, setTitle] = useState({ ar: "", en: "" });
  const [submitted, setSubmitted] = useState(false);
  const errors = submitted ? validateTitle(title) : {};
  const titleError = (field: "ar" | "en") => {
    const code = errors[field];
    return code ? t(`topic.titleErrors.${code}`) : undefined;
  };

  function submit(event: FormEvent): void {
    event.preventDefault();
    setSubmitted(true);
    if (hasTitleErrors(validateTitle(title))) return;
    create.mutate(
      { kind, title: trimmedTitle(title), comes_after: parent || null },
      { onSuccess: (node) => { onCreated(node.slug); } },
    );
  }

  return (
    <form className={styles.form} onSubmit={submit} noValidate>
      <Field
        label={t("topic.titleAr")}
        value={title.ar}
        dir="rtl"
        maxLength={200}
        autoComplete="off"
        error={titleError("ar")}
        onChange={(event) => { setTitle({ ...title, ar: event.target.value }); }}
      />
      <Field
        label={t("topic.titleEn")}
        value={title.en}
        dir="ltr"
        maxLength={200}
        autoComplete="off"
        error={titleError("en")}
        onChange={(event) => { setTitle({ ...title, en: event.target.value }); }}
      />
      <Field
        as="select"
        label={t("topic.comesAfter")}
        value={parent}
        disabled={firstTopic}
        onChange={(event) => { setParent(event.target.value); }}
      >
        {firstTopic ? <option value="">{t("topic.noneFirst")}</option> : null}
        {options.map((node) => (
          <option key={node.slug} value={node.slug}>
            {node.title[lang]}
          </option>
        ))}
      </Field>
      {create.isError ? (
        <p role="alert" className={styles.error}>
          {t(topicErrorKey(create.error))}
        </p>
      ) : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" disabled={create.isPending}>
          {t("map.add.submit")}
        </Button>
        <Button variant="secondary" size="md" onClick={onClose}>
          {t("map.add.cancel")}
        </Button>
      </div>
    </form>
  );
}

export function AddNodeModal({ kind, ...rest }: AddNodeModalProps) {
  const { t } = useTranslation("path-editor");
  return (
    <Modal open={kind !== null} onClose={rest.onClose} title={t(`map.add.title.${kind ?? "topic"}`)}>
      {kind ? <AddNodeForm kind={kind} {...rest} /> : null}
    </Modal>
  );
}
