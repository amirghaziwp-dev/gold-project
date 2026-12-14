// به‌روزرسانی جدول نرخ بدون رفرش صفحه (هر ۵ ثانیه)
(function () {
  var table = document.getElementById("price-table");
  if (!table) return;
  var url = table.getAttribute("data-url");

  function update() {
    fetch(url, { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        data.rows.forEach(function (row) {
          var tr = table.querySelector('tr[data-id="' + row.id + '"]');
          if (!tr) return;
          var price = tr.querySelector("[data-price]");
          var diff = tr.querySelector("[data-diff]");
          var supply = tr.querySelector("[data-supply]");
          price.textContent = row.price_text;
          price.className = "price num " + row.direction;
          diff.textContent = row.diff_text;
          diff.className = "num " + row.direction;
          supply.textContent = row.supply_text;
        });
        var badge = document.getElementById("market-badge");
        badge.textContent = data.is_open ? "بازار باز است" : "بازار بسته است";
        badge.className = "badge " + (data.is_open ? "open" : "closed");
        document.querySelectorAll("[data-order]").forEach(function (b) {
          b.disabled = !data.is_open;
        });
        var t = document.getElementById("last-update");
        if (t) t.textContent = data.time;
      })
      .catch(function () { /* خطای شبکه: دور بعد دوباره تلاش می‌کنیم */ });
  }
  setInterval(update, 5000);
})();
