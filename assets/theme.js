(function () {
  var PALETTES = {
    light: ['#1d4ed8', '#0891b2', '#b45309', '#15803d', '#7c3aed', '#64748b'],
    dark: ['#60a5fa', '#22d3ee', '#fbbf24', '#4ade80', '#c084fc', '#94a3b8']
  };

  function chartTheme(theme) {
    var dark = theme === 'dark';
    var palette = PALETTES[dark ? 'dark' : 'light'];
    var text = dark ? '#e6edf7' : '#0f172a';
    var grid = dark ? '#22304a' : '#e2e8f0';
    var mix = dark ? '#e6edf7' : '#0f172a';
    var positive = dark ? '#4ade80' : '#15803d';
    var negative = dark ? '#f87171' : '#b91c1c';
    var accent = dark ? '#60a5fa' : '#1d4ed8';
    var plots = document.querySelectorAll('.js-plotly-plot');

    for (var i = 0; i < plots.length; i++) {
      var gd = plots[i];
      if (!window.Plotly || !gd || !gd.data) continue;
      try {
        window.Plotly.relayout(gd, {
          'paper_bgcolor': 'rgba(0,0,0,0)',
          'plot_bgcolor': 'rgba(0,0,0,0)',
          'font.color': text,
          'xaxis.gridcolor': grid,
          'yaxis.gridcolor': grid,
          'xaxis.tickfont.color': dark ? '#94a3b8' : '#55657d',
          'yaxis.tickfont.color': dark ? '#94a3b8' : '#55657d',
          'legend.font.color': text,
          'hoverlabel.bgcolor': dark ? '#111a2c' : '#ffffff',
          'hoverlabel.bordercolor': dark ? '#22304a' : '#e2e8f0',
          'hoverlabel.font.color': text
        });

        var lineColors = [];
        var markerColors = [];
        gd.data.forEach(function (trace, index) {
          if (trace.type === 'bar') {
            var bars = (trace.y || []).map(function (value, barIndex) {
              if (barIndex === 0) return accent;
              return value >= 0 ? positive : negative;
            });
            lineColors.push(palette[index % palette.length]);
            markerColors.push(bars);
          } else if (trace.type === 'scatter' && trace.mode && trace.mode.indexOf('lines') > -1) {
            var isMix = trace.line && (trace.line.dash === 'dot' || trace.line.dash === 'dashdot');
            lineColors.push(isMix ? mix : palette[index % palette.length]);
            markerColors.push(palette[index % palette.length]);
          } else {
            lineColors.push(palette[index % palette.length]);
            markerColors.push(palette[index % palette.length]);
          }
        });

        if (lineColors.length) {
          window.Plotly.restyle(gd, { 'line.color': lineColors }, gd.data.map(function (_, index) { return index; }));
        }
        if (markerColors.length) {
          window.Plotly.restyle(gd, { 'marker.color': markerColors }, gd.data.map(function (_, index) { return index; }));
        }
      } catch (e) {}
    }
  }

  window.fasApplyChartTheme = chartTheme;

  function fixDatePickerA11y() {
    var wrapper = document.querySelector('.dash-datepicker-input-wrapper');
    if (wrapper) {
      wrapper.setAttribute('role', 'group');
      wrapper.setAttribute('aria-labelledby', 'tarih-araligi-label');
      wrapper.removeAttribute('aria-haspopup');
      wrapper.removeAttribute('aria-expanded');
      wrapper.removeAttribute('aria-controls');
      wrapper.removeAttribute('aria-disabled');
      wrapper.removeAttribute('type');
    }
    var start = document.querySelector('.dash-datepicker-start-date');
    if (start) start.setAttribute('aria-label', 'Başlangıç tarihi');
    var end = document.querySelector('.dash-datepicker-end-date');
    if (end) end.setAttribute('aria-label', 'Bitiş tarihi');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', fixDatePickerA11y);
  } else {
    fixDatePickerA11y();
  }
  setTimeout(fixDatePickerA11y, 500);
  setTimeout(fixDatePickerA11y, 2000);

  function localizeDatePicker() {
    var content = document.querySelector('.dash-datepicker-content');
    if (!content) return;
    var yearInput = content.querySelector('.dash-input-element');
    if (yearInput && !yearInput.getAttribute('aria-label')) {
      yearInput.setAttribute('aria-label', 'Yıl');
    }
    var decrement = content.querySelector('.dash-stepper-decrement');
    if (decrement) decrement.setAttribute('aria-label', 'Yılı azalt');
    var increment = content.querySelector('.dash-stepper-increment');
    if (increment) increment.setAttribute('aria-label', 'Yılı artır');
    var weekdays = ['Pt', 'Sa', 'Ça', 'Pe', 'Cu', 'Ct', 'Pz'];
    var index = 0;
    var headers = content.querySelectorAll('th');
    for (var i = 0; i < headers.length; i++) {
      var header = headers[i];
      if (header.classList.contains('dash-datepicker-calendar-month-header')) continue;
      if (header.getAttribute('data-fas-day')) continue;
      header.setAttribute('data-fas-day', '1');
      header.textContent = weekdays[index % 7];
      index++;
    }
  }

  var observer = new MutationObserver(function () { localizeDatePicker(); });
  observer.observe(document.body, { childList: true, subtree: true });
  setTimeout(localizeDatePicker, 800);

  window.fasSetTheme = function (theme) {
    var next = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-bs-theme', next);
    document.documentElement.style.colorScheme = next;
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = next === 'dark' ? '#0b1220' : '#f6f8fb';
    chartTheme(next);
    return next;
  };
})();
