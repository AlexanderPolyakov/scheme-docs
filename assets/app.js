(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // ---- sidebar tabs
  $$(".tab").forEach(function (t) {
    t.addEventListener("click", function () {
      $$(".tab").forEach(function (x) { x.classList.toggle("active", x === t); });
      $$(".nav-panel").forEach(function (p) { p.classList.toggle("active", p.dataset.panel === t.dataset.tab); });
    });
  });

  // keep sidebar scroll position across page loads; reveal current item
  var nav = $("#sidebar-nav");
  try {
    var saved = sessionStorage.getItem("navScroll");
    if (nav && saved !== null) nav.scrollTop = +saved;
    window.addEventListener("beforeunload", function () { sessionStorage.setItem("navScroll", nav.scrollTop); });
  } catch (e) {}
  var cur = $(".nav-panel li.current");
  if (nav && cur) {
    var r = cur.getBoundingClientRect(), nr = nav.getBoundingClientRect();
    if (r.top < nr.top || r.top > nr.bottom - 60) nav.scrollTop += r.top - nr.top - 80;
  }

  // ---- theme
  var tb = $("#theme-btn");
  if (tb) tb.addEventListener("click", function () {
    var dark = document.documentElement.classList.toggle("dark");
    try { localStorage.setItem("theme", dark ? "dark" : "light"); } catch (e) {}
  });

  // ---- mobile menu
  var mb = $("#menu-btn");
  if (mb) mb.addEventListener("click", function () { document.body.classList.toggle("sidebar-open"); });
  $("#content").addEventListener("click", function (e) {
    if (document.body.classList.contains("sidebar-open") && e.target !== mb) document.body.classList.remove("sidebar-open");
  });

  // ---- copy buttons (copies code without result/output annotations)
  $$(".copy").forEach(function (b) {
    b.addEventListener("click", function () {
      var pre = b.parentNode.querySelector("pre");
      var clone = pre.cloneNode(true);
      $$(".res, .out", clone).forEach(function (n) { n.remove(); });
      var text = clone.textContent.replace(/[ \t]+$/gm, "").replace(/\n{3,}/g, "\n\n").trim() + "\n";
      navigator.clipboard.writeText(text).then(function () {
        b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1200);
      });
    });
  });

  // ---- highlight the sidebar sub-entry for the section in view
  var subLinks = $$(".nav-panel li.current .nav-sub a");
  if (subLinks.length && "IntersectionObserver" in window) {
    var map = {};
    subLinks.forEach(function (a) { map[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
    var obs = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) {
        if (en.isIntersecting && map[en.target.id]) {
          subLinks.forEach(function (a) { a.classList.remove("active"); });
          map[en.target.id].classList.add("active");
        }
      });
    }, { rootMargin: "0px 0px -75% 0px" });
    Object.keys(map).forEach(function (id) { var el = document.getElementById(id); if (el) obs.observe(el); });
  }

  // ---- search
  var input = $("#search-input"), box = $("#search-results");
  var idx = window.SEARCH_INDEX || [];
  var sel = -1, shown = [];
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function score(item, q, words) {
    var n = item.n.toLowerCase();
    var s = 0;
    if (n === q) s = 1000;
    else if (n.indexOf(q) === 0) s = 600 - n.length;
    else if (n.indexOf(q) > 0) s = 400 - n.indexOf(q) - n.length / 10;
    else {
      // all words must match somewhere
      var hay = (n + " " + (item.s || "") + " " + item.p).toLowerCase();
      for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return 0;
      s = 100;
      if (words.every(function (w) { return n.indexOf(w) >= 0; })) s = 250 - n.length / 10;
    }
    if (item.k === "page") s += 50;
    if (item.k === "section") s -= 30;
    if (/^R7RS|^\(scheme/.test(item.l || "") ) s += 5;
    return s;
  }
  function hilite(name, q) {
    var i = name.toLowerCase().indexOf(q);
    if (i < 0 || !q) return esc(name);
    return esc(name.slice(0, i)) + "<mark>" + esc(name.slice(i, i + q.length)) + "</mark>" + esc(name.slice(i + q.length));
  }
  function run() {
    var q = input.value.trim().toLowerCase();
    if (!q) { box.hidden = true; nav.hidden = false; return; }
    var words = q.split(/\s+/);
    var res = [];
    for (var i = 0; i < idx.length; i++) {
      var s = score(idx[i], q, words);
      if (s > 0) res.push([s, idx[i]]);
    }
    res.sort(function (a, b) { return b[0] - a[0]; });
    shown = res.slice(0, 60).map(function (r) { return r[1]; });
    sel = shown.length ? 0 : -1;
    box.innerHTML = shown.length ? shown.map(function (it, k) {
      return '<a class="sr' + (k === sel ? " sel" : "") + '" href="' + esc(it.u) + '"><span class="sr-name">' + hilite(it.n, q) +
        '</span><span class="sr-kind">' + esc(it.k) + '</span><span class="sr-where">' + esc(it.p) + (it.l ? " · " + esc(it.l) : "") +
        '</span>' + (it.s ? '<span class="sr-sum">' + esc(it.s.replace(/`/g, "")) + "</span>" : "") + "</a>";
    }).join("") : '<div class="sr-none">No results for “' + esc(q) + '”</div>';
    box.hidden = false; nav.hidden = true;
  }
  function move(d) {
    var items = $$(".sr", box);
    if (!items.length) return;
    sel = (sel + d + items.length) % items.length;
    items.forEach(function (a, k) { a.classList.toggle("sel", k === sel); });
    items[sel].scrollIntoView({ block: "nearest" });
  }
  if (input) {
    var qm = /[?&]q=([^&]*)/.exec(location.search);
    if (qm) { input.value = decodeURIComponent(qm[1].replace(/\+/g, " ")); run(); }
    input.addEventListener("input", run);
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { move(1); e.preventDefault(); }
      else if (e.key === "ArrowUp") { move(-1); e.preventDefault(); }
      else if (e.key === "Enter") { var a = $$(".sr", box)[sel]; if (a) location.href = a.href; }
      else if (e.key === "Escape") { input.value = ""; run(); input.blur(); }
    });
    document.addEventListener("keydown", function (e) {
      if ((e.key === "/" || (e.key === "k" && (e.ctrlKey || e.metaKey))) && document.activeElement !== input) {
        e.preventDefault();
        document.body.classList.add("sidebar-open");
        input.focus(); input.select();
      }
    });
  }
})();
