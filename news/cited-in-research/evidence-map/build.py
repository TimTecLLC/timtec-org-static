#!/usr/bin/env python3
"""Build the literature evidence map page and CSV from data.json.

Run from this directory:

    python3 build.py

Writes index.html and timtec_literature_database.csv next to data.json.
The page uses the site header, nav, and footer. It does not load remote
fonts, the analytics script, or any script hosted on another origin.
DOI links are the only outbound links in the map itself.

Also reads register.json (papers listed in TimTec's Cited in Research index
that are not mapped above) and crosscheck.json (how the 40 mapped papers
relate to that index), and writes timtec_vendor_register.csv.
"""

from __future__ import annotations

import csv
import html
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from site_chrome import SITE, footer, header, json_ld, organization  # noqa: E402

PAPER_COUNT = 40
SONG_DOI = "10.3389/fcell.2021.665646"
PERKINS_DOI = "10.3390/biology3040645"
REGISTER_START = "<!--REGISTER-START-->"
REGISTER_END = "<!--REGISTER-END-->"

AREA_ORDER = [
    "Infectious disease",
    "Oncology",
    "Neuroscience",
    "Inflammation & immunology",
    "Cardiovascular & developmental",
    "Cardiovascular & haematology",
]
AREA_COLOR = {
    "Infectious disease": "#0f766e",
    "Oncology": "#6d28d9",
    "Neuroscience": "#1d4ed8",
    "Inflammation & immunology": "#c2410c",
    "Cardiovascular & developmental": "#be123c",
    "Cardiovascular & haematology": "#9d174d",
}

CSV_COLUMNS = [
    ("short", "Citation (short)"),
    ("authors", "Authors"),
    ("year", "Year"),
    ("journal", "Journal"),
    ("title", "Title"),
    ("doi", "DOI"),
    ("tier", "Evidence tier"),
    ("library", "TimTec library used"),
    ("libsize", "TimTec set size"),
    ("screened", "Total compounds screened"),
    ("hits_primary", "Primary hits"),
    ("hits_confirmed", "Confirmed hits"),
    ("assay", "Assay / screening method"),
    ("target", "Target protein or cellular assay"),
    ("tclass", "Target class"),
    ("area", "Therapeutic area"),
    ("subarea", "Sub-area"),
    ("structures", "Active hit structures"),
    ("notes", "Notes / limitations"),
    ("mode", "Screen mode"),
    ("conc", "Concentration"),
]

# Site chrome already links to these hosts. The map table may only use doi.org.
CHROME_HOSTS = (
    "https://doi.org/",
    "https://www.timtec.org/",
    "https://structure.timtec.org/",
    "https://timtec-customer-portal.onrender.com",
    "https://timtec-catalog-bot.onrender.com/",
    "https://www.facebook.com/TimTecActiMol",
    "https://x.com/TimTecMolecules",
    "mailto:",
    "tel:",
)


def load_papers() -> list[dict]:
    path = BASE / "data.json"
    papers = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(papers, list):
        raise SystemExit("data.json must be a list of papers")
    check_publication_rules(papers)
    return papers


def check_publication_rules(papers: list[dict]) -> None:
    """Fail the build if a blanked claim or the dropped row comes back."""
    by_id = {paper["id"]: paper for paper in papers}
    if len(papers) != PAPER_COUNT or set(by_id) != set(range(1, PAPER_COUNT + 1)):
        raise SystemExit(f"expected {PAPER_COUNT} papers with ids 1-{PAPER_COUNT}")

    song = by_id[38]
    song_blob = json.dumps(song, ensure_ascii=False)
    if song["doi"] != SONG_DOI or song["short"] != "Song 2021":
        raise SystemExit("row 38 short citation must be Song 2021")
    if song["authors"] != "Song YQ, Wu C, Wu KJ, Han QB, Miao XM, Ma DL, Leung CH" or song["year"] != 2021:
        raise SystemExit("row 38 authors must be the Crossref byline")
    if song["journal"] != "Front. Cell Dev. Biol.":
        raise SystemExit("row 38 journal must match original_data.json")
    for banned in ("Atatreh", "Compound 6", "compound 6", "5.61", "1.22", "580,000", "580000", "582474", "582,474"):
        if banned in song_blob:
            raise SystemExit(f"row 38 still contains an unsupported claim: {banned}")
    for key in ("hits_primary", "hits_confirmed", "screened", "timtec_n", "libsize", "structures"):
        if song.get(key) not in (None, ""):
            raise SystemExit(f"row 38 field {key} must stay blank")

    perkins = by_id[40]
    perkins_blob = json.dumps(perkins, ensure_ascii=False)
    if perkins["doi"] != PERKINS_DOI or perkins["short"] != "Perkins 2014":
        raise SystemExit("row 40 short citation must be Perkins 2014")
    if perkins["authors"] != "Perkins A, Phillips J, Kerkvliet N, Tanguay R, Perdew G, Kolluri S, Bisson W":
        raise SystemExit("row 40 authors must be the Crossref byline")
    if perkins["title"] != (
        "A Structural Switch between Agonist and Antagonist Bound Conformations "
        "for a Ligand-Optimized Model of the Human Aryl Hydrocarbon Receptor Ligand Binding Domain"
    ):
        raise SystemExit("row 40 title does not match the Perkins 2014 paper")
    if perkins.get("library") != "NPL (physical + virtual)":
        raise SystemExit("row 40 library must be kept")
    if "ST057529" in perkins_blob or "ST057529" in json.dumps(papers):
        raise SystemExit("ST057529 must not be published")
    for key in ("hits_primary", "hits_confirmed", "screened", "timtec_n", "libsize", "structures"):
        if perkins.get(key) not in (None, ""):
            raise SystemExit(f"row 40 field {key} must stay blank")
    if "benchmark" not in (perkins.get("notes") or "").lower():
        raise SystemExit("row 40 needs the benchmark note")

    robles = by_id[11]
    if robles["short"] != "Robles 2017" or not robles["authors"].startswith("Robles S"):
        raise SystemExit("row 11 must keep the verified first author")
    if robles.get("hits_primary") is not None or robles.get("hits_confirmed") is not None:
        raise SystemExit("row 11 hit counts must stay blank")
    if by_id[21]["short"] != "Holder 2007" or by_id[25]["short"] != "Peek 2014":
        raise SystemExit("rows 21 and 25 must stay on the map")


