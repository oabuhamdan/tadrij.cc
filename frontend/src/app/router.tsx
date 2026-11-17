import { createBrowserRouter, type RouteObject } from "react-router";
import { collectRoutes, discoveredRouteModules, servesIndex } from "./featureRoutes";
import { HomePlaceholder } from "./HomePlaceholder";
import { NotFoundPage } from "./NotFoundPage";
import { RouteErrorPage } from "./RouteErrorPage";

/**
 * The route tree: every feature's routes under `/`, the placeholder home while no feature
 * serves `/` (item 8's landing replaces it without editing this file), and not-found last.
 */
export function appRoutes(): RouteObject[] {
  const featureRoutes = collectRoutes(discoveredRouteModules());
  const home: RouteObject[] = servesIndex(featureRoutes)
    ? []
    : [{ index: true, element: <HomePlaceholder /> }];
  return [
    {
      path: "/",
      errorElement: <RouteErrorPage />,
      children: [...home, ...featureRoutes, { path: "*", element: <NotFoundPage /> }],
    },
  ];
}

export function createAppRouter() {
  return createBrowserRouter(appRoutes());
}
