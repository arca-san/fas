// Grafik lejantindaki kisaltmalarin uzerine gelince tam adi gosterir.
(function () {
    if (window.__fasLegendTooltip) return;
    window.__fasLegendTooltip = true;

    var tip = null;

    function nameMap() {
        var el = document.getElementById("benchmark-name-map");
        if (!el) return {};
        try {
            return JSON.parse(el.textContent || "{}");
        } catch (e) {
            return {};
        }
    }

    function ensureTip() {
        if (tip && document.body.contains(tip)) return tip;
        tip = document.createElement("div");
        tip.className = "fas-legend-tip";
        tip.setAttribute("role", "tooltip");
        tip.style.display = "none";
        document.body.appendChild(tip);
        return tip;
    }

    function fullName(code) {
        return nameMap()[code] || "";
    }

    function onOver(event) {
        var target = event.target;
        if (!target || !target.closest) return;
        var legend = target.closest(".js-plotly-plot .legend");
        if (!legend) return;
        var textEl = target.closest("text");
        if (!textEl) return;
        var code = (textEl.textContent || "").trim();
        var full = fullName(code);
        if (!full) return;
        var el = ensureTip();
        el.textContent = code + " - " + full;
        el.style.display = "block";
        var rect = textEl.getBoundingClientRect();
        el.style.left = Math.max(8, rect.left) + "px";
        el.style.top = (rect.bottom + 8) + "px";
    }

    function onOut(event) {
        if (!tip) return;
        var target = event.target;
        if (target && target.closest && target.closest(".legend")) {
            tip.style.display = "none";
        }
    }

    document.addEventListener("mouseover", onOver, true);
    document.addEventListener("mouseout", onOut, true);
})();
