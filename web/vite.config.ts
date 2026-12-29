import { defineConfig, runnerImport } from "vite";

/** When this version was built. The open page compares its own with the published one (src/version.ts). */
const buildTime = Date.now();

export default defineConfig({
  define: { __BUILD_TIME__: buildTime },
  // Fixed names. For some minutes after publishing, Cloudflare can still serve the previous page, and
  // with a name for each version that page asked for files already deleted and opened blank.
  // "index-app" also matches what the pages published before this change look for to find a new version.
  build: {
    rolldownOptions: {
      output: {
        entryFileNames: "assets/index-app.js",
        chunkFileNames: "assets/[name].js",
        assetFileNames: "assets/[name][extname]",
      },
    },
  },
  // Preact's JSX runtime, no plugin needed
  oxc: { jsx: { runtime: "automatic", importSource: "preact" } },
  plugins: [{
    name: "build-time",
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "version.txt", source: String(buildTime) });
    },
  }, {
    name: "static-page",
    async transformIndexHtml(html) {
      const { module } = await runnerImport<typeof import("./src/static-page")>("./src/static-page.ts", { configFile: false });
      return html
        .replace("<!-- static-page -->", () => module.staticPage)
        .replace("<!-- structured-data -->", () => `<script type="application/ld+json">${module.structuredData}</script>`);
    },
  }],
});
