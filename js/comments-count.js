/* 真实评论数水合：读取 Actions 生成的 /comments-count.json，
   把 data-comment-total 元素更新为“站内精选 + GitHub 评论”总数。 */
(function () {
  "use strict";

  function num(v) {
    var n = parseInt(v, 10);
    return isNaN(n) ? 0 : n;
  }

  fetch("/comments-count.json", { cache: "no-store" })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      if (!d || !d.comments) return;
      var c = d.comments;

      document.querySelectorAll("[data-comment-total]").forEach(function (el) {
        var slug = el.getAttribute("data-comment-total");
        var seed = num(el.getAttribute("data-seed"));
        var gh = c[slug] ? num(c[slug].count) : 0;
        el.textContent = String(seed + gh);
      });

      document.querySelectorAll("[data-gh-count]").forEach(function (el) {
        var slug = el.getAttribute("data-gh-count");
        var gh = c[slug] ? num(c[slug].count) : 0;
        el.textContent = String(gh);
      });
    })
    .catch(function () {});
})();
