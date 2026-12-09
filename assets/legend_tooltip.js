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

    function fullName(code, gd) {
        try {
            if (gd && gd.data) {
                var trace = gd.data.find(function (tr) {
                    return tr && tr.name && String(tr.name).trim() === code;
                });
                if (trace && trace.meta) return String(trace.meta);
            }
        } catch (e) {}
        return nameMap()[code] || "";
    }

    // Lejant ogesi: hover hedefi metin, renk cizgisi veya seffaf toggle alani olabilir.
    function legendText(target) {
        var legend = target.closest(".js-plotly-plot .legend");
        if (!legend) return null;
        var item = target.closest("g.traces") || target.closest("g.legendtoggle");
        if (!item) item = legend;
        return item.querySelector ? item.querySelector("text.legendtext, text") : null;
    }

    function onOver(event) {
        var target = event.target;
        if (!target || !target.closest) return;
        var textEl = legendText(target);
        if (!textEl) return;
        var code = (textEl.textContent || "").trim();
        var gd = target.closest(".js-plotly-plot");
        var full = fullName(code, gd);
        if (!full || full === code) return;

        // Tarayici tooltip'i (yedek)
        textEl.setAttribute("title", code + " - " + full);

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
