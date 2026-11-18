/** Build flag for the design preview: "1" in `make dev` and `make e2e`, unset in production. */
interface ImportMetaEnv {
  readonly VITE_DESIGN_PREVIEW?: string;
}
