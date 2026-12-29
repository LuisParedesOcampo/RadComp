/** The text that search engines and AI assistants read without running JavaScript. */
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { constraints, limitText, normalLimitText, recoveryGuide, recoveryText } from "../src/clinical";
import { ANALYTICS_HOST, SITE_URL, RADRESUME_URL, SLICER_EXTENSION_URL } from "../src/config";
import { biologyCalculation } from "../src/radcalc";
import { staticPage, structuredData } from "../src/static-page";

const read = (name: string) => readFileSync(new URL(`../${name}`, import.meta.url), "utf8");

test("lists every cumulative limit", () => {
  for (const [organ, c] of Object.entries(constraints)) {
    expect(staticPage).toContain(`<td>${limitText(c!)}</td>` +
      `<td>${c!.evidence}</td><td class="date">${c!.reviewed}</td>`);
    expect(staticPage).toContain(`<th scope="row">${organ}</th><td>${normalLimitText(c!)}`);
  }
});

test("lists the recovery guide of every organ", () => {
  for (const [organ, guide] of Object.entries(recoveryGuide)) {
    expect(staticPage).toContain(`<th scope="row">${organ}</th><td>${recoveryText(guide!)}</td>` +
      `<td>${guide!.evidence}</td><td>${guide!.michigan ?? "Not included"}</td>`);
  }
});

test("the worked example matches the calculator", () => {
  const { bed, eqd2 } = biologyCalculation(30, 10, 2);
  expect(staticPage).toContain(`30 Gy in 10 fractions with α/β = 2 Gy is a BED of ${bed} Gy and an EQD2 of ${eqd2} Gy`);
});

test("links to the sister tools", () => {
  expect(staticPage).toContain(`<a href="${RADRESUME_URL}"`);
  expect(staticPage).toContain(`<a href="${SLICER_EXTENSION_URL}"`);
});

test("keeps the disclaimer", () => {
  expect(staticPage).toContain("RadComp is not a medical device");
});

test("structured data is valid JSON and cannot close its script tag", () => {
  expect(JSON.parse(structuredData).url).toBe(SITE_URL);
  expect(structuredData).not.toContain("</");
});

test("index.html, robots.txt and sitemap.xml use the published address", () => {
  const html = read("index.html");
  expect(html).toContain(`<link rel="canonical" href="${SITE_URL}" />`);
  expect(html).toContain("<!-- static-page -->");
  expect(html).toContain("<!-- structured-data -->");
  expect(read("public/robots.txt")).toContain(`Sitemap: ${SITE_URL}sitemap.xml`);
  expect(read("public/sitemap.xml")).toContain(`<loc>${SITE_URL}</loc>`);
  for (const [, host] of html.matchAll(/https:\/\/([^/"]+)/g)) expect(host).toBe(ANALYTICS_HOST);
});
