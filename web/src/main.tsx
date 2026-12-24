import "@fontsource-variable/ibm-plex-sans";
import { render } from "preact";
import { startAnalytics } from "./analytics";
import { App, loadPdf } from "./App";
import "./styles.css";

render(<App />, document.getElementById("app")!);
startAnalytics();
// If this fails, the button tries again and shows the error
addEventListener("load", () => loadPdf().catch(() => {}));
