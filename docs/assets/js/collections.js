/* Oak & Scroll — collections index. Static rows are written by scripts/sync_catalog.py;
   this adds each collection's question and its four most-used templates. */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    var OS = window.OS, root = document.querySelector("[data-collection-list]");
    OS.collections().then(function (c) {
      root.innerHTML = c.list.map(function (col, i) {
        var top = c.items.filter(function (x) { return x.collection === col.slug; }).slice(0, 4);
        var href = "/collections/" + encodeURIComponent(col.slug) + "/";
        return '<li class="reveal"><div class="col-row">' +
          '<span class="j-n num">' + String(i + 1).padStart(2, "0") + "</span>" +
          '<div><h2><a href="' + href + '">' + OS.esc(col.name) + "</a></h2>" +
          (col.question ? '<p class="col-q">' + OS.esc(col.question) + "</p>" : "") +
          "<p>" + OS.esc(col.summary) + "</p>" +
          '<p class="col-count num">' + OS.fmt(col.count) + (col.count === 1 ? " template" : " templates") + "</p></div>" +
          '<ul class="col-items">' + top.map(function (t) {
            return '<li><a href="' + OS.url(t.slug) + '">' + OS.esc(t.name) + "</a></li>";
          }).join("") + '<li><a class="link-arrow" href="' + href + '">View all ' + OS.fmt(col.count) + ' <span class="arrow" aria-hidden="true">&rarr;</span></a></li></ul>' +
          "</div></li>";
      }).join("");
      OS.observe(root);
    });
  });
})();
