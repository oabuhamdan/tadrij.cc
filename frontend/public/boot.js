/* Runs before the app: applies the stored language to <html lang dir> so the page never
   flashes in the wrong direction. Mirrors src/i18n/language.ts (key "masar.lang", default ar). */
(function () {
  var lang = "ar";
  try {
    var stored = window.localStorage.getItem("masar.lang");
    if (stored === "ar" || stored === "en") lang = stored;
  } catch {
    /* storage blocked: keep the default */
  }
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
})();
