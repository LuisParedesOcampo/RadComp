import { ANALYTICS_HOST, ANALYTICS_ID } from "./config";

/**
 * Counts visits with Google Analytics, on the published site only: previews, forks and
 * local runs are not counted. Never pass it anything entered in the form.
 */
export function startAnalytics() {
  if (!ANALYTICS_ID || location.hostname !== ANALYTICS_HOST) return;
  const layer: unknown[] = ((window as unknown as { dataLayer?: unknown[] }).dataLayer ??= []);
  // gtag.js only reads `arguments` objects, not arrays
  const gtag: (...args: unknown[]) => void = function () {
    layer.push(arguments);
  };
  gtag("js", new Date());
  gtag("config", ANALYTICS_ID);
  const script = document.createElement("script");
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${ANALYTICS_ID}`;
  document.head.append(script);
}
