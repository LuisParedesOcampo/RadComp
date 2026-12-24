# RadComp web (prototype)

Re-irradiation mode of RadComp as a static web app: TypeScript, Preact and Vite. All calculations run in the browser. For educational and research use only; not a medical device.

Not included yet: Standard Comparison and the PDF report. Case files (JSON) are interchangeable with the Streamlit app.

## Run

```bash
cd web
npm install
npm run dev      # local server
npm test         # tests
npm run build    # production files in web/dist
```

## Agreement with the Python version

`scripts/export_reference.py` exports data and results from the Python code, and the web tests compare against them:

- `src/data/clinical-data.json`: organs, constraints and texts, taken from `clinical_data.py`. Do not edit it by hand.
- `tests/fixtures/radcalc.json`: results of `radcalc.py` (600 BED/EQD2 and 600 maximum-dose calculations, 400 multi-course cases).
- `tests/fixtures/app.json`: values displayed by the Streamlit app for 160 cases covering every organ, compared as displayed.

After changing `radcalc.py`, `clinical_data.py` or `main.py`, run this from the repository root and commit the result. GitHub Actions fails if the files are out of date.

```bash
python web/scripts/export_reference.py
```

## Deploy on Cloudflare Pages

In the Cloudflare dashboard, open **Workers & Pages**, create a **Pages** application, import this Git repository and set:

| Setting | Value |
| :--- | :--- |
| Production branch | `main` |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Root directory (advanced) | `web` |

Every push to `main` then publishes the site. The donation button appears once `DONATION_URL` is set in `src/config.ts`.
