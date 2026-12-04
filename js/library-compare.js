/* Side-by-side library comparison for the Screening Collections page.
 *
 * Compound count and category are read from each library card on the page.
 * The remaining fields (MW, cLogP, format, plate info) are limited to values
 * already stated on the library detail pages; anything not stated is shown as
 * a dash. Never add a value here that the site does not already publish.
 */
(function () {
  "use strict";

  var MAX_COMPARE = 3;
  var DASH = "\u2014";

  var EXTRA = {
    "npl-800": {
      format: "Solid or DMSO (pre-plated or custom concentration); complete, by plate, or singles"
    },
    apexscreen: {
      format: "Multiple sample-size and concentration formats"
    },
    "ms-10000": {
      format: "DMSO plating"
    },
    "ndl-3040": {
      format: "Vials or 96-/384-well plates"
    },
    "fl-500": {
      format: "Custom formatting; cherry-picking"
    },
    fbl: {
      mw: "110\u2013290",
      clogp: "\u2264 2.5",
      format: "Dry or DMSO"
    },
    "mac-15000": {
      mw: "~248.3\u2013865.1 g/mol (average ~503.9)",
      format: "Plate-based",
      plates: "190 plates; well positions recorded"
    },
    "actitarg-g": {
      format: "96-/384-well plates and vials; cherry-picking",
      plates: "Plated set"
    },
    "actitarg-k": {
      format: "96-/384-well plates and vials; cherry-picking",
      plates: "K960 diversity subset: 12 plates"
    },
    "actitarg-p": {
      format: "96-/384-well plates and vials; cherry-picking",
      plates: "1,520-compound set in 3, 5, 10, 15, or 19 plates of 80 compounds"
    },
    "actitarg-s": {
      format: "Dry or DMSO solution"
    },
    "actitarg-i": {
      format: "Set or cherry-picking"
    },
    "actitarg-n": {
      format: "96-/384-well plates and vials; cherry-picking"
    },
    "actitarg-h": {
      format: "Custom subset formatting; cherry-picking"
    },
    "actitarg-cns": {
      format: "Typically 10 mM DMSO"
    }
  };

  var ROWS = [
    { key: "count", label: "Compounds" },
    { key: "category", label: "Category" },
    { key: "mw", label: "MW" },
    { key: "clogp", label: "cLogP" },
    { key: "format", label: "Format" },
    { key: "plates", label: "Plate info" }
  ];

  var cards = document.querySelectorAll(".libs .card");
  if (!cards.length) return;

  var libs = {};
  var order = [];
  var selected = [];
  var bar, status, openBtn, clearBtn, dialog, dialogBody, lastTrigger;

  function slugOf(card) {
    var link = card.querySelector('a[href*="screening-collections/"]');
    var match = link && /screening-collections\/([^\/?#]+)/.exec(link.getAttribute("href"));
    return match ? match[1] : "";
  }

  function readCard(card, slug) {
    var pills = card.querySelectorAll(".meta .pill");
    var heading = card.querySelector("h3");
    var link = card.querySelector('a[href*="screening-collections/"]');
    var extra = EXTRA[slug] || {};
    var count = pills[0] ? pills[0].textContent.replace(/\s*compounds\s*$/i, "").trim() : "";
    return {
      slug: slug,
      name: heading ? heading.textContent.trim() : slug,
      href: link ? link.getAttribute("href") : "",
      count: count,
      category: pills[1] ? pills[1].textContent.trim() : "",
      mw: extra.mw || "",
      clogp: extra.clogp || "",
      format: extra.format || "",
      plates: extra.plates || ""
    };
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function buildBar() {
    bar = el("div", "compare-bar");
    bar.hidden = true;
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Library comparison");
    status = el("p", "compare-bar-status");
    status.setAttribute("aria-live", "polite");
    var actions = el("div", "compare-bar-actions");
    openBtn = el("button", "btn btn-primary compare-open", "Compare");
    openBtn.type = "button";
    openBtn.addEventListener("click", openDialog);
    clearBtn = el("button", "btn btn-ghost compare-clear", "Clear");
    clearBtn.type = "button";
    clearBtn.addEventListener("click", clearAll);
    actions.appendChild(openBtn);
    actions.appendChild(clearBtn);
    bar.appendChild(status);
    bar.appendChild(actions);
    document.body.appendChild(bar);
  }

  function buildDialog() {
    dialog = document.createElement("dialog");
    dialog.className = "compare-dialog";
    dialog.setAttribute("aria-labelledby", "compare-title");
    var head = el("div", "compare-dialog-head");
    var title = el("h2", "", "Compare libraries");
    title.id = "compare-title";
    var close = el("button", "btn btn-ghost compare-close", "Close");
    close.type = "button";
    close.addEventListener("click", function () {
      closeDialog();
    });
    head.appendChild(title);
    head.appendChild(close);
    dialogBody = el("div", "compare-dialog-body");
    dialog.appendChild(head);
    dialog.appendChild(dialogBody);
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) closeDialog();
    });
    dialog.addEventListener("close", function () {
      if (lastTrigger && typeof lastTrigger.focus === "function") lastTrigger.focus();
    });
    document.body.appendChild(dialog);
  }

  function renderTable() {
    dialogBody.textContent = "";
    var wrap = el("div", "compare-scroll");
    var table = el("table", "compare-table");
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    var corner = el("th", "", "Field");
    corner.scope = "col";
    headRow.appendChild(corner);
    selected.forEach(function (slug) {
      var lib = libs[slug];
      var th = el("th");
      th.scope = "col";
      var link = el("a", "", lib.name);
      link.href = lib.href;
      th.appendChild(link);
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);
    var tbody = document.createElement("tbody");
    ROWS.forEach(function (row) {
      var tr = document.createElement("tr");
      var th = el("th", "", row.label);
      th.scope = "row";
      tr.appendChild(th);
      selected.forEach(function (slug) {
        var value = libs[slug][row.key];
        var td = el("td", value ? "" : "compare-missing", value || DASH);
        if (!value) td.title = "Not listed on the site";
        td.setAttribute("data-label", libs[slug].name);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    dialogBody.appendChild(wrap);
    dialogBody.appendChild(
      el(
        "p",
        "note compare-note",
        "Values come from the library cards and detail pages. A dash means the site does not list that value. Request the current SDF and plate map before designing a campaign."
      )
    );
  }

  function openDialog() {
    if (selected.length < 2) return;
    lastTrigger = openBtn;
    renderTable();
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
  }

  function closeDialog() {
    if (typeof dialog.close === "function") dialog.close();
    else dialog.removeAttribute("open");
  }

  function sync() {
    var n = selected.length;
    bar.hidden = n === 0;
    document.body.classList.toggle("has-compare-bar", n > 0);
    openBtn.disabled = n < 2;
    if (n === 0) {
      status.textContent = "";
    } else if (n === 1) {
      status.textContent = "1 library selected. Pick 1 or 2 more to compare.";
    } else if (n < MAX_COMPARE) {
      status.textContent = n + " libraries selected. You can add 1 more.";
    } else {
      status.textContent = n + " libraries selected (maximum).";
    }
    order.forEach(function (slug) {
      var box = libs[slug].box;
      box.checked = selected.indexOf(slug) !== -1;
      box.disabled = !box.checked && n >= MAX_COMPARE;
      libs[slug].chip.classList.toggle("is-checked", box.checked);
      libs[slug].chip.classList.toggle("is-disabled", box.disabled);
    });
  }

  function clearAll() {
    selected = [];
    sync();
  }

  function toggle(slug, on) {
    var index = selected.indexOf(slug);
    if (on && index === -1 && selected.length < MAX_COMPARE) selected.push(slug);
    if (!on && index !== -1) selected.splice(index, 1);
    sync();
  }

  buildBar();
  buildDialog();

  Array.prototype.forEach.call(cards, function (card) {
    var slug = slugOf(card);
    var figure = card.querySelector(".card-figure");
    if (!slug || !figure || libs[slug]) return;
    var lib = readCard(card, slug);
    var chip = el("label", "compare-chip");
    var box = document.createElement("input");
    box.type = "checkbox";
    box.setAttribute("aria-label", "Compare " + lib.name);
    box.addEventListener("change", function () {
      toggle(slug, box.checked);
    });
    chip.appendChild(box);
    chip.appendChild(el("span", "", "Compare"));
    figure.appendChild(chip);
    lib.box = box;
    lib.chip = chip;
    libs[slug] = lib;
    order.push(slug);
  });

  sync();
})();
