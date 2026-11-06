// Lightweight Charts v5. Colors come from the CSS tokens so the chart follows the page theme.
window.Chart = (function () {
	var el = null;
	var chart = null;
	var candles = null;
	var volume = null;
	var current = null;

	function token(name) {
		return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
	}

	function options() {
		return {
			autoSize: true,
			layout: {
				background: { type: "solid", color: token("--bg-raised") },
				textColor: token("--text-dim"),
				fontFamily: token("--mono"),
				fontSize: 11,
				attributionLogo: false
			},
			grid: {
				vertLines: { color: token("--line") },
				horzLines: { color: token("--line") }
			},
			rightPriceScale: { borderColor: token("--line-strong") },
			timeScale: { borderColor: token("--line-strong"), timeVisible: false },
			crosshair: { mode: 0 }
		};
	}

	function seriesOptions() {
		var up = token("--brand");
		var down = token("--rose");
		return {
			candles: {
				upColor: up,
				downColor: down,
				wickUpColor: up,
				wickDownColor: down,
				borderVisible: false
			},
			volume: {
				priceFormat: { type: "volume" },
				priceScaleId: "volume"
			}
		};
	}

	function init(target) {
		el = target;
		chart = LightweightCharts.createChart(el, options());
		var so = seriesOptions();
		candles = chart.addSeries(LightweightCharts.CandlestickSeries, so.candles);
		volume = chart.addSeries(LightweightCharts.HistogramSeries, so.volume);
		chart.priceScale("volume").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
	}

	function applyTheme() {
		if (!chart) return;
		chart.applyOptions(options());
		var so = seriesOptions();
		candles.applyOptions(so.candles);
		if (current) setBars(current);
	}

	function setBars(bars) {
		current = bars;
		var up = token("--brand") + "66";
		var down = token("--rose") + "66";
		candles.setData(bars);
		volume.setData(bars.map(function (b) {
			return { time: b.time, value: b.volume || 0, color: b.close >= b.open ? up : down };
		}));
		chart.timeScale().fitContent();
	}

	function load(ticker) {
		return fetch("/api/ohlc/" + encodeURIComponent(ticker) + "/")
			.then(function (r) { return r.json(); })
			.then(setBars);
	}

	return { init: init, load: load, applyTheme: applyTheme };
})();
