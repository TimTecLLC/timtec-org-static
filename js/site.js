(function () {
  "use strict";

  var config = window.SITE_CONFIG || {};

  function text(value, fallback) {
    if (value == null) return fallback || "";
    var filled = String(value).trim();
    return filled || fallback || "";
  }

  function telHref(value) {
    var digits = String(value || "").replace(/[^\d]/g, "");
    if (digits.length === 10) return "tel:+1" + digits;
    if (digits.length === 11 && digits.charAt(0) === "1") return "tel:+" + digits;
    return "tel:" + digits;
  }

  function fillBindings() {
    document.querySelectorAll("[data-bind]").forEach(function (el) {
      var key = el.getAttribute("data-bind");
      var filled = text(config[key], el.getAttribute("data-fallback") || "");
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
        el.value = filled;
        return;
      }
      el.textContent = filled;
    });

    document.querySelectorAll("[data-bind-href]").forEach(function (el) {
      var key = el.getAttribute("data-bind-href");
      var value = config[key];
      if (!value) return;
      var prefix = el.getAttribute("data-href-prefix") || "";
      if (prefix === "tel:") {
        el.setAttribute("href", telHref(value));
      } else if (prefix === "mailto:") {
        el.setAttribute("href", "mailto:" + String(value).trim());
      } else {
        el.setAttribute("href", prefix + String(value).trim());
      }
    });

    document.querySelectorAll("[data-year]").forEach(function (el) {
      el.textContent = String(new Date().getFullYear());
    });
  }

  function siteRootPrefix() {
    var path = window.location.pathname || "/";
    if (/\.html?$/i.test(path)) path = path.replace(/[^/]+$/, "");
    if (path.slice(-1) !== "/") path += "/";
    var parts = path.split("/").filter(Boolean);
    return parts.length ? new Array(parts.length + 1).join("../") : "";
  }

  function setupCatalogNavLinks() {
    var submenu = document.querySelector(".nav-list > li.has-dropdown .submenu");
    if (!submenu || submenu.querySelector('a[href*="helix-spectra"]')) return;
    var prefix = siteRootPrefix();
    var extras = [
      { href: prefix + "a01-a02-profile/", label: "A01/A02/A03 profile" },
      { href: prefix + "helix-spectra/", label: "Helix Spectra" },
    ];
    var overview = submenu.querySelector("li");
    extras.forEach(function (item) {
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = item.href;
      a.textContent = item.label;
      li.appendChild(a);
      if (overview && overview.nextSibling) submenu.insertBefore(li, overview.nextSibling);
      else submenu.appendChild(li);
      overview = li;
    });
  }

  /* ---- Mobile menu & tool-button enhancements (shared by every page) ---- */
  var MOBILE_NAV_MQ = "(max-width: 799px)";

  function isMobileNav() {
    return window.matchMedia && window.matchMedia(MOBILE_NAV_MQ).matches;
  }

  function svgIcon(paths, cls) {
    return (
      '<svg class="' + cls + '" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' +
      paths +
      "</svg>"
    );
  }

  function setupMobileNav() {
    var toggle = document.querySelector("[data-nav-toggle]");
    var nav = document.querySelector("[data-site-nav]");
    if (!toggle || !nav) return;

    /* Menu button: crisp SVG bars that morph into an X, plus a "Menu" label. */
    toggle.innerHTML =
      '<span class="nav-toggle-icon" aria-hidden="true">' +
      '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" focusable="false">' +
      '<line class="bar bar-top" x1="4" y1="7" x2="20" y2="7"></line>' +
      '<line class="bar bar-mid" x1="4" y1="12" x2="20" y2="12"></line>' +
      '<line class="bar bar-bot" x1="4" y1="17" x2="20" y2="17"></line>' +
      "</svg></span>" +
      '<span class="nav-toggle-label" aria-hidden="true">Menu</span>';

    /* Mark the action links so CSS can style them as buttons on phones. */
    var portal = nav.querySelector('.nav-list > li > a[href*="timtec-customer-portal"]');
    var bot = nav.querySelector('.nav-list > li > a[href*="timtec-catalog-bot"]');
    if (portal) {
      portal.parentNode.classList.add("nav-action", "nav-action-portal");
      portal.insertAdjacentHTML(
        "afterbegin",
        svgIcon('<circle cx="12" cy="8" r="3.6"></circle><path d="M5 20c0-3.6 3.1-6 7-6s7 2.4 7 6"></path>', "nav-ico")
      );
    }
    if (bot) {
      bot.parentNode.classList.add("nav-action", "nav-action-bot");
      bot.insertAdjacentHTML("beforeend", svgIcon('<path d="M7 17 17 7"></path><path d="M9 7h8v8"></path>', "nav-ico nav-ico-ext"));
    }

    var backdrop = document.createElement("div");
    backdrop.className = "nav-backdrop";
    backdrop.setAttribute("aria-hidden", "true");
    backdrop.hidden = true;
    document.body.appendChild(backdrop);

    var label = toggle.querySelector(".nav-toggle-label");

    function setOpen(open) {
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      if (label) label.textContent = open ? "Close" : "Menu";
      document.documentElement.classList.toggle("nav-menu-open", open && isMobileNav());
      backdrop.hidden = !(open && isMobileNav());
      if (!open) {
        nav.querySelectorAll("[data-dropdown].is-open").forEach(function (item) {
          item.classList.remove("is-open");
          var b = item.querySelector("button.has-sub");
          if (b) b.setAttribute("aria-expanded", "false");
        });
      }
    }

    function closeMenu(returnFocus) {
      if (!nav.classList.contains("is-open")) return;
      setOpen(false);
      if (returnFocus) toggle.focus();
    }

    /* Runs after the original toggle handler, so read the resulting state. */
    toggle.addEventListener("click", function () {
      setOpen(nav.classList.contains("is-open"));
    });

    backdrop.addEventListener("click", function () {
      closeMenu(false);
    });

    document.addEventListener("click", function (event) {
      if (!isMobileNav() || !nav.classList.contains("is-open")) return;
      if (nav.contains(event.target) || toggle.contains(event.target) || backdrop.contains(event.target)) return;
      closeMenu(false);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && isMobileNav() && nav.classList.contains("is-open")) {
        closeMenu(true);
      }
    });

    nav.addEventListener("click", function (event) {
      var link = event.target.closest("a");
      if (link && isMobileNav()) closeMenu(false);
    });

    if (window.matchMedia) {
      var mq = window.matchMedia(MOBILE_NAV_MQ);
      var onChange = function () {
        if (!isMobileNav()) {
          document.documentElement.classList.remove("nav-menu-open");
          backdrop.hidden = true;
        } else if (nav.classList.contains("is-open")) {
          setOpen(true);
        }
      };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  var TOOL_ICONS = {
    structure: '<path d="M12 3.2 19.4 7.5v8.9L12 20.8 4.6 16.4V7.5Z"></path><circle cx="12" cy="12" r="2.3"></circle>',
    compound: '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"></rect><path d="M3.5 9.5h17M3.5 14.5h17M9.2 4.5v15M14.8 4.5v15"></path>',
    idsearch: '<circle cx="10.5" cy="10.5" r="6"></circle><path d="m15 15 5 5"></path><path d="M8 10.5h5"></path>',
    coa: '<path d="M14 3.5H7a1.8 1.8 0 0 0-1.8 1.8v13.4A1.8 1.8 0 0 0 7 20.5h10a1.8 1.8 0 0 0 1.8-1.8V8.3Z"></path><path d="M14 3.5v4.8h4.8"></path><path d="m8.8 14.2 2.2 2.2 4.2-4.4"></path>',
    ttbot: '<rect x="4" y="7" width="16" height="12" rx="3"></rect><path d="M12 3.5V7"></path><circle cx="9" cy="13" r="1.1" fill="currentColor"></circle><circle cx="15" cy="13" r="1.1" fill="currentColor"></circle><path d="M9.5 16.2h5"></path>',
    sds: '<path d="M12 3.2 19 6v5.4c0 4.3-2.9 7.6-7 9.4-4.1-1.8-7-5.1-7-9.4V6Z"></path><path d="M12 8.2v4.3"></path><circle cx="12" cy="15.6" r="0.9" fill="currentColor"></circle>',
    spectra: '<path d="M3.5 17.5h3l2-9 2.5 12 2.5-8 1.8 5h5.2"></path>'
  };

  function setupToolIcons() {
    document.querySelectorAll(".tool-btn").forEach(function (btn) {
      if (btn.querySelector(".tool-ico")) return;
      var key = null;
      Object.keys(TOOL_ICONS).forEach(function (k) {
        if (!key && btn.classList.contains(k)) key = k;
      });
      if (!key) return;
      var badge = document.createElement("span");
      badge.className = "tool-ico";
      badge.setAttribute("aria-hidden", "true");
      badge.innerHTML = svgIcon(TOOL_ICONS[key], "tool-ico-svg");
      btn.insertBefore(badge, btn.firstChild);
      var text = document.createElement("span");
      text.className = "tool-label";
      while (badge.nextSibling) text.appendChild(badge.nextSibling);
      btn.appendChild(text);
    });
  }

  function setupNav() {
    var toggle = document.querySelector("[data-nav-toggle]");
    var nav = document.querySelector("[data-site-nav]");
    if (toggle && nav) {
      toggle.addEventListener("click", function () {
        var open = nav.classList.toggle("is-open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }

    document.querySelectorAll("[data-dropdown]").forEach(function (item) {
      var button = item.querySelector("button.has-sub");
      if (!button) return;
      button.addEventListener("click", function (event) {
        event.preventDefault();
        var willOpen = !item.classList.contains("is-open");
        document.querySelectorAll("[data-dropdown].is-open").forEach(function (other) {
          if (other !== item) other.classList.remove("is-open");
        });
        item.classList.toggle("is-open", willOpen);
        button.setAttribute("aria-expanded", willOpen ? "true" : "false");
      });
    });

    document.addEventListener("click", function (event) {
      if (event.target.closest("[data-dropdown]") || event.target.closest("[data-nav-toggle]")) {
        return;
      }
      document.querySelectorAll("[data-dropdown].is-open").forEach(function (item) {
        item.classList.remove("is-open");
        var button = item.querySelector("button.has-sub");
        if (button) button.setAttribute("aria-expanded", "false");
      });
    });
  }

  var INQUIRY_URL = "https://structure.timtec.org/api/inquiry";
  var MAX_FILE_BYTES = 10 * 1024 * 1024;
  var FILE_EXTS = [".sdf", ".mol", ".smi", ".csv", ".xlsx"];

  function fieldValue(form, name) {
    var el = form.querySelector("[name='" + name + "']");
    if (!el || el.value == null) return "";
    return String(el.value);
  }

  function fileExtension(name) {
    var base = String(name || "").toLowerCase();
    var dot = base.lastIndexOf(".");
    return dot === -1 ? "" : base.slice(dot);
  }

  function selectedFile(form) {
    var input = form.querySelector("input[type='file'][name='file']");
    if (!input || !input.files || !input.files.length) return null;
    return input.files[0];
  }

  function mailtoHref(fields) {
    var lines = ["Name: " + fields.name];
    if (fields.institution) lines.push("Institution: " + fields.institution);
    lines.push("Email: " + fields.email);
    if (fields.phone) lines.push("Phone: " + fields.phone);
    lines.push("Topic: " + fields.topic);
    lines.push("");
    lines.push(fields.message);
    lines.push("");
    lines.push(
      fields.fileName
        ? "A structure file (" + fields.fileName + ") was selected on the website form. Please attach it to this email."
        : "If sending SDF, MOL, SMILES, CSV, or other structure files, attach them to this email with TimTec IDs and required amounts in mg/g."
    );
    var body = lines.join("\n");
    var subject = "TimTec website inquiry — " + (fields.topic || "Inquiry");
    return (
      "mailto:" +
      encodeURIComponent(config.EMAIL || "timtec@timtec.org") +
      "?subject=" +
      encodeURIComponent(subject) +
      "&body=" +
      encodeURIComponent(body)
    );
  }

  function showMailtoFallback(status, href) {
    if (!status) return;
    status.className = "form-status error";
    status.textContent = "";
    status.appendChild(document.createTextNode("The inquiry could not be sent. "));
    var link = document.createElement("a");
    link.href = href;
    link.textContent = "Email timtec@timtec.org";
    status.appendChild(link);
    status.appendChild(document.createTextNode(" instead."));
  }

  function normalizeTopic(value) {
    return String(value || "")
      .trim()
      .toLowerCase()
      .replace(/[-_]+/g, " ")
      .replace(/\s+/g, " ");
  }

  function topicFromLocation() {
    var params = new URLSearchParams(window.location.search || "");
    var topic = params.get("topic") || "";
    var hash = window.location.hash || "";
    if (!topic && hash.indexOf("?") !== -1) {
      var hashParams = new URLSearchParams(hash.slice(hash.indexOf("?") + 1));
      topic = hashParams.get("topic") || "";
    }
    return topic;
  }

  function preselectInquiryTopic() {
    var topicParam = topicFromLocation();
    if (!topicParam) {
      return;
    }
    var wanted = normalizeTopic(topicParam);
    var forms = document.querySelectorAll("[data-mailto-form]");
    var selected = false;
    forms.forEach(function (form) {
      var select = form.querySelector("select[name='topic']");
      if (!select) return;
      var match = null;
      Array.prototype.forEach.call(select.options, function (opt) {
        var label = normalizeTopic(opt.text);
        var value = normalizeTopic(opt.value);
        if (label === wanted || value === wanted) {
          match = opt;
        }
      });
      if (!match) {
        Array.prototype.forEach.call(select.options, function (opt) {
          var label = normalizeTopic(opt.text);
          if (!match && (label.indexOf(wanted) !== -1 || wanted.indexOf(label) !== -1)) {
            match = opt;
          }
        });
      }
      if (match) {
        select.value = match.value;
        selected = true;
      }
    });
    var target = document.getElementById("inquiry") || (forms[0] || null);
    if (target && (selected || /inquiry/i.test(window.location.hash || ""))) {
      if (typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  }

  // Screening-collection pages link here as /contact/?topic=library&collection=<slug>.
  // Show the collection name in the form and start the message with it, so the
  // inquiry reaches TimTec naming the library even if the visitor edits nothing.
  var COLLECTION_NAMES = {
    "npl-800": "NPL-800 Natural Product Library",
    "apexscreen": "ApexScreen",
    "actiglobe-50k": "ActiGlobe-50K",
    "actiprobe-10k": "ActiProbe-10K",
    "ms-10000": "MS-10000",
    "ndl-3040": "NDL-3040 Natural Derivatives Library",
    "fl-500": "FL-500",
    "fbl": "FBL (Fragment-Based Library)",
    "mac-15000": "MAC-15000 Macrocycles",
    "actitarg-g": "ActiTarg-G",
    "actitarg-k": "ActiTarg-K",
    "actitarg-p": "ActiTarg-P",
    "actitarg-s": "ActiTarg-S",
    "actitarg-i": "ActiTarg-I",
    "actitarg-n": "ActiTarg-N",
    "actitarg-h": "ActiTarg-H",
    "actitarg-cns": "ActiTarg-CNS",
  };
  var COLLECTION_ALIASES = {
    "natural-compound-library-npl-800": "npl-800",
    "apexscreen-5040": "apexscreen",
    "acti-globe-50-k": "actiglobe-50k",
    "myriascreen": "ms-10000",
    "fbl-3200": "fbl",
  };

  function collectionFromLocation() {
    var params = new URLSearchParams(window.location.search || "");
    var value = params.get("collection") || params.get("library") || "";
    var hash = window.location.hash || "";
    if (!value && hash.indexOf("?") !== -1) {
      var hashParams = new URLSearchParams(hash.slice(hash.indexOf("?") + 1));
      value = hashParams.get("collection") || hashParams.get("library") || "";
    }
    return String(value).trim();
  }

  function collectionKey(value) {
    var key = String(value || "")
      .trim()
      .toLowerCase()
      .replace(/[\s_]+/g, "-");
    if (COLLECTION_ALIASES[key]) key = COLLECTION_ALIASES[key];
    return COLLECTION_NAMES[key] ? key : "";
  }

  function preselectInquiryCollection() {
    var key = collectionKey(collectionFromLocation());
    if (!key) return;
    var name = COLLECTION_NAMES[key];
    var forms = document.querySelectorAll("[data-mailto-form]");
    forms.forEach(function (form) {
      var select = form.querySelector("select[name='topic']");
      if (select && !topicFromLocation()) {
        Array.prototype.forEach.call(select.options, function (opt) {
          if (normalizeTopic(opt.text) === "screening library") select.value = opt.value;
        });
      }
      var note = form.querySelector("[data-collection-context]");
      if (!note) {
        note = document.createElement("p");
        note.className = "note";
        note.setAttribute("data-collection-context", "");
        var anchorEl = select ? select.nextSibling : null;
        if (select && select.parentNode) {
          select.parentNode.insertBefore(note, anchorEl);
          select.parentNode.insertBefore(document.createTextNode("\n"), anchorEl);
        } else {
          form.appendChild(note);
        }
      }
      note.textContent = "Collection: " + name;
      note.hidden = false;

      var message = form.querySelector("textarea[name='message']");
      if (message && !String(message.value || "").trim()) {
        message.value = "Collection: " + name + "\n\n";
      }
    });
  }

  function setupForms() {
    document.querySelectorAll("[data-mailto-form]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var status = form.querySelector("[data-form-status]");
        var button = form.querySelector("button[type='submit']");
        var honey = form.querySelector("[name='website']");
        if (honey && honey.value) {
          return;
        }
        var fields = {
          name: fieldValue(form, "name").trim(),
          institution: fieldValue(form, "institution").trim(),
          email: fieldValue(form, "email").trim(),
          phone: fieldValue(form, "phone").trim(),
          topic: fieldValue(form, "topic").trim() || "Inquiry",
          message: fieldValue(form, "message").trim(),
          website: honey ? honey.value : "",
          fileName: "",
        };
        if (!fields.email) {
          if (status) {
            status.textContent = "Email is required.";
            status.className = "form-status error";
          }
          return;
        }
        if (!fields.name || !fields.message) {
          if (status) {
            status.textContent = "Please complete name, email, and message.";
            status.className = "form-status error";
          }
          return;
        }
        var file = selectedFile(form);
        if (file) {
          var ext = fileExtension(file.name);
          if (FILE_EXTS.indexOf(ext) === -1) {
            if (status) {
              status.textContent = "Attach a .sdf, .mol, .smi, .csv, or .xlsx file.";
              status.className = "form-status error";
            }
            return;
          }
          if (file.size > MAX_FILE_BYTES) {
            if (status) {
              status.textContent = "That file is over 10 MB.";
              status.className = "form-status error";
            }
            return;
          }
          fields.fileName = file.name;
        }

        var href = mailtoHref(fields);
        if (button) button.disabled = true;
        if (status) {
          status.textContent = "Sending…";
          status.className = "form-status";
        }

        var payload;
        var init = { method: "POST" };
        if (file) {
          payload = new FormData();
          payload.append("name", fields.name);
          payload.append("institution", fields.institution);
          payload.append("email", fields.email);
          payload.append("phone", fields.phone);
          payload.append("topic", fields.topic);
          payload.append("message", fields.message);
          payload.append("website", fields.website);
          payload.append("file", file, file.name);
          init.body = payload;
        } else {
          init.headers = { "Content-Type": "application/json" };
          init.body = JSON.stringify({
            name: fields.name,
            institution: fields.institution,
            email: fields.email,
            phone: fields.phone,
            topic: fields.topic,
            message: fields.message,
            website: fields.website,
          });
        }

        fetch(INQUIRY_URL, init)
          .then(function (res) {
            return res.text().then(function (text) {
              var data = null;
              if (text) {
                try {
                  data = JSON.parse(text);
                } catch (err) {
                  data = null;
                }
              }
              if (!res.ok || (data && (data.ok === false || data.error))) {
                throw new Error("inquiry_failed");
              }
            });
          })
          .then(function () {
            if (status) {
              status.textContent = "Inquiry sent.";
              status.className = "form-status ok";
            }
            form.reset();
          })
          .catch(function () {
            showMailtoFallback(status, href);
          })
          .then(function () {
            if (button) button.disabled = false;
          });
      });
    });
  }

  function setupCustomerStrip() {
    var group = document.querySelector("[data-customer-group]");
    var track = document.querySelector("[data-customer-track]");
    var strip = document.querySelector("[data-customer-strip]");
    if (!group) return;

    var extras = Array.isArray(window.TIMTEC_EXTRA_CUSTOMERS) ? window.TIMTEC_EXTRA_CUSTOMERS : [];
    extras.forEach(function (item) {
      if (!item || !item.name) return;
      var name = String(item.name).trim();
      if (!name) return;
      if (/^(molport|mcule)$/i.test(name)) return;
      var key = name.toLowerCase();
      var already = Array.prototype.some.call(group.querySelectorAll("[data-customer-name]"), function (el) {
        return (el.getAttribute("data-customer-name") || "").toLowerCase() === key;
      });
      if (already) return;
      var cell = document.createElement("li");
      cell.className = "logo-cell text-tile";
      cell.setAttribute("data-customer-name", key);
      cell.setAttribute("data-sort", key);
      var label = document.createElement("span");
      label.className = "org-name";
      label.textContent = name;
      cell.appendChild(label);
      group.appendChild(cell);
    });

    Array.prototype.forEach.call(group.querySelectorAll(".logo-cell"), function (cell) {
      if (cell.querySelector("img")) {
        cell.classList.remove("text-tile");
        Array.prototype.forEach.call(cell.querySelectorAll(".org-name"), function (label) {
          label.parentNode.removeChild(label);
        });
      }
    });

    var cells = Array.prototype.slice.call(group.children);
    cells.sort(function (a, b) {
      return (a.getAttribute("data-sort") || "").localeCompare(b.getAttribute("data-sort") || "", "en", {
        sensitivity: "base",
      });
    });
    cells.forEach(function (cell) {
      group.appendChild(cell);
    });

    var index = document.querySelector("[data-customer-index]");
    if (index) {
      index.innerHTML = "";
      cells.forEach(function (cell) {
        var li = document.createElement("li");
        var nameEl = cell.querySelector(".org-name");
        var img = cell.querySelector("img");
        li.textContent = (nameEl && nameEl.textContent) || (img && (img.getAttribute("alt") || img.getAttribute("title"))) || "";
        if (li.textContent) index.appendChild(li);
      });
    }

    if (track && strip && cells.length) {
      var clone = group.cloneNode(true);
      clone.removeAttribute("data-customer-group");
      clone.setAttribute("aria-hidden", "true");
      track.appendChild(clone);
      strip.style.setProperty("--strip-duration", "120s");
      function setPaused(paused) {
        track.style.animationPlayState = paused ? "paused" : "running";
        strip.classList.toggle("is-paused", paused);
      }
      strip.addEventListener("pointerenter", function () {
        setPaused(true);
      });
      strip.addEventListener("pointerleave", function () {
        setPaused(false);
      });
    }
  }

  function normalizeSiteUrl(url) {
    return String(url || "").replace(/\/$/, "");
  }

  function pagePath() {
    var pathname = "/";
    try {
      pathname = window.location.pathname || "/";
    } catch (err) {
      pathname = "/";
    }
    var previewPrefix = "/timtec-org-static";
    if (pathname === previewPrefix || pathname.indexOf(previewPrefix + "/") === 0) {
      pathname = pathname.slice(previewPrefix.length) || "/";
    }
    if (!pathname || pathname.charAt(0) !== "/") {
      pathname = "/" + pathname;
    }
    if (/\/index\.html$/i.test(pathname)) {
      pathname = pathname.replace(/\/index\.html$/i, "/");
    }
    if (/\/404\.html$/i.test(pathname)) {
      pathname = "/";
    }
    if (pathname !== "/" && pathname.indexOf(".") === -1 && pathname.charAt(pathname.length - 1) !== "/") {
      pathname += "/";
    }
    return pathname || "/";
  }

  function applySiteUrls() {
    var siteUrl = normalizeSiteUrl(config.SITE_URL || config.PRODUCTION_URL || "https://www.timtec.org");
    var path = pagePath();
    var pageUrl = siteUrl + (path === "/" ? "/" : path);
    var logoUrl = siteUrl + "/assets/logo.jpg";

    var canonical = document.querySelector('link[rel="canonical"]');
    if (canonical) {
      var existing = canonical.getAttribute("href") || "";
      var query = "";
      var qIndex = existing.indexOf("?");
      if (qIndex !== -1) {
        query = existing.slice(qIndex);
        canonical.setAttribute("href", siteUrl + "/" + query);
      } else {
        canonical.setAttribute("href", pageUrl);
      }
    }

    var ogUrl = document.querySelector('meta[property="og:url"]');
    if (!ogUrl) {
      ogUrl = document.createElement("meta");
      ogUrl.setAttribute("property", "og:url");
      var after = document.querySelector('meta[property="og:type"]') || canonical;
      if (after && after.parentNode) {
        after.parentNode.insertBefore(ogUrl, after.nextSibling);
      } else if (document.head) {
        document.head.appendChild(ogUrl);
      }
    }
    if (ogUrl) {
      ogUrl.setAttribute("content", (canonical && canonical.getAttribute("href")) || pageUrl);
    }

    var ogImage = document.querySelector('meta[property="og:image"]');
    if (ogImage) {
      ogImage.setAttribute("content", logoUrl);
    }

    document.querySelectorAll('script[type="application/ld+json"]').forEach(function (script) {
      try {
        var data = JSON.parse(script.textContent);
        if (!data || typeof data !== "object") return;
        if (data.url) data.url = siteUrl + "/";
        if (data.logo) data.logo = logoUrl;
        script.textContent = JSON.stringify(data);
      } catch (err) {
        /* leave static JSON-LD */
      }
    });
  }

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") || "lab-teal";
  }

  function setupThemeChrome() {
    var theme = currentTheme();
    document.querySelectorAll("[data-theme-set]").forEach(function (el) {
      var id = el.getAttribute("data-theme-set");
      if (id === theme) {
        el.classList.add("is-current");
        el.setAttribute("aria-current", "true");
      }
      el.addEventListener("click", function () {
        try {
          window.localStorage.setItem("timtec-theme-v2", id);
        } catch (err) {
          /* ignore */
        }
      });
    });
  }

  function loadHeroParticles() {
    if (window.TIMTEC_PARTICLES_LOADING) return;
    if (!document.querySelector("section.hero, section.page-hero")) return;

    var siteScript = document.querySelector('script[src*="js/site.js"]');
    if (!siteScript) return;

    var src = siteScript.getAttribute("src") || siteScript.src || "";
    var base = src.replace(/[#?].*$/, "").replace(/[^/]+$/, "");
    if (!base) return;

    window.TIMTEC_PARTICLES_LOADING = true;

    function inject(filename, onload) {
      var script = document.createElement("script");
      script.src = base + filename;
      if (onload) script.onload = onload;
      (document.body || document.documentElement).appendChild(script);
    }

    inject("vendor/particles.min.js", function () {
      inject("hero-particles.js");
    });
  }

  function loadSiteStatus() {
    if (window.TIMTEC_SITE_STATUS_LOADING || window.TIMTEC_SITE_STATUS_STARTED) return;

    var siteScript = document.querySelector('script[src*="js/site.js"]');
    if (!siteScript) return;

    var src = siteScript.getAttribute("src") || siteScript.src || "";
    var base = src.replace(/[#?].*$/, "").replace(/[^/]+$/, "");
    if (!base) return;

    window.TIMTEC_SITE_STATUS_LOADING = true;
    var script = document.createElement("script");
    script.src = base + "site-status.js";
    script.defer = true;
    (document.body || document.documentElement).appendChild(script);
  }

  fillBindings();
  applySiteUrls();
  setupThemeChrome();
  setupCatalogNavLinks();
  setupNav();
  setupMobileNav();
  setupToolIcons();
  setupForms();
  preselectInquiryTopic();
  preselectInquiryCollection();
  setupCustomerStrip();
  loadHeroParticles();
  loadSiteStatus();
})();


