/* Runs before the app. The language is the address prefix (/en is English, anything else
   Arabic; mirrors src/features/seo/languagePrefix.ts), applied to <html lang dir> so the page
   never flashes in the wrong direction. A visitor whose stored language (key "tadrij.lang") is
   English and who opened an unprefixed address is sent to its /en twin first (ADR 0011). */
(function () {
  var path = window.location.pathname;
  var english = path === "/en" || path.indexOf("/en/") === 0;
  if (!english) {
    try {
      if (window.localStorage.getItem("tadrij.lang") === "en") {
        var twin = "/en" + (path === "/" ? "" : path);
        window.location.replace(twin + window.location.search + window.location.hash);
      }
    } catch {
      /* storage blocked: stay on the Arabic address */
    }
  }
  var lang = english ? "en" : "ar";
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
})();
