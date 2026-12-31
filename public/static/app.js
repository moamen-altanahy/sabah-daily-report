(function () {
  var T = {
    en: {
      nav_archive: "Archive", nav_month: "The month", nav_case: "Case study",
      kick: "Daily report automation",
      h1: "Every morning at seven: what came in yesterday, what went out, and what does not add up.",
      lede: "A month of trading is in the database — 1,109 invoices over 29 trading days across two branches and three channels — with four problems planted on purpose: an expense with no receipt, the same expense entered twice, a zero-value invoice, and a bank deposit 420 EGP short of the till. The reports below are the real output, generated from those rows.",
      arch_h: "The reports", arch_p: "Seven mornings already delivered. Click a date to read the report as it went out, in Arabic or English.",
      empty: "Pick a date on the left.",
      run_l: "Generate a report for", run_b: "Generate it now",
      month_h: "The month behind the reports", month_p: "Every figure the reports print comes from these rows.",
      honest_h: "What is real here, and what is not",
      honest_1: "The trading data is generated, not a client's books: a fixed seed, two branches, three channels, four planted problems. The generator is in app/data.py and the numbers are reproducible.",
      honest_2: "The reports are real output: computed from those rows, stored with their delivery state, and readable in the archive.",
      honest_3: "The schedule is a real cron entry in vercel.json, 05:00 UTC every day (07:00 in Cairo).",
      honest_4: "Telegram delivery needs a bot token and a chat id. Without them the report is stored and delivered to this archive, and the delivery state says archive — it never says Telegram when it was not.",
      foot_built: "Built by",
      s_sales: "sales in the month", s_exp: "expenses", s_net: "net", s_reports: "reports delivered",
      col_date: "Date", col_sales: "Sales", col_exp: "Expenses", col_net: "Net", col_orders: "Invoices", col_disc: "Issues", col_del: "Delivered",
      ar: "العربية", en: "English", run_done: "Generated and stored.", run_fail: "Could not generate",
      m_del: "delivered", m_gen: "generated", m_to: "to", d_archive: "archive", d_telegram: "Telegram"
    },
    ar: {
      nav_archive: "الأرشيف", nav_month: "الشهر", nav_case: "دراسة الحالة",
      kick: "أتمتة التقرير اليومي",
      h1: "كل يوم الساعة سبعة: إيه اللي دخل إمبارح، وإيه اللي خرج، وإيه اللي مش مظبوط.",
      lede: "شهر كامل من التداول في قاعدة البيانات — ١٠٩٩ فاتورة على ٢٩ يوم تداول في فرعين وتلات قنوات — وفيه أربع مشاكل مقصودة: مصروف من غير إيصال، ونفس المصروف متسجل مرتين، وفاتورة بقيمة صفر، وإيداع بنكي ناقص ٤٢٠ جنيه عن الخزنة. التقارير تحت هي المخرجات الحقيقية من الصفوف دي.",
      arch_h: "التقارير", arch_p: "سبع صباحات اتسلّمت. اضغط على تاريخ تقرا التقرير زي ما اتبعت، بالعربي أو الإنجليزي.",
      empty: "اختار تاريخ من الشمال.",
      run_l: "اعمل تقرير ليوم", run_b: "شغّله دلوقتي",
      month_h: "الشهر اللي ورا التقارير", month_p: "كل رقم في التقارير جاي من الصفوف دي.",
      honest_h: "إيه الحقيقي هنا وإيه اللي مش حقيقي",
      honest_1: "بيانات التداول مولّدة، مش دفاتر عميل: بذرة ثابتة، وفرعين، وتلات قنوات، وأربع مشاكل مقصودة. المولّد في app/data.py والأرقام قابلة للتكرار.",
      honest_2: "التقارير مخرجات حقيقية: محسوبة من الصفوف دي، ومتخزنة بحالة التسليم، ومتقراه في الأرشيف.",
      honest_3: "الجدولة كرون حقيقي في vercel.json، الساعة ٥ بتوقيت UTC كل يوم (٧ في القاهرة).",
      honest_4: "التسليم على تليجرام محتاج توكن بوت ومعرّف محادثة. من غيرهم التقرير بيتخزن ويتسلّم في الأرشيف، وحالة التسليم بتقول archive — ومبتقولش تليجرام وهو ما اتبعتش.",
      foot_built: "من عمل",
      s_sales: "مبيعات الشهر", s_exp: "المصروفات", s_net: "الصافي", s_reports: "تقرير متسلّم",
      col_date: "التاريخ", col_sales: "المبيعات", col_exp: "المصروفات", col_net: "الصافي", col_orders: "فواتير", col_disc: "ملاحظات", col_del: "التسليم",
      ar: "العربية", en: "English", run_done: "اتولّد واتخزن.", run_fail: "مقدرتش أولّد",
      m_del: "التسليم", m_gen: "اتولّد", m_to: "إلى", d_archive: "الأرشيف", d_telegram: "تليجرام"
    }
  };
  var lang = "en";
  var openDay = null;
  try { var s = localStorage.getItem("sabah_lang"); if (s === "ar" || s === "en") lang = s; } catch (e) {}
  var q = new URLSearchParams(location.search).get("lang"); if (q === "ar" || q === "en") lang = q;
  function t(k) { return (T[lang] && T[lang][k]) || T.en[k] || k; }
  function money(c) { return ((c || 0) / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function api(p, o) { return fetch(p, o).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); }); }

  function applyLang() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-t]").forEach(function (n) { var k = n.getAttribute("data-t"); if (T[lang][k]) n.textContent = T[lang][k]; });
    document.getElementById("lang").textContent = lang === "ar" ? "English" : "العربية";
  }

  function renderStats(m, count) {
    var box = document.getElementById("stats");
    box.innerHTML = "";
    [[money(m.sales_cents), t("s_sales")], [money(m.expenses_cents), t("s_exp")],
     [money(m.net_cents), t("s_net")], [count, t("s_reports")]].forEach(function (p) {
      var d = el("div", "stat"); d.appendChild(el("b", null, p[0])); d.appendChild(el("span", null, p[1])); box.appendChild(d);
    });
  }

  function renderList(d) {
    var list = document.getElementById("digest-list");
    list.innerHTML = "";
    d.digests.forEach(function (g) {
      var li = el("li", "mail");
      li.appendChild(el("div", "from", g.report_date));
      li.appendChild(el("div", "sub", "net " + money(g.net_cents) + " EGP · " + g.orders + " invoices"));
      li.appendChild(el("span", "tag " + (g.discrepancies ? "problem" : "clean"),
                        g.discrepancies ? g.discrepancies + " to look at" : "clean day"));
      li.addEventListener("click", function () { show(g.report_date); });
      list.appendChild(li);
    });
  }

  function show(day) {
    openDay = day;
    api("/api/digests/" + day).then(function (g) {
      var box = document.getElementById("digest-body");
      box.innerHTML = "";
      var toggle = el("div", "toggle");
      [["ar", t("ar")], ["en", t("en")]].forEach(function (pair) {
        var b = el("button", lang === "ar" && pair[0] === "ar" ? "on" : (lang === "en" && pair[0] === "en" ? "on" : ""), pair[1]);
        b.addEventListener("click", function () { paint(box, g, pair[0]); });
        toggle.appendChild(b);
      });
      box.appendChild(toggle);
      var pre = el("pre", "digest");
      pre.textContent = (lang === "ar" ? g.body_ar : g.body_en);
      box.appendChild(pre);
      var state = t("d_" + g.delivery_state) === "d_" + g.delivery_state ? g.delivery_state : t("d_" + g.delivery_state);
      var meta = el("p", "muted tiny", t("m_del") + ": " + state + (g.delivered_to ? " · " + t("m_to") + " " + g.delivered_to : "") + " · " + t("m_gen") + " " + g.generated_at);
      box.appendChild(meta);
    });
  }

  function paint(box, g, which) {
    var pres = box.querySelector("pre.digest");
    if (pres) pres.textContent = which === "ar" ? g.body_ar : g.body_en;
    box.querySelectorAll(".toggle button").forEach(function (b) { b.className = ""; });
    var idx = which === "ar" ? 0 : 1;
    var btns = box.querySelectorAll(".toggle button");
    if (btns[idx]) btns[idx].className = "on";
  }

  function renderMonth(m) {
    var tb = document.getElementById("month-table");
    tb.innerHTML = "";
    var hr = el("tr");
    [t("col_sales"), t("col_exp"), t("col_net")].forEach(function (h) { hr.appendChild(el("th", null, h)); });
    tb.appendChild(hr);
    var tr = el("tr");
    tr.appendChild(el("td", "num", money(m.sales_cents)));
    tr.appendChild(el("td", "num", money(m.expenses_cents)));
    tr.appendChild(el("td", "num", money(m.net_cents)));
    tb.appendChild(tr);
    var foot = el("tr");
    foot.appendChild(el("th", null, m.invoices + " invoices over " + m.trading_days + " trading days"));
    foot.appendChild(el("th", null, ""));
    foot.appendChild(el("th", null, ""));
    tb.appendChild(foot);
  }

  function refresh() {
    return Promise.all([api("/api/month"), api("/api/digests")]).then(function (r) {
      renderStats(r[0], r[1].count);
      renderList(r[1]);
      renderMonth(r[0]);
      var keep = openDay || (r[1].digests.length ? r[1].digests[0].report_date : null);
      if (keep) show(keep);
    });
  }

  document.getElementById("lang").addEventListener("click", function () {
    lang = lang === "ar" ? "en" : "ar";
    try { localStorage.setItem("sabah_lang", lang); } catch (e) {}
    applyLang();
    refresh();
  });
  document.getElementById("run").addEventListener("click", function () {
    var day = document.getElementById("day").value;
    var note = document.getElementById("run-note");
    if (!day) return;
    note.textContent = "…";
    api("/api/reports/" + day, { method: "POST" })
      .then(function (r) { note.textContent = t("run_done") + " (" + r.delivery.state + ")"; refresh(); })
      .catch(function (e) { note.textContent = t("run_fail") + ": " + e.message; });
  });

  applyLang();
  refresh().catch(function () {});
})();
