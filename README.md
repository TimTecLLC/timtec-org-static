# TimTec LLC — GitHub Pages site

Static marketing site for [TimTec LLC](https://www.timtec.org/): screening compounds, building blocks, and pre-designed libraries.

**Public site:** https://www.timtec.org/ is this repository on GitHub Pages (`CNAME` = `www.timtec.org`). Do not remove that `CNAME`.

`https://timtec.org/` (no www) still points at the old IONOS address `217.160.0.175`. HTTPS there fails with a TLS internal error, and HTTP returns nginx 404. This repo cannot change that DNS. The registrar fix is in [docs/MIGRATION-IONOS.md](docs/MIGRATION-IONOS.md): point the apex at GitHub Pages, or redirect the apex to `https://www.timtec.org/`.

The github.io project URL redirects to www while the custom domain is attached.

The IONOS MyWebsite stays **published as rollback** — do not delete or unpublish it. DNS is changed in the IONOS registrar panel, not from this repo. Cutover plan and rollback A/AAAA values: **[docs/MIGRATION-IONOS.md](docs/MIGRATION-IONOS.md)**.

Do **not** change [TimTecLLC/remodelingsupplier-us](https://github.com/TimTecLLC/remodelingsupplier-us).

## URLs

| Host | Role |
| --- | --- |
| https://www.timtec.org/ | Live site (GitHub Pages) |
| https://timtecllc.github.io/timtec-org-static/ | Redirects to www while the custom domain is attached |
| https://timtec.org/ | Apex still on old IONOS DNS; TLS fails until the registrar is updated |

`SITE_URL` follows the current host at runtime (`github.io`, `www.timtec.org`, or localhost). Static HTML defaults to `https://www.timtec.org`.

Corrected `timtec.net` → `www.timtec.org` 301 map: **[docs/timtec-net-to-org-redirects.md](docs/timtec-net-to-org-redirects.md)**. Apache rules for the **timtec.net host only**: **[docs/htaccess-timtec.net.txt](docs/htaccess-timtec.net.txt)** (not GitHub Pages). Old IONOS slugs on this site use HTML redirect stubs and are omitted from `sitemap.xml`.

Locally:

```bash
python3 -m http.server 8080
```

Then open http://127.0.0.1:8080/

## GitHub Pages

1. **Settings → Pages** → Deploy from a branch → `main`, folder `/` (root).
2. Keep the custom domain as `www.timtec.org`. The root `CNAME` file is already committed for that host.
3. Do not point the apex at GitHub from this repo. Apex DNS is an IONOS registrar change. See [docs/MIGRATION-IONOS.md](docs/MIGRATION-IONOS.md).

## Brand and NAP

| Field | Value |
| --- | --- |
| Legal name | TimTec LLC |
| Address | 1950 East Irlo Bronson Memorial Highway Suite 301, Kissimmee, FL 34744 (Orlando area) |
| Phone | 302-292-8500 |
| Fax | 302-292-8520 |
| Email | timtec@timtec.org |
| Orders | orders@timtec.org |
| Billing | ledger@timtec.org |
| Facebook | [TimTecActiMol](https://www.facebook.com/TimTecActiMol) |
| X | [TimTecMolecules](https://x.com/TimTecMolecules) |

Edit the same fields in `js/config.js` if they change. Header has **no** social row; social links are in the footer only.

## External tools (open in a new tab)

| Tool | URL |
| --- | --- |
| Customer Portal | https://portal.timtec.org |
| TT-BOT | https://bot.timtec.org/ |
| Structure Search | https://structure.timtec.org/structure |
| ID / SMILES | https://structure.timtec.org/search |
| SDS | https://structure.timtec.org/msds |
| CoA | https://structure.timtec.org/coa |

Homepage: a compound lookup form above the catalog tools sends one TimTec ID or SMILES to `https://structure.timtec.org/search/single?q=` (Single ID lookup reads `q` and runs the search). List Search (`/` and `/search`) and Structure Search (`/structure`) do not read a query from the URL. CAS, draw, and file upload are not offered on the homepage form. Structure Search, Compound Management, ID/SMILES, CoA, TT-BOT, and SDS stay as one compact row of uniquely colored tool buttons on desktop (six-across from 1100px), wrapping two-across on smaller screens. Compound Management opens the homepage inquiry form with that topic preselected (`?topic=compound-management#inquiry`). Other catalog-tool pages keep Structure Search as the full-width primary button, then ID/SMILES, CoA, TT-BOT, and SDS (2×2 on small screens, 4-across from 800px; max-width 720px).

## Site map (public)

| Path | Page |
| --- | --- |
| `/` | Home |
| `/r-and-d-chemicals/` | R&D chemicals + catalog-tool links |
| `/screening-collections/` | Library hub |
| `/screening-collections/npl-800/` | NPL-800 |
| `/screening-collections/apexscreen/` | ApexScreen-5040 |
| `/screening-collections/actiglobe-50k/` | ActiGlobe-50K |
| `/screening-collections/actiprobe-10k/` | ActiProbe-10K |
| `/screening-collections/ms-10000/` | MS-10000 diversity library |
| `/screening-collections/ndl-3040/` | NDL-3040 |
| `/screening-collections/fl-500/` | FL-500 |
| `/screening-collections/fbl/` | FBL-3200 fragment-based library |
| `/screening-collections/mac-15000/` | MAC-15000 macrocycle screening collection |
| `/screening-collections/actitarg-g/` | ActiTarg-G GPCR ligands |
| `/screening-collections/actitarg-k/` | ActiTarg-K kinase modulators |
| `/screening-collections/actitarg-p/` | ActiTarg-P protease inhibitors |
| `/screening-collections/actitarg-s/` | ActiTarg-S serine proteinase inhibitors |
| `/screening-collections/actitarg-i/` | ActiTarg-I potassium-channel modulators |
| `/screening-collections/actitarg-n/` | ActiTarg-N nuclear-receptor ligands |
| `/screening-collections/actitarg-h/` | ActiTarg-H HDAC inhibitors |
| `/screening-collections/actitarg-cns/` | ActiTarg-CNS CNS modulators |
| `/services/` | Synthesis, plating, management, cheminformatics |
| `/contact/` | NAP, EIN/DUNS/UEI/CAGE, inquiry form |
| `/about/` | Company history (Kissimmee / Orlando) |
| `/our-customers/` | Selected customer logos in a running strip, plus a crawlable name list |
| `/faq/` | Ordering, freight, formats |
| `/network/` | Published customer / partner figures |
| `/terms/` | Terms of Sale |
| `/privacy/` | How TimTec handles contact and order information |
| `/news/` | Industry news headlines. Each item links to the publisher. |
| `/news/cited-in-research/` | Papers that used TimTec libraries, after review |
| `/news/cited-in-research/evidence-map/` | Literature evidence map (40 papers) and CSV download |

Public pages include unique title, description, keywords, canonical (`https://www.timtec.org/...`), Open Graph / Twitter tags, and Organization JSON-LD. `robots.txt` and `sitemap.xml` use www.timtec.org URLs.

## News

`/news/` is Industry News. `.github/workflows/industry-news.yml` fetches the verified publisher feeds every 6 hours (and on `workflow_dispatch`), keeps the newest 40 headlines, and commits `data/industry-news.json`, `news/index.html`, and the sitemap only when the headlines change. One failed feed does not remove the others. The page shows the headline, source, date, and a short excerpt, and links to the publisher.

`/news/cited-in-research/` lists only entries in `data/cited-research.json` whose `status` is `published`. `.github/workflows/cited-research.yml` searches Europe PMC for the word TimTec once a week and opens a pull request of new `draft` entries. It does not publish them. To publish one, set `status` to `published`, write `summary`, set `collections`, and merge. `.github/workflows/render-cited-research.yml` then rebuilds the public pages. That rebuild keeps `news/cited-in-research/evidence-map/` and puts the evidence-map card back at the top of the hub.

`/news/cited-in-research/evidence-map/` is the literature evidence map. Regenerate it from that directory with `python3 build.py` (`data.json` beside the script). The page uses the site header and local stylesheets only: no analytics script and no remote fonts. Paper links go to doi.org.

## Design variants (internal)

The public default is **Lab Teal** (`localStorage` key `timtec-theme-v2`). Comparison themes remain in the repo for review. They are **not** linked from the public header or footer. `/themes/` is `noindex` and disallowed in `robots.txt`.

| Theme | Query | Launcher |
| --- | --- | --- |
| Lab Teal (default) | `?theme=lab-teal` | /themes/lab-teal/ |
| Classic | `?theme=classic` | /themes/classic/ |
| Pharma Navy | `?theme=pharma-navy` | /themes/pharma-navy/ |
| Clean Air | `?theme=clean-air` | /themes/clean-air/ |

Themes are CSS custom properties on `<html data-theme="…">` (`css/themes/*.css`); pages are not duplicated.

## Forms

The home and contact inquiry forms POST JSON, or multipart when a structure file is attached, to `https://structure.timtec.org/api/inquiry`. If that request fails, the form shows the mailto link to timtec@timtec.org. A hidden `website` field is a honeypot. Accepted files are .sdf, .mol, .smi, .csv, and .xlsx, up to 10 MB.

## Deploy (GitHub Pages)

`.nojekyll` is present so GitHub does not run Jekyll. Optional workflow: `.github/workflows/pages.yml` (GitHub Actions source). Prefer the simpler **branch / root** setting above.

## About

TimTec LLC — screening compounds and building blocks, Kissimmee / Orlando, Florida.
