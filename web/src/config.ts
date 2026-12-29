/** Page to receive donations (e.g. Ko-fi). While it is empty, no button is shown. */
export const DONATION_URL = "";

/** Google Analytics measurement ID, the same one as the Streamlit app. Empty: no analytics. */
export const ANALYTICS_ID = "G-TBM6ZHBEQF";

/** The only address where visits are counted. */
export const ANALYTICS_HOST = "radcomp.reirradiation.workers.dev";

/** Published address. It is also written in index.html, public/robots.txt and public/sitemap.xml. */
export const SITE_URL = `https://${ANALYTICS_HOST}/`;

/** Sister tool: dose compensation after an unscheduled treatment interruption. */
export const RADRESUME_URL = "https://radresume.pages.dev/";

/** Sister tool: extension of 3D Slicer for voxel-by-voxel dose accumulation with DVH. */
export const SLICER_EXTENSION_URL = "https://github.com/LuisParedesOcampo/SlicerRadReirradiation";

export const REPOSITORY_URL = "https://github.com/LuisParedesOcampo/RadComp";

/**
 * One identity color per course, shared by its card and its chart segment. Same as
 * COURSE_COLORS in main.py: green, amber and red are reserved for the traffic light.
 */
export const COURSE_COLORS = ["#4b78ff", "#a50f87", "#4ba5d2", "#693cc3", "#b478f0", "#0069a5"];
