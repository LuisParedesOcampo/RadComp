import "@fontsource-variable/ibm-plex-sans";
import { render } from "preact";
import { startAnalytics } from "./analytics";
import { App } from "./App";
import "./styles.css";

render(<App />, document.getElementById("app")!);
startAnalytics();