def write_csv(papers: list[dict]) -> None:
    path = BASE / "timtec_literature_database.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([label for _, label in CSV_COLUMNS])
        for paper in sorted(papers, key=lambda item: (item.get("area") or "", item.get("year") or 0)):
            row = []
            for key, _label in CSV_COLUMNS:
                value = paper.get(key)
                if key == "doi" and value:
                    value = "https://doi.org/" + str(value)
                row.append("" if value is None else value)
            writer.writerow(row)


def load_register() -> tuple[list[dict], dict]:
    register = json.loads((BASE / "register.json").read_text(encoding="utf-8"))
    cc = json.loads((BASE / "crosscheck.json").read_text(encoding="utf-8"))
    dois = [row["doi"].lower() for row in register]
    if len(set(dois)) != len(dois):
        raise SystemExit("register.json has a duplicate DOI")
    if any(not row["doi"] for row in register):
        raise SystemExit("register.json has a row without a DOI")
    if cc["n_register"] != len(register) + len(cc["in"]):
        raise SystemExit(
            f"crosscheck.json n_register ({cc['n_register']}) must equal register rows "
            f"({len(register)}) plus mapped papers found in the index ({len(cc['in'])})"
        )
    return register, cc


def write_register_csv(register: list[dict]) -> None:
    path = BASE / "timtec_vendor_register.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Title", "First author", "Journal", "Year", "DOI", "Collection named by vendor", "Vendor note"])
        for row in register:
            writer.writerow([
                row["title"], row["authors"], row["journal"], row["year"],
                "https://doi.org/" + row["doi"], row["coll"], row["vendornote"],
            ])


def _norm(text: str) -> str:
    text = (text or "").lower()
    text = "".join(ch if ch.isalnum() or ch == " " else " " for ch in text)
    return " ".join(text.split())


def register_row(row: dict) -> str:
    doi = html.escape(row["doi"], quote=True)
    title = html.escape(row["title"])
    meta = " · ".join(x for x in [html.escape(row["authors"] or ""), html.escape(row["journal"] or ""), str(row["year"] or "")] if x)
    tag = html.escape(row["coll"]) if row["coll"] else ""
    q = _norm(" ".join([row["title"], row["authors"] or "", row["journal"] or "", row["coll"] or ""]))
    return (
        # data-pubyear, not data-year: js/site.js writes the current year into
        # every [data-year] element (the footer copyright) and that would wipe the row.
        f'<div class="rrow" data-named="{1 if row["coll"] else 0}" data-q="{html.escape(q, quote=True)}" '
        f'data-pubyear="{row["year"] or 0}" data-auth="{html.escape(_norm(row["authors"]), quote=True)}" '
        f'data-journal="{html.escape(_norm(row["journal"]), quote=True)}">'
        f'<div class="ryear">{row["year"] or ""}</div>'
        f'<div class="rmain"><a class="rt" href="https://doi.org/{doi}" target="_blank" rel="noopener">{title}</a>'
        f'<div class="rmeta">{meta}</div></div>'
        + (f'<div class="rtag">{tag}</div>' if tag else '<div class="rtag empty"></div>')
        + "</div>"
    )


def register_block(register: list[dict], cc: dict, n_papers: int) -> str:
    named = sum(1 for row in register if row["coll"])
    absent = "; ".join(html.escape(x) for x in cc["absent"])
    rows_html = "".join(register_row(row) for row in register)
    return f"""{REGISTER_START}
          <div class="collected" id="register">
            <h2>Other papers in TimTec's Cited in Research index</h2>
            <p class="cap">TimTec's <a href="../">Cited in Research</a> index lists <b>{cc['n_register']}</b> papers. {len(cc['in'])} of the {n_papers} papers mapped above are in it. The other <b>{len(register)}</b> are listed here. Every DOI below was checked against Crossref. These papers name a TimTec compound or collection, but their library size, throughput and hit counts have not been extracted, so they are listed and are not counted in the totals above. {named} of them name a specific collection and carry that tag.</p>
            <p class="cap small">{len(cc['absent'])} of the {n_papers} mapped papers are not in the index ({absent}), so the index is a floor and not a complete census. <a class="csvlink" href="timtec_vendor_register.csv" download>Download this list as CSV</a></p>
            <div class="regctl">
              <div class="rsearch"><input id="rq" type="search" placeholder="Search these papers…" aria-label="Search the index list"></div>
              <label class="chk"><input type="checkbox" id="rnamed"> Named collection only</label>
              <select id="rsort" aria-label="Sort the index list"><option value="year">Newest first</option><option value="old">Oldest first</option><option value="auth">First author</option><option value="journal">Journal</option></select>
              <span class="rcount" id="rcount"></span>
            </div>
            <div class="reglist" id="reglist">{rows_html}</div>
          </div>
          {REGISTER_END}"""


REGISTER_CSS = """
.evidence .collected{margin-top:34px;padding-top:22px;border-top:1px solid var(--line);scroll-margin-top:5.5rem}
.evidence .collected h2{margin:0 0 8px;font-family:var(--font);font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-muted);font-weight:700}
.evidence .cap{max-width:900px;color:var(--ink);font-size:14px;margin:0 0 12px}
.evidence .cap.small{font-size:12.5px;color:var(--ink-muted)}
.evidence a.csvlink{color:var(--link);text-decoration:underline;text-underline-offset:2px;white-space:nowrap}
.evidence .regctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
.evidence .rsearch{flex:1 1 220px;min-width:0}
.evidence .rsearch input{width:100%;padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);font:inherit;font-size:16px;color:var(--ink)}
.evidence .chk{display:inline-flex;gap:6px;align-items:center;font-size:13px;color:var(--ink);border:1px solid var(--line);background:var(--card);border-radius:8px;padding:8px 10px;cursor:pointer}
.evidence .rcount{margin-left:auto;font-size:13px;color:var(--ink-muted);font-variant-numeric:tabular-nums}
.evidence .reglist{background:var(--card);border:1px solid var(--line);border-radius:10px;max-height:620px;overflow:auto}
.evidence .rrow{display:grid;grid-template-columns:52px 1fr 148px;gap:14px;padding:9px 14px;border-bottom:1px solid var(--line);align-items:start}
.evidence .rrow[hidden]{display:none}
.evidence .rrow:last-child{border-bottom:0}
.evidence .rrow:hover{background:var(--paper)}
.evidence .ryear{font-size:12px;color:var(--ink-muted);font-variant-numeric:tabular-nums;padding-top:1px}
.evidence a.rt{color:var(--ink);text-decoration:none;font-size:13.5px;line-height:1.35;display:block}
.evidence a.rt:hover{color:var(--link);text-decoration:underline}
.evidence .rmeta{font-size:12px;color:var(--ink-muted);margin-top:2px}
.evidence .rtag{font-size:11.5px;color:var(--ink);background:var(--note-bg);border:1px solid var(--line);border-radius:5px;padding:2px 6px;justify-self:start;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.evidence .rtag.empty{background:none;border:0;padding:0}
@media (max-width:760px){
  .evidence .rrow{grid-template-columns:1fr;gap:2px}
  .evidence .ryear{display:none}
  .evidence .rcount{margin-left:0;width:100%}
}
"""

