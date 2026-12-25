/* TimTec LLC — holiday postcard visibility, expiry, and dismissal.
 * Shows #holiday-postcard on the homepage through Jan 5, 2027, 11:59:59 PM ET.
 * Testing: ?holiday=1 force-shows (even after expiry or dismissal); ?holiday=0 force-hides.
 * The × button hides the postcard for the rest of the browser session. */
(function () {
  "use strict";

  var END = Date.parse("2027-01-05T23:59:59-05:00");
  var KEY = "timtec_holiday_2026_dismissed";

  var section = document.getElementById("holiday-postcard");
  if (!section) return;

  var force = null;
  try {
    force = new URLSearchParams(window.location.search).get("holiday");
  } catch (err) {
    force = null;
  }

  function dismissed() {
    try {
      return window.sessionStorage.getItem(KEY) === "1";
    } catch (err) {
      return false;
    }
  }

  function shouldShow() {
    if (force === "0") return false;
    if (force === "1") return true;
    if (Date.now() > END) return false;
    return !dismissed();
  }

  function hide(animate) {
    var card = section.querySelector(".holiday-postcard");
    var reduce = false;
    try {
      reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (err) {
      reduce = false;
    }
    if (!animate || reduce || !card) {
      section.hidden = true;
      return;
    }
    section.style.maxHeight = section.offsetHeight + "px";
    section.style.overflow = "hidden";
    card.classList.add("is-hiding");
    window.requestAnimationFrame(function () {
      section.style.transition = "max-height 0.42s ease, padding 0.42s ease";
      section.style.maxHeight = "0px";
      section.style.paddingTop = "0px";
      section.style.paddingBottom = "0px";
    });
    window.setTimeout(function () {
      section.hidden = true;
      section.style.maxHeight = "";
      section.style.overflow = "";
      section.style.transition = "";
      section.style.paddingTop = "";
      section.style.paddingBottom = "";
      card.classList.remove("is-hiding");
    }, 460);
  }

  if (shouldShow()) {
    section.hidden = false;
  } else {
    section.hidden = true;
  }

  var close = section.querySelector("[data-holiday-close]");
  if (close) {
    close.addEventListener("click", function () {
      try {
        window.sessionStorage.setItem(KEY, "1");
      } catch (err) {
        /* ignore private mode / quota */
      }
      hide(true);
    });
  }
})();
