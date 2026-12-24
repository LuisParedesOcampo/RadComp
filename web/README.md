# RadComp web app

https://radcomp.reirradiation.workers.dev/

RadComp as a static web app, with Re-irradiation and Standard Comparison modes: TypeScript, Preact and Vite. All calculations run in the browser. For educational and research use only; not a medical device.

Case files (JSON) are interchangeable with the Streamlit app.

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
- `src/references.ts`: link to the paper of each limit, written by hand. A test fails if a limit in `clinical_data.py` has no link.
- `tests/fixtures/radcalc.json`: results of `radcalc.py` (600 BED/EQD2 and 600 maximum-dose calculations, 400 multi-course cases).
- `tests/fixtures/app.json`: values displayed by the Streamlit app for 160 re-irradiation and 56 comparison cases covering every organ, compared as displayed, and every text of its PDF report.

After changing `radcalc.py`, `clinical_data.py` or `main.py`, run this from the repository root and commit the result. GitHub Actions fails if the files are out of date.

```bash
python web/scripts/export_reference.py
```

## Deploy on Cloudflare

The site is published at https://radcomp.reirradiation.workers.dev/ by the Cloudflare Worker `radcomp`, connected to this repository. `wrangler.jsonc`, in the repository root, tells Cloudflare how to build `web/` and to serve `web/dist` as static files. The default settings of the Worker's build (**Settings > Build**) are enough: root directory empty (or `web`), no build command, deploy command `npx wrangler deploy`.

Every push to `main` publishes the site. The donation button appears once `DONATION_URL` is set in `src/config.ts`.

Visits to the published address are counted with Google Analytics (`ANALYTICS_ID` and `ANALYTICS_HOST` in the same file). Previews, forks and local runs are not counted, and nothing entered in the form is sent.

## Security

`public/_headers` sets the security headers. The page can only load code from itself and Google Analytics, and can only connect to them, so adding any other external service requires adding its address there. Everything in `web/` is public once published, including the Analytics measurement ID, which is not a secret. Never put a password or a private key in it.
