/** Chooses which owned path a panel page shows; drawn only when the account owns more than one. */
import { useTranslation } from "react-i18next";
import { Field } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import type { OwnedPath } from "./useOwnerPaths";

interface PathPickerProps {
  paths: readonly OwnedPath[];
  selected: string;
  onSelect: (slug: string) => void;
}

function PathOption({ path }: { path: OwnedPath }) {
  return <option value={path.slug}>{useLocalized(path.title)}</option>;
}

export function PathPicker({ paths, selected, onSelect }: PathPickerProps) {
  const { t } = useTranslation("owner-panel");
  if (paths.length < 2) return null;
  return (
    <Field
      as="select"
      label={t("picker.label")}
      value={selected}
      onChange={(event) => {
        onSelect(event.target.value);
      }}
    >
      {paths.map((path) => (
        <PathOption key={path.slug} path={path} />
      ))}
    </Field>
  );
}