REGISTER_JS = r"""
(function () {
  const list = document.getElementById("reglist");
  if (!list) return;
  const rows = Array.prototype.slice.call(list.children);
  const q = document.getElementById("rq");
  const named = document.getElementById("rnamed");
  const sort = document.getElementById("rsort");
  const count = document.getElementById("rcount");
  function fold(text) {
    return (text || "").toLowerCase().replace(/[^\p{L}\p{N}\s]+/gu, " ").replace(/\s+/g, " ").trim();
  }
  function sortRows() {
    const mode = sort.value;
    const arr = rows.slice().sort(function (a, b) {
      if (mode === "year") return (+b.dataset.pubyear) - (+a.dataset.pubyear) || a.dataset.auth.localeCompare(b.dataset.auth);
      if (mode === "old") return (+a.dataset.pubyear) - (+b.dataset.pubyear) || a.dataset.auth.localeCompare(b.dataset.auth);
      if (mode === "auth") return a.dataset.auth.localeCompare(b.dataset.auth) || (+b.dataset.pubyear) - (+a.dataset.pubyear);
      return a.dataset.journal.localeCompare(b.dataset.journal) || (+b.dataset.pubyear) - (+a.dataset.pubyear);
    });
    arr.forEach(function (r) { list.appendChild(r); });
  }
  function apply() {
    const term = fold(q.value);
    let shown = 0;
    rows.forEach(function (r) {
      let ok = !term || r.dataset.q.indexOf(term) !== -1;
      if (ok && named.checked) ok = r.dataset.named === "1";
      r.hidden = !ok;
      if (ok) shown++;
    });
    count.textContent = shown + " of " + rows.length + " papers";
    sortRows();
  }
  q.addEventListener("input", apply);
  named.addEventListener("change", apply);
  sort.addEventListener("change", apply);
  apply();
})();
"""


def count_by(papers: list[dict], key: str) -> dict:
    counts: dict[str, int] = {}
    for paper in papers:
        value = paper.get(key)
        if not value:
            continue
        counts[value] = counts.get(value, 0) + 1
    return counts


def bar_chart(title: str, counts: dict, order: list[str] | None = None, click_key: str | None = None, limit: int | None = None) -> str:
    items = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    if order:
        items = sorted(
            counts.items(),
            key=lambda pair: (order.index(pair[0]) if pair[0] in order else 99, -pair[1]),
        )
    other = None
    if limit and len(items) > limit:
        rest = items[limit:]
        other = (f"{len(rest)} other classes", sum(count for _, count in rest), len(rest))
        items = items[:limit]
    maximum = max(counts.values()) if counts else 1
    rows = []
    for name, count in items:
        color = AREA_COLOR.get(name, "#475569")
        width = count / maximum * 100
        rows.append(
            f"""
        <button type="button" class="bar-row" data-filter="{html.escape(click_key or '', quote=True)}" data-value="{html.escape(name, quote=True)}" title="Filter by {html.escape(name)}">
          <span class="bar-label">{html.escape(name)}</span>
          <span class="bar-track"><span class="bar-fill" style="width:{width:.1f}%;background:{color}"></span></span>
          <span class="bar-count">{count}</span>
        </button>"""
        )
    if other:
        rows.append(
            f"""
        <div class="bar-row other" title="{other[2]} further classes, listed individually in the table">
          <span class="bar-label">{html.escape(other[0])}</span>
          <span class="bar-note">{other[1]} papers, mostly one per class</span>
          <span class="bar-count"></span>
        </div>"""
        )
    return f"""<div class="chart-card">
      <h2>{html.escape(title)}</h2>
      <div class="bars">{''.join(rows)}</div>
    </div>"""


