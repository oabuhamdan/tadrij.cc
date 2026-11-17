/**
 * CSS rules (spec feature 3): colours only through tokens (`color-no-hex` outside tokens.css),
 * logical properties, values and units only, so the layout mirrors in RTL.
 */
export default {
  extends: ["stylelint-config-standard", "stylelint-plugin-logical-css/configs/recommended"],
  rules: {
    "color-no-hex": true,
    "color-named": "never",
    // CSS Modules class names are camelCase (`styles.pageTitle`).
    "selector-class-pattern": null,
  },
  overrides: [
    {
      files: ["**/design-system/tokens.css"],
      rules: { "color-no-hex": null, "color-hex-length": null },
    },
  ],
};
