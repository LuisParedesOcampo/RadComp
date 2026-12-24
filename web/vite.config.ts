import { defineConfig } from "vite";

export default defineConfig({
  // Preact's JSX runtime, no plugin needed
  oxc: { jsx: { runtime: "automatic", importSource: "preact" } },
});
