import { useContext } from "react";
import { ToastContext, type ToastApi } from "./toastContext";

/** `show({message, action?, durationMs?})` and `dismiss()`; needs `ToastProvider` above. */
export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (api === null) throw new Error("useToast needs a ToastProvider above it (src/app/App.tsx)");
  return api;
}
