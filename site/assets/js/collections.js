/* Oak & Scroll — collections index. Rows (with thumbnails) are static, written by scripts/sync_catalog.py;
   this adds each collection's first four templates as links. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS, root = document.querySelector("[data-collection-list]");
    if (!root) return;
    OS.catalog().then(function (items) {
      root.querySelectorAll(".col-row").forEach(function (row) {
        var a = row.querySelector("h2 a");
        var m = a && a.getAttribute("href").match(/\/collections\/([^/]+)\//);
        if (!m || row.querySelector(".col-items")) return;
        var top = items.filter(function (x) { return x.collection === m[1]; }).slice(0, 4);
        var ul = document.createElement("ul");
        ul.className = "col-items";
        ul.innerHTML = top.map(function (t) { return '<li><a href="' + OS.url(t.slug) + '">' + OS.esc(OS.nbh(t.name)) + "</a></li>"; }).join("") +
          '<li><a class="link-arrow" href="' + a.getAttribute("href") + '">View the collection <span class="arrow" aria-hidden="true">&rarr;</span></a></li>';
        row.appendChild(ul);
      });
    });
  });
})();
