(function () {
	var chartEl = document.getElementById("chart");
	var form = document.getElementById("ticker-form");
	var input = document.getElementById("ticker-input");
	var panel = document.getElementById("position-panel");
	var toggle = document.getElementById("theme-toggle");

	function countQuery() {
		var countEl = document.getElementById("article-count");
		return countEl ? "?count=" + encodeURIComponent(countEl.value) : "";
	}

	function select(ticker) {
		ticker = ticker.trim().toUpperCase();
		if (!ticker) return;
		if (input) input.value = ticker;
		if (chartEl) Chart.load(ticker);
		if (panel) htmx.ajax("GET", "/panel/" + encodeURIComponent(ticker) + "/" + countQuery(), { target: "#position-panel", swap: "innerHTML" });
		document.querySelectorAll(".table__row").forEach(function (row) {
			row.classList.toggle("is-active", row.dataset.ticker === ticker);
		});
	}

	if (panel) {
		function setLoading(evt, on) {
			if (evt.detail && evt.detail.target === panel) panel.classList.toggle("is-loading", on);
		}
		document.body.addEventListener("htmx:beforeRequest", function (evt) { setLoading(evt, true); });
		document.body.addEventListener("htmx:afterSettle", function (evt) { setLoading(evt, false); });
		document.body.addEventListener("htmx:responseError", function (evt) { setLoading(evt, false); });
		document.body.addEventListener("htmx:sendError", function (evt) { setLoading(evt, false); });
	}

	if (chartEl) {
		Chart.init(chartEl);
		Chart.load(chartEl.dataset.ticker);
	}

	if (form) {
		form.addEventListener("submit", function (e) {
			e.preventDefault();
			select(input.value);
		});
	}

	document.querySelectorAll(".table__row").forEach(function (row) {
		row.addEventListener("click", function () { select(row.dataset.ticker); });
	});

	if (toggle) {
		toggle.addEventListener("click", function () {
			var root = document.documentElement;
			var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
			root.setAttribute("data-theme", next);
			try { localStorage.setItem("theme", next); } catch (e) {}
			Chart.applyTheme();
		});
	}
})();