CSS = """
.evidence{width:min(100% - 1.5rem,90rem);margin:0 auto 0.5rem;color:var(--ink)}
.evidence .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:0 0 8px}
.evidence .stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;box-shadow:none}
.evidence .stat b{display:block;font-size:26px;letter-spacing:-.02em;font-variant-numeric:tabular-nums;color:var(--navy);line-height:1.15}
.evidence .stat span{color:var(--ink-muted);font-size:12.5px;line-height:1.4}
.evidence .charts{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:18px 0 6px}
.evidence .chart-card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.evidence .chart-card h2{margin:0 0 12px;font-family:var(--font);font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-muted);font-weight:700}
.evidence .bars{display:flex;flex-direction:column;gap:6px}
.evidence .bar-row{display:grid;grid-template-columns:minmax(120px,190px) 1fr 28px;gap:10px;align-items:center;background:none;border:0;padding:3px 4px;border-radius:6px;cursor:pointer;font:inherit;color:var(--ink);text-align:left;width:100%}
.evidence .bar-row:hover{background:var(--note-bg)}
.evidence .bar-row.other{cursor:default}
.evidence .bar-note{font-size:11.5px;color:var(--ink-muted);border-bottom:1px dashed var(--line);padding-bottom:2px}
.evidence .bar-row.other:hover{background:none}
.evidence .bar-row.on{background:var(--note-bg);outline:1px solid var(--teal)}
.evidence .bar-label{font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.evidence .bar-track{height:9px;background:var(--paper);border-radius:5px;overflow:hidden;border:1px solid var(--line)}
.evidence .bar-fill{display:block;height:100%;border-radius:5px}
.evidence .bar-count{font-size:12px;color:var(--ink-muted);text-align:right;font-variant-numeric:tabular-nums}
.evidence .map-stick{position:relative}
.evidence .toolbar{position:sticky;top:var(--emap-head,5.6rem);z-index:30;background:var(--paper);border-bottom:1px solid var(--line);padding:12px 0;margin:8px 0 16px}
.evidence .toolbar-inner{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.evidence .search{flex:1 1 220px;position:relative;min-width:0}
.evidence .search input,.evidence select{width:100%;padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);font:inherit;font-size:16px;color:var(--ink)}
.evidence .search input{padding-left:32px}
.evidence .search input:focus,.evidence select:focus{outline:2px solid var(--focus);outline-offset:1px}
.evidence .search svg{position:absolute;left:10px;top:11px;opacity:.5}
.evidence select{width:auto;max-width:100%}
.evidence .seg{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;background:var(--card)}
.evidence .seg button{border:0;background:var(--card);padding:9px 12px;font:inherit;font-size:13px;color:var(--ink);cursor:pointer}
.evidence .seg button+button{border-left:1px solid var(--line)}
.evidence .seg button.on{background:var(--navy);color:#fff}
.evidence .reset{border:0;background:none;color:var(--link);font:inherit;font-size:13px;cursor:pointer;text-decoration:underline;padding:6px}
.evidence .count{margin-left:auto;font-size:13px;color:var(--ink-muted);font-variant-numeric:tabular-nums}
.evidence .tablewrap{scroll-margin-top:8rem;background:var(--card);border:1px solid var(--line);border-radius:10px}
.evidence table{width:100%;border-collapse:collapse;table-layout:fixed;background:var(--card)}
.evidence thead th{position:sticky;top:var(--emap-th,9rem);z-index:10;background:var(--table-head);border:0;border-bottom:1px solid var(--line);text-align:left;font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:var(--navy);padding:10px 12px;font-weight:700;cursor:pointer;user-select:none;white-space:nowrap}
.evidence thead th:hover{color:var(--ink)}
.evidence thead th .ar{opacity:.45;margin-left:4px;font-size:10px}
.evidence thead th.sorted .ar{opacity:1;color:var(--link)}
.evidence tbody td{border:0;border-bottom:1px solid var(--line);padding:11px 12px;vertical-align:top;text-align:left;background:transparent}
.evidence tr.group td{background:var(--note-bg);border-bottom:1px solid var(--line);padding:9px 12px;font-size:12.5px;font-weight:700;letter-spacing:.02em}
.evidence tr.group td .gcount{font-weight:500;color:var(--ink-muted);margin-left:8px}
.evidence tr.row{cursor:pointer}
.evidence tr.row:hover td{background:var(--paper)}
.evidence .cite{font-weight:700;font-size:13.5px;color:var(--ink)}
.evidence .ttl{font-size:13px;color:var(--ink);margin-top:2px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.evidence .emap-meta{font-size:12px;color:var(--ink-muted);margin-top:3px}
.evidence .chip{display:inline-block;padding:2px 8px;border-radius:20px;font-size:11.5px;font-weight:700;white-space:nowrap}
.evidence .sub{display:block;font-size:11.5px;color:var(--ink-muted);margin-top:4px;font-weight:400;white-space:normal}
.evidence .num{font-variant-numeric:tabular-nums;font-size:13px;color:var(--ink)}
.evidence td.c{text-align:right}
.evidence .dim{color:var(--ink-muted)}
.evidence .swatch{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:6px;vertical-align:1px;border:0}
.evidence .rate{font-size:11px;color:var(--ink-muted);display:block;margin-top:2px}
.evidence tr.detail td{background:var(--paper);padding:0;border-bottom:1px solid var(--line)}
.evidence .detail-in{padding:16px 18px 20px;display:grid;grid-template-columns:1.4fr 1fr;gap:22px}
.evidence .detail-in h3{margin:0 0 4px;font-family:var(--font);font-size:11px;text-transform:uppercase;letter-spacing:.07em;color:var(--ink-muted);font-weight:700}
.evidence .detail-in p{margin:0 0 12px;font-size:13.5px;color:var(--ink)}
.evidence .detail-in .full{font-size:14px;color:var(--ink);font-weight:700;margin-bottom:2px}
.evidence .detail-in a{color:var(--link);font-weight:700}
.evidence .kv{display:grid;grid-template-columns:120px 1fr;gap:4px 10px;font-size:13px;color:var(--ink);margin:0}
.evidence .kv dt{color:var(--ink-muted)}
.evidence .kv dd{margin:0}
.evidence .empty{padding:40px;text-align:center;color:var(--ink-muted)}
.evidence .map-notes{margin-top:28px;padding-top:8px}
.evidence .map-notes p,.evidence .map-notes li{font-size:15px}
.evidence .dl{display:inline-block;margin-top:8px;padding:8px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--navy);text-decoration:none;font-size:13px;font-weight:700}
.evidence .dl:hover{border-color:var(--teal);color:var(--link)}
@media (max-width:1000px){
  .evidence .stats{grid-template-columns:1fr 1fr}
  .evidence .charts{grid-template-columns:1fr}
  .evidence .detail-in{grid-template-columns:1fr}
}
@media (max-width:760px){
  .evidence .toolbar{position:static}
  .evidence .tablewrap{scroll-margin-top:12px;overflow-x:auto}
  .evidence thead th{position:static;top:auto}
  .evidence table{min-width:0}
  .evidence thead{display:none}
  .evidence table,.evidence tbody,.evidence tr,.evidence td{display:block;width:auto}
  .evidence tr.row{display:grid;grid-template-columns:1fr 1fr;gap:10px 14px;padding:14px}
  .evidence tr.row td{border:0;padding:0}
  .evidence tr.row td:first-child{grid-column:1 / -1}
  .evidence tr.row td::before{content:attr(data-label);display:block;font-size:10px;text-transform:uppercase;letter-spacing:.07em;color:var(--ink-muted);margin-bottom:2px;font-weight:700}
  .evidence tr.row td:first-child::before{display:none}
  .evidence td.c{text-align:left}
  .evidence .hide-sm{display:none}
  .evidence .ttl{-webkit-line-clamp:3}
  .evidence tr.group td{display:block}
  .evidence tr.detail td{padding:0}
  .evidence .detail-in{padding:14px;gap:8px}
  .evidence .bar-row{grid-template-columns:minmax(96px,42%) 1fr 24px}
  .evidence .count{margin-left:0;width:100%}
}
"""

