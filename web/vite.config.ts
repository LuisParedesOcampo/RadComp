import { defineConfig, runnerImport } from "vite";

export default defineConfig({
  // Preact's JSX runtime, no plugin needed
  oxc: { jsx: { runtime: "automatic", importSource: "preact" } },
  plugins: [{
    name: "static-page",
    async transformIndexHtml(html) {
      const { module } = await runnerImport<typeof import("./src/static-page")>("./src/static-page.ts", { configFile: false });
      return html
        .replace("<!-- static-page -->", () => module.staticPage)
        .replace("<!-- structured-data -->", () => `<script type="application/ld+json">${module.structuredData}</script>`);
    },
  }],
});
