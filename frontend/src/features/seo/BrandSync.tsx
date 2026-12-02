/** Feeds the brand name from the API into every string's `{{brand}}`, and titles an untitled page. */
import { useEffect } from "react";
import { setBrandName } from "../../i18n/i18n";
import { useBrand } from "./useBrand";

/** Renders nothing; mounted once in the app root. */
export function BrandSync() {
  const brand = useBrand();
  useEffect(() => {
    setBrandName(brand.name);
  }, [brand.name]);
  useEffect(() => {
    // A page without its own title (the plain shell, a route that sets none) shows the brand.
    if (brand.settled && document.title === "") document.title = brand.name;
  }, [brand.settled, brand.name]);
  return null;
}
