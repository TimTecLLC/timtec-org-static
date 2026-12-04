/* Daughter-plate layout visualizer for the Services page (96 / 384 wells).
 * Outer columns are left empty for DMSO / assay controls:
 *   96-well: columns 1 and 12; 384-well: columns 1, 2, 23 and 24.
 */
(function () {
  "use strict";

  var root = document.querySelector("[data-plate-viz]");
  if (!root) return;

  var FORMATS = {
    96: { rows: 8, cols: 12, controlCols: [1, 12] },
    384: { rows: 16, cols: 24, controlCols: [1, 2, 23, 24] }
  };

  var grid = root.querySelector("[data-plate-grid]");
  var countLine = root.querySelector("[data-plate-count]");
  var readout = root.querySelector("[data-plate-readout]");
  var buttons = root.querySelectorAll("[data-plate-size]");
  var current = 96;
  var cells = [];

  function rowName(index) {
    return String.fromCharCode(65 + index);
  }

  function isControl(fmt, col) {
    return fmt.controlCols.indexOf(col) !== -1;
  }

  function showLabel(fmt, col) {
    if (fmt.cols <= 12) return true;
    return col === 1 || col === 2 || col === 23 || col === 24 || col % 4 === 0;
  }

  function describe(id, control) {
    return "Well " + id + (control ? ": empty, reserved for DMSO / assay control" : ": sample well");
  }

  function setReadout(cell) {
    readout.textContent = describe(cell.getAttribute("data-well"), cell.getAttribute("data-control") === "true");
  }

  function focusCell(r, c) {
    var fmt = FORMATS[current];
    if (r < 0 || c < 0 || r >= fmt.rows || c >= fmt.cols) return;
    var next = cells[r * fmt.cols + c];
    if (!next) return;
    cells.forEach(function (cell) {
      cell.tabIndex = -1;
    });
    next.tabIndex = 0;
    next.focus();
  }

  function onKey(event) {
    var cell = event.target;
    var r = Number(cell.getAttribute("data-r"));
    var c = Number(cell.getAttribute("data-c"));
    var handled = true;
    if (event.key === "ArrowRight") focusCell(r, c + 1);
    else if (event.key === "ArrowLeft") focusCell(r, c - 1);
    else if (event.key === "ArrowDown") focusCell(r + 1, c);
    else if (event.key === "ArrowUp") focusCell(r - 1, c);
    else if (event.key === "Home") focusCell(r, 0);
    else if (event.key === "End") focusCell(r, FORMATS[current].cols - 1);
    else handled = false;
    if (handled) event.preventDefault();
  }

  function render(size) {
    current = size;
    var fmt = FORMATS[size];
    grid.textContent = "";
    grid.style.setProperty("--plate-cols", fmt.cols);
    grid.setAttribute("aria-label", size + "-well plate layout");
    grid.className = "plate-grid plate-" + size;
    cells = [];

    var headRow = document.createElement("div");
    headRow.className = "plate-row plate-head";
    headRow.setAttribute("role", "row");
    var corner = document.createElement("span");
    corner.className = "plate-label";
    corner.setAttribute("role", "presentation");
    headRow.appendChild(corner);
    for (var c = 1; c <= fmt.cols; c++) {
      var colLabel = document.createElement("span");
      colLabel.className = "plate-label";
      colLabel.setAttribute("role", "columnheader");
      colLabel.textContent = showLabel(fmt, c) ? String(c) : "";
      if (!showLabel(fmt, c)) colLabel.setAttribute("aria-label", String(c));
      headRow.appendChild(colLabel);
    }
    grid.appendChild(headRow);

    var sample = 0;
    var control = 0;
    for (var r = 0; r < fmt.rows; r++) {
      var row = document.createElement("div");
      row.className = "plate-row";
      row.setAttribute("role", "row");
      var rl = document.createElement("span");
      rl.className = "plate-label";
      rl.setAttribute("role", "rowheader");
      rl.textContent = rowName(r);
      row.appendChild(rl);
      for (var col = 1; col <= fmt.cols; col++) {
        var ctrl = isControl(fmt, col);
        var id = rowName(r) + col;
        var cell = document.createElement("span");
        cell.className = "plate-well " + (ctrl ? "is-control" : "is-sample");
        cell.setAttribute("role", "gridcell");
        cell.setAttribute("data-well", id);
        cell.setAttribute("data-control", ctrl ? "true" : "false");
        cell.setAttribute("data-r", String(r));
        cell.setAttribute("data-c", String(col - 1));
        cell.setAttribute("aria-label", describe(id, ctrl));
        cell.title = id;
        cell.tabIndex = r === 0 && col === 1 ? 0 : -1;
        row.appendChild(cell);
        cells.push(cell);
        if (ctrl) control++;
        else sample++;
      }
      grid.appendChild(row);
    }

    countLine.textContent =
      size + "-well plate: " + sample + " compound wells + " + control + " control wells (" + (sample + control) + " total).";
    readout.textContent = "Hover or tap a well to see its ID.";
    Array.prototype.forEach.call(buttons, function (btn) {
      btn.setAttribute("aria-pressed", Number(btn.getAttribute("data-plate-size")) === size ? "true" : "false");
    });
  }

  function cellFrom(event) {
    var node = event.target;
    return node && node.classList && node.classList.contains("plate-well") ? node : null;
  }

  grid.addEventListener("mouseover", function (event) {
    var cell = cellFrom(event);
    if (cell) setReadout(cell);
  });
  grid.addEventListener("click", function (event) {
    var cell = cellFrom(event);
    if (cell) setReadout(cell);
  });
  grid.addEventListener("focusin", function (event) {
    var cell = cellFrom(event);
    if (cell) setReadout(cell);
  });
  grid.addEventListener("keydown", function (event) {
    if (cellFrom(event)) onKey(event);
  });

  Array.prototype.forEach.call(buttons, function (btn) {
    btn.addEventListener("click", function () {
      render(Number(btn.getAttribute("data-plate-size")));
    });
  });

  render(96);
})();