JS = r"""
const PAPERS = __PAPERS__;
const AREA_COLOR = __AREA_COLOR__;
const AREA_ORDER = __AREA_ORDER__;

const state = { q:"", area:"", tclass:"", library:"", mode:"", tier:"", group:"area", sort:"year", dir:-1 };
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c]);
const fmt = (n) => (n === null || n === undefined || n === "") ? '<span class="dim">—</span>' : Number(n).toLocaleString("en-US");
const dash = (v) => {
  const s = String(v ?? "").trim();
  return s ? esc(s) : '<span class="dim">—</span>';
};

function uniq(key){
  return [...new Set(PAPERS.map((p) => p[key]).filter(Boolean))].sort();
}
function fill(sel, vals){
  vals.forEach((v) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = v;
    sel.appendChild(o);
  });
}
fill($("#f-area"), uniq("area").sort((a, b) => AREA_ORDER.indexOf(a) - AREA_ORDER.indexOf(b)));
fill($("#f-class"), uniq("tclass"));
fill($("#f-lib"), uniq("library"));

function filtered(){
  const q = state.q.toLowerCase().trim();
  return PAPERS.filter((p) => {
    if (state.area && p.area !== state.area) return false;
    if (state.tclass && p.tclass !== state.tclass) return false;
    if (state.library && p.library !== state.library) return false;
    if (state.mode && p.mode !== state.mode) return false;
    if (state.tier && String(p.tier) !== state.tier) return false;
    if (!q) return true;
    return [p.short, p.title, p.authors, p.library, p.target, p.tclass, p.area, p.subarea, p.structures, p.journal, p.notes]
      .join(" ").toLowerCase().includes(q);
  });
}

function sortRows(rows){
  const k = state.sort;
  return rows.slice().sort((a, b) => {
    let x = a[k], y = b[k];
    if (k === "screened" || k === "hits_confirmed"){
      x = x ?? -1; y = y ?? -1;
      return (x - y) * state.dir;
    }
    if (k === "year") return (x - y) * state.dir;
    return String(x ?? "").localeCompare(String(y ?? "")) * state.dir;
  });
}

function chipFor(p){
  const c = AREA_COLOR[p.area] || "#475569";
  const sub = p.subarea ? `<span class="sub">${esc(p.subarea)}</span>` : "";
  return `<span class="chip" style="color:${c};background:${c}14">${esc(p.area || "—")}</span>${sub}`;
}

function libCell(p){
  const name = p.library ? esc(p.library) : '<span class="dim">—</span>';
  const size = p.libsize ? `<span class="sub">${esc(p.libsize)} compounds</span>` : "";
  return name + size;
}

function libSummary(p){
  const bits = [];
  if (p.library) bits.push(esc(p.library));
  if (p.libsize) bits.push(esc(p.libsize));
  return bits.length ? bits.join(" · ") : '<span class="dim">—</span>';
}

function rowHTML(p){
  const denom = p.timtec_n || p.screened;
  const rate = (p.mode === "Physical HTS" && p.hits_confirmed != null && denom)
    ? `<span class="rate">${(p.hits_confirmed / denom * 100).toFixed(2)}% hit rate</span>` : "";
  const doi = p.doi
    ? `<p><a href="https://doi.org/${esc(p.doi)}">doi.org/${esc(p.doi)}</a></p>`
    : `<p class="dim">No DOI on this record</p>`;
  return `<tr class="row" data-id="${p.id}" tabindex="0">
    <td data-label="Paper"><div class="cite">${esc(p.short)} <span class="dim" style="font-weight:400">· ${p.year}</span></div>
        <div class="ttl">${esc(p.title)}</div>
        <div class="emap-meta">${esc(p.journal)} · Tier ${esc(p.tier)}</div></td>
    <td data-label="Therapeutic area">${chipFor(p)}</td>
    <td data-label="Target class"><span style="font-size:13px">${dash(p.tclass)}</span></td>
    <td data-label="TimTec library">${libCell(p)}</td>
    <td data-label="Screened" class="c num">${fmt(p.screened)}</td>
    <td data-label="Confirmed hits" class="c num">${fmt(p.hits_confirmed)}${rate}</td>
    <td data-label="Year" class="num hide-sm">${esc(p.year)}</td>
  </tr>
  <tr class="detail" id="d-${p.id}" hidden><td colspan="7"><div class="detail-in">
    <div>
      <h3>Citation</h3>
      <p class="full">${esc(p.title)}</p>
      <p>${esc(p.authors)} · <i>${esc(p.journal)}</i> ${esc(p.year)} · Tier ${esc(p.tier)}</p>
      ${doi}
      <h3>Target and assay</h3>
      <p><b>${dash(p.target)}</b><br>${dash(p.assay)}</p>
      <h3>Active hit structures</h3>
      <p>${dash(p.structures)}</p>
    </div>
    <div>
      <h3>Screen parameters</h3>
      <dl class="kv">
        <dt>TimTec set</dt><dd>${libSummary(p)}</dd>
        <dt>Total screened</dt><dd>${fmt(p.screened)}</dd>
        <dt>Primary hits</dt><dd>${fmt(p.hits_primary)}</dd>
        <dt>Confirmed hits</dt><dd>${fmt(p.hits_confirmed)}</dd>
        <dt>Mode</dt><dd>${dash(p.mode)}</dd>
        <dt>Concentration</dt><dd>${dash(p.conc)}</dd>
        <dt>Class</dt><dd>${dash(p.tclass)}</dd>
      </dl>
      <h3 style="margin-top:14px">Notes and limitations</h3>
      <p>${dash(p.notes)}</p>
    </div>
  </div></td></tr>`;
}

function render(){
  let rows = sortRows(filtered());
  const tb = $("#tbody");
  $("#count").textContent = rows.length + " of " + PAPERS.length + " papers";
  if (!rows.length){
    tb.innerHTML = '<tr><td colspan="7" class="empty">No papers match those filters.</td></tr>';
    return;
  }
  let html = "";
  if (state.group === "none"){
    html = rows.map(rowHTML).join("");
  } else {
    const key = state.group;
    const groups = {};
    rows.forEach((p) => (groups[p[key]] = groups[p[key]] || []).push(p));
    const order = Object.keys(groups).sort((a, b) => {
      if (key === "area") return AREA_ORDER.indexOf(a) - AREA_ORDER.indexOf(b);
      return groups[b].length - groups[a].length;
    });
    order.forEach((g) => {
      const c = AREA_COLOR[g] || "#334155";
      html += `<tr class="group"><td colspan="7" style="color:${c}">
        <span class="swatch" style="background:${c}"></span>${esc(g)}<span class="gcount">${groups[g].length} paper${groups[g].length > 1 ? "s" : ""}</span></td></tr>`;
      html += groups[g].map(rowHTML).join("");
    });
  }
  tb.innerHTML = html;
}

$("#q").addEventListener("input", (e) => { state.q = e.target.value; render(); });
[["#f-area","area"],["#f-class","tclass"],["#f-lib","library"],["#f-mode","mode"],["#f-tier","tier"]].forEach(([sel, key]) => {
  $(sel).addEventListener("change", (e) => { state[key] = e.target.value; syncBars(); render(); });
});
document.querySelectorAll(".evidence .seg button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll(".evidence .seg button").forEach((x) => x.classList.remove("on"));
  b.classList.add("on");
  state.group = b.dataset.group;
  render();
}));
document.querySelectorAll(".evidence thead th").forEach((th) => th.addEventListener("click", () => {
  const k = th.dataset.sort;
  if (state.sort === k) state.dir *= -1;
  else { state.sort = k; state.dir = (k === "year" || k === "screened" || k === "hits_confirmed") ? -1 : 1; }
  document.querySelectorAll(".evidence thead th").forEach((x) => {
    x.classList.remove("sorted");
    x.querySelector(".ar").textContent = "↕";
  });
  th.classList.add("sorted");
  th.querySelector(".ar").textContent = state.dir === 1 ? "↑" : "↓";
  render();
}));
$("#tbody").addEventListener("click", (e) => {
  const tr = e.target.closest("tr.row");
  if (!tr) return;
  const d = document.getElementById("d-" + tr.dataset.id);
  d.hidden = !d.hidden;
});
$("#tbody").addEventListener("keydown", (e) => {
  if (e.key !== "Enter" && e.key !== " ") return;
  const tr = e.target.closest("tr.row");
  if (!tr) return;
  e.preventDefault();
  const d = document.getElementById("d-" + tr.dataset.id);
  d.hidden = !d.hidden;
});
document.querySelectorAll(".evidence .bar-row").forEach((b) => b.addEventListener("click", () => {
  if (!b.dataset.filter) return;
  const key = b.dataset.filter, val = b.dataset.value;
  state[key] = (state[key] === val) ? "" : val;
  $(key === "area" ? "#f-area" : "#f-class").value = state[key];
  syncBars();
  render();
}));
function syncBars(){
  document.querySelectorAll(".evidence .bar-row").forEach((b) => {
    if (!b.dataset.filter) return;
    b.classList.toggle("on", state[b.dataset.filter] === b.dataset.value);
  });
}
$("#reset").addEventListener("click", () => {
  Object.assign(state, {q:"", area:"", tclass:"", library:"", mode:"", tier:"", group:"area", sort:"year", dir:-1});
  $("#q").value = "";
  ["#f-area","#f-class","#f-lib","#f-mode","#f-tier"].forEach((s) => { $(s).value = ""; });
  document.querySelectorAll(".evidence .seg button").forEach((x) => x.classList.toggle("on", x.dataset.group === "area"));
  document.querySelectorAll(".evidence thead th").forEach((x) => {
    x.classList.remove("sorted");
    const ar = x.querySelector(".ar");
    if (ar) ar.textContent = "↕";
  });
  const year = document.querySelector('.evidence thead th[data-sort="year"]');
  if (year){
    year.classList.add("sorted");
    year.querySelector(".ar").textContent = "↓";
  }
  syncBars();
  render();
});
document.querySelector('.evidence thead th[data-sort="year"]').classList.add("sorted");
document.querySelector('.evidence thead th[data-sort="year"] .ar').textContent = "↓";
function syncSticky(){
  const head = document.querySelector(".site-header");
  const bar = document.querySelector(".evidence .toolbar");
  const headH = head ? head.offsetHeight : 0;
  document.documentElement.style.setProperty("--emap-head", headH + "px");
  document.documentElement.style.setProperty("--emap-th", (headH + (bar ? bar.offsetHeight : 0)) + "px");
}
window.addEventListener("resize", syncSticky);
syncSticky();
render();
"""


class HrefCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[tuple[str, str]] = []
        self.scripts: list[str] = []
        self.stylesheets: list[str] = []
        self._stack: list[str] = []
        self.in_evidence = False
        self.evidence_hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value or "" for key, value in attrs}
        self._stack.append(tag)
        if attr.get("id") == "evidence":
            self.in_evidence = True
        if tag == "a":
            href = attr.get("href", "")
            self.hrefs.append((href, "evidence" if self.in_evidence else "page"))
            if self.in_evidence:
                self.evidence_hrefs.append(href)
        if tag == "script" and attr.get("src"):
            self.scripts.append(attr["src"])
        if tag == "link" and attr.get("rel") == "stylesheet":
            self.stylesheets.append(attr.get("href", ""))

    def handle_endtag(self, tag: str) -> None:
        if self.in_evidence and tag == "div" and "evidence" in self._stack:
            # id=evidence is on the wrapper div; leaving it ends the map.
            if self._stack.count("div") and self._stack[-1] == "div":
                pass
        if self._stack:
            self._stack.pop()
        if tag == "div" and self.in_evidence and not any(item == "evidence-open" for item in []):
            # Depth is tracked below via a counter instead. Placeholder no-op.
            return


def embed_json(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build_html(papers: list[dict], register: list[dict], cc: dict) -> str:
    n = len(papers)
    libraries = len({paper["library"] for paper in papers if paper.get("library")})
    timtec_total = sum(paper.get("timtec_n") or 0 for paper in papers)
    study_total = sum(paper.get("screened") or 0 for paper in papers)
    tier1 = sum(1 for paper in papers if paper.get("tier") == 1)
    pre = "../../../"
    title = "Compound Libraries — Literature Evidence Map | TimTec LLC"
    description = (
        f"Sortable map of {n} publications that used TimTec compound collections, "
        "with library, assay, throughput, and hits where each paper reports them."
    )
    canonical = f"{SITE}/news/cited-in-research/evidence-map/"
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            organization(),
            {
                "@type": "WebPage",
                "@id": canonical + "#webpage",
                "url": canonical,
                "name": "Compound Libraries — Literature Evidence Map",
                "description": description,
                "isPartOf": {"@id": f"{SITE}/#website"},
                "publisher": {"@id": f"{SITE}/#organization"},
            },
        ],
    }
    charts = bar_chart("Papers by therapeutic area", count_by(papers, "area"), order=AREA_ORDER, click_key="area")
    charts += bar_chart("Papers by target class", count_by(papers, "tclass"), click_key="tclass", limit=9)
    data_js = embed_json(papers)
    js = (
        JS.replace("__PAPERS__", data_js)
        .replace("__AREA_COLOR__", embed_json(AREA_COLOR))
        .replace("__AREA_ORDER__", embed_json(AREA_ORDER))
    )
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <script src="{pre}js/theme-boot.js"></script>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(description, quote=True)}" />
    <meta name="keywords" content="TimTec, literature evidence map, screening library, cited in research" />
    <meta name="robots" content="index,follow" />
    <meta name="author" content="TimTec LLC" />
    <meta name="geo.region" content="US-FL" />
    <meta name="geo.placename" content="Kissimmee, Orlando" />
    <link rel="canonical" href="{html.escape(canonical, quote=True)}" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="TimTec LLC" />
    <meta property="og:title" content="{html.escape(title, quote=True)}" />
    <meta property="og:description" content="{html.escape(description, quote=True)}" />
    <meta property="og:url" content="{html.escape(canonical, quote=True)}" />
    <meta property="og:image" content="{SITE}/assets/logo.jpg" />
    <meta name="twitter:card" content="summary" />
    <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
    <meta name="twitter:description" content="{html.escape(description, quote=True)}" />
    <meta name="twitter:image" content="{SITE}/assets/logo.jpg" />
    <link rel="icon" href="{pre}assets/favicon.png" type="image/png" />
    <link rel="apple-touch-icon" href="{pre}assets/favicon.png" />
    <meta name="theme-color" content="#0d4f4b" />
    <link rel="stylesheet" href="{pre}css/styles.css" />
    <link rel="stylesheet" href="{pre}css/themes/lab-teal.css" />
    <link rel="stylesheet" href="{pre}css/themes/pharma-navy.css" />
    <link rel="stylesheet" href="{pre}css/themes/clean-air.css" />
    <style>
{CSS}
{REGISTER_CSS}
    </style>
    <script type="application/ld+json">
{json_ld(graph)}
    </script>
  </head>
  <body>
{header(3, "cited")}
    <main id="main">
      <section class="page-hero">
        <div class="wrap prose">
          <p class="kicker">Cited in Research</p>
          <h1>Compound Libraries — Literature Evidence Map</h1>
          <p class="lede">A sortable map of {n} publications that used TimTec compound collections. Each row records the library, the target or assay, the throughput, and the hits the paper actually reports. A blank means that figure was not supported for that paper.</p>
          <p class="news-switch"><a class="pill" href="../">Cited in Research</a> <a class="pill" href="timtec_literature_database.csv" download>Download CSV</a></p>
        </div>
      </section>
      <section class="section">
        <div class="evidence" id="evidence">
          <div class="stats">
            <div class="stat"><b>{n}</b><span>papers mapped ({tier1} marked tier 1)</span></div>
            <div class="stat"><b>{libraries}</b><span>distinct TimTec collections, as named on each row</span></div>
            <div class="stat"><b>{timtec_total:,}</b><span>TimTec compounds summed across papers that state a set size (a set used more than once is counted each time)</span></div>
            <div class="stat"><b>{study_total:,}</b><span>compounds screened, summed across papers that state a total (all vendors; physical and virtual)</span></div>
          </div>
          <div class="charts">
            {charts}
          </div>
          <div class="map-stick">
          <div class="toolbar">
            <div class="toolbar-inner">
              <div class="search">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                <input id="q" type="search" placeholder="Search target, library, compound, author…" aria-label="Search papers">
              </div>
              <select id="f-area" aria-label="Filter by therapeutic area"><option value="">All therapeutic areas</option></select>
              <select id="f-class" aria-label="Filter by target class"><option value="">All target classes</option></select>
              <select id="f-lib" aria-label="Filter by library"><option value="">All TimTec libraries</option></select>
              <select id="f-mode" aria-label="Filter by screen mode"><option value="">Physical and virtual</option><option>Physical HTS</option><option>Virtual screening</option><option>Mixed</option></select>
              <select id="f-tier" aria-label="Filter by evidence tier"><option value="">All tiers</option><option value="1">Tier 1 — peer-reviewed</option><option value="2">Tier 2 — preprint or thesis</option></select>
              <div class="seg" role="group" aria-label="Group rows by">
                <button type="button" data-group="area" class="on">Group: area</button>
                <button type="button" data-group="tclass">Target class</button>
                <button type="button" data-group="none">None</button>
              </div>
              <button type="button" class="reset" id="reset">Reset</button>
              <span class="count" id="count"></span>
            </div>
          </div>
          <div class="tablewrap">
            <table>
              <caption class="visually-hidden">Literature evidence map of TimTec compound libraries</caption>
              <colgroup>
                <col style="width:31%"><col style="width:15%"><col style="width:14%"><col style="width:16%">
                <col style="width:9%"><col style="width:8%"><col style="width:7%">
              </colgroup>
              <thead>
                <tr>
                  <th data-sort="short" scope="col">Paper <span class="ar">↕</span></th>
                  <th data-sort="area" scope="col">Therapeutic area <span class="ar">↕</span></th>
                  <th data-sort="tclass" scope="col">Target class <span class="ar">↕</span></th>
                  <th data-sort="library" scope="col">TimTec library <span class="ar">↕</span></th>
                  <th data-sort="screened" class="c" scope="col">Screened <span class="ar">↕</span></th>
                  <th data-sort="hits_confirmed" class="c" scope="col">Hits <span class="ar">↕</span></th>
                  <th data-sort="year" class="hide-sm" scope="col">Year <span class="ar">↕</span></th>
                </tr>
              </thead>
              <tbody id="tbody"></tbody>
            </table>
          </div>
          </div>
          {register_block(register, cc, n)}
          <div class="map-notes prose">
            <h2>How this table was built</h2>
            <p><b>Question.</b> Which published studies have used TimTec screening compounds or building blocks, what library did each use, what target or cellular assay was run, what throughput was achieved, and what hits came out?</p>
            <p><b>Inclusion.</b> Studies that name a TimTec collection or catalogue compound and report a screen or a benchmark use, in English, any year through December 2026. One review is listed with its citation only. One paper is listed because TimTec compounds were used as a benchmark set. <b>Exclusion.</b> Vendor application notes and papers that mention TimTec only in passing without a library or benchmark statement.</p>
            <p><b>Verification.</b> Authors, year, journal, title, and DOI were checked against Crossref and PubMed in December 2026. Library names and hit counts were checked against the abstract or open full text where that text was available. A blank cell means the figure was not supported for that paper. No number on this page was filled in to replace a blank. The papers in the index list below were checked the same way: each DOI was checked against Crossref, and against PubMed where the paper is indexed there.</p>
            <p><b>Tiers.</b> Tier 1 marks a peer-reviewed paper in the source record. Tier 2 marks a preprint or thesis. The tier does not by itself mean every count in the row was confirmed.</p>
            <p><b>Read the numbers carefully.</b> Where a hit rate is shown, the denominator is the TimTec set size reported for that paper. "Screened" is the total the authors give for the whole campaign, which often includes other vendors. "Hits" means compounds the authors confirmed, not single-point actives. Both figures are in the expanded row when the paper reports them. Hit rates are not comparable across assays.</p>
            <p><b>Known gaps.</b> Several hits are catalogue codes whose structures are only drawn in a figure, so the structure field may give a code or a scaffold class rather than a structure string. Papers whose supplementary tables were not available may under-report hit lists.</p>
            <p><a class="dl" href="timtec_literature_database.csv" download>Download the database (CSV)</a></p>
            <p><a href="../">Back to Cited in Research</a></p>
          </div>
        </div>
      </section>
    </main>
    <script>
{js}
{REGISTER_JS}
    </script>
{footer(3, analytics=False)}
  </body>
