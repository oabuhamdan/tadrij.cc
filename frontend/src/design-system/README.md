# design-system (shared, owned by roadmap items 1 and 2)

- `tokens.css`: colours, type scale and motion from the design system board (`project/Main.dc.html`, version noted in the file). The only file allowed raw colour values; everything else uses `var(--…)`.
- `base.css`: page background and text, focus ring, `.visually-hidden`, and `prefers-reduced-motion: reduce` turning off animations and transitions everywhere.

Component styles are CSS Modules (`Thing.module.css`) using tokens and logical properties only (Stylelint). Item 2 adds fonts, the full token set and base components.