</html>
"""


def allowed_href(href: str) -> bool:
    if not href or href.startswith("#") or href.startswith("../") or href.startswith("./"):
        return True
    if href.startswith("/") and not href.startswith("//"):
        return True
    if ":" not in href:
        return True
    return any(href.startswith(prefix) for prefix in CHROME_HOSTS)


def check_html(page: str) -> None:
    lowered = page.lower()
    for banned in ("fonts.googleapis.com", "fonts.gstatic.com", "timtec-analytics", "st057529",
                   "pplx", "perplexity", "localhost", "127.0.0.1", "contenteditable"):
        if banned in lowered:
            raise SystemExit(f"page contains banned text: {banned}")
    if REGISTER_START not in page or REGISTER_END not in page:
        raise SystemExit("register block markers missing")
    # The index list legitimately contains common surnames (Chen) and an unrelated
    # 2026 Atatreh paper, so the old-byline checks run on the page without it.
    core = page[: page.index(REGISTER_START)] + page[page.index(REGISTER_END):]
    if "atatreh" in core.lower():
        raise SystemExit("page contains banned text: atatreh")
    if "compound 6 — pc-3" in lowered or "pc-3 ic50" in lowered:
        raise SystemExit("page still contains the unsupported compound 6 claim")
    parser = HrefCollector()
    parser.feed(page)
    # The simple parser does not track evidence depth well. Check the map
    # slice directly: from id="evidence" through the closing notes, DOI and
    # relative links only.
    start = page.find('id="evidence"')
    end = page.find("</section>", start)
    evidence = page[start:end]
    found: list[str] = []

    class EvidenceHrefs(HTMLParser):
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag != "a":
                return
            href = dict(attrs).get("href") or ""
            found.append(href)

    EvidenceHrefs().feed(evidence)
    for href in found:
        if href.startswith("https://doi.org/"):
            continue
        if href.startswith("../") or href in ("timtec_literature_database.csv", "timtec_vendor_register.csv"):
            continue
        raise SystemExit(f"evidence map has a non-DOI outbound link: {href}")
    for href, _where in parser.hrefs:
        if not allowed_href(href):
            raise SystemExit(f"unexpected link on the page: {href}")
    for src in parser.scripts:
        if "://" in src or src.startswith("//"):
            raise SystemExit(f"external script: {src}")
        if "analytics" in src:
            raise SystemExit(f"tracker script: {src}")
    for href in parser.stylesheets:
        if "://" in href or href.startswith("//"):
            raise SystemExit(f"remote stylesheet: {href}")
    if "Song 2021" not in page or "Song YQ, Wu C, Wu KJ, Han QB, Miao XM, Ma DL, Leung CH" not in page or SONG_DOI not in page:
        raise SystemExit("Song 2021 review citation missing from the page")
    if "Perkins 2014" not in page or "Perkins A, Phillips J, Kerkvliet N, Tanguay R, Perdew G, Kolluri S, Bisson W" not in page or PERKINS_DOI not in page:
        raise SystemExit("Perkins 2014 citation missing from the page")
    for banned in ("Chen", "Koch"):
        if banned in core:
            raise SystemExit(f"old byline still on the page: {banned}")
    if "Robles 2017" not in page or "Holder 2007" not in page or "Peek 2014" not in page:
        raise SystemExit("rows 11, 21, or 25 missing from the page")
    if page.count('"doi":"10.') < 30:
        raise SystemExit("expected DOI values for the papers that have them")
    if "https://doi.org/" not in page:
        raise SystemExit("DOI links are not wired to doi.org")


def main() -> int:
    papers = load_papers()
    register, cc = load_register()
    write_csv(papers)
    write_register_csv(register)
    page = build_html(papers, register, cc)
    check_html(page)
    (BASE / "index.html").write_text(page, encoding="utf-8")
    libraries = len({paper["library"] for paper in papers if paper.get("library")})
    print(
        "papers:", len(papers),
        "index list:", len(register),
        "index total:", cc["n_register"],
        "libraries:", libraries,
        "bytes:", len(page.encode("utf-8")),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
