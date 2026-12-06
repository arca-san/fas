(function () {
  function parseNumber(value) {
    var text = String(value || '').replace(/\s/g, '').replace('%', '').replace('−', '-').trim();
    if (!text || text === '–' || text === '-' || text === '—') return null;
    if (/[^0-9.,+\-]/.test(text)) return null;
    if (text.indexOf(',') > -1) {
      text = text.replace(/\./g, '').replace(',', '.');
    } else {
      var parts = text.split('.');
      if (parts.length > 2) text = parts.join('');
    }
    var number = parseFloat(text);
    return isNaN(number) ? null : number;
  }

  function sortTable(th) {
    var table = th.closest('table');
    if (!table) return;
    var tbody = table.tBodies[0];
    if (!tbody) return;
    var allRows = Array.prototype.slice.call(tbody.rows);
    var summaryRows = allRows.filter(function (row) {
      return row.classList.contains('fas-table-summary-row');
    });
    var rows = allRows.filter(function (row) {
      return !row.classList.contains('fas-table-summary-row');
    });
    if (rows.length < 2) return;
    var index = th.cellIndex;
    var values = rows.map(function (row) {
      var cell = row.cells[index];
      return cell ? cell.innerText.trim() : '';
    });
    var present = values.filter(function (value) { return value && value !== '–' && value !== '-'; });
    var numbers = present.map(parseNumber);
    var numeric = present.length > 0 && numbers.every(function (value) { return value !== null; });
    var current = th.getAttribute('data-sort');
    var direction = current === 'asc' ? 'desc' : (current === 'desc' ? 'asc' : (numeric ? 'desc' : 'asc'));

    rows.sort(function (a, b) {
      var aText = a.cells[index] ? a.cells[index].innerText.trim() : '';
      var bText = b.cells[index] ? b.cells[index].innerText.trim() : '';
      var aNumber = parseNumber(aText);
      var bNumber = parseNumber(bText);
      if (numeric && aNumber !== null && bNumber !== null) {
        return direction === 'asc' ? aNumber - bNumber : bNumber - aNumber;
      }
      if (numeric) {
        if (aNumber === null && bNumber === null) return 0;
        if (aNumber === null) return 1;
        if (bNumber === null) return -1;
      }
      return direction === 'asc'
        ? aText.localeCompare(bText, 'tr')
        : bText.localeCompare(aText, 'tr');
    });

    rows.forEach(function (row) { tbody.appendChild(row); });
    summaryRows.forEach(function (row) { tbody.appendChild(row); });

    var headers = table.querySelectorAll('thead th');
    headers.forEach(function (header) {
      header.removeAttribute('data-sort');
      if (header.hasAttribute('aria-sort')) header.setAttribute('aria-sort', 'none');
    });
    th.setAttribute('data-sort', direction);
    th.setAttribute('aria-sort', direction === 'asc' ? 'ascending' : 'descending');
  }

  function enhance() {
    var headers = document.querySelectorAll('.fas-table-scroll thead th');
    headers.forEach(function (th) {
      if (th.hasAttribute('data-sort-ready')) return;
      if (!th.innerText.trim()) return;
      th.setAttribute('data-sort-ready', '1');
      th.setAttribute('aria-sort', 'none');
      th.setAttribute('title', 'Sıralamak için tıklayın');
      th.tabIndex = 0;
    });
  }

  document.addEventListener('click', function (event) {
    var th = event.target.closest('.fas-table-scroll thead th');
    if (!th || event.target.closest('button, a, input, select, svg')) return;
    sortTable(th);
  });

  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    var th = event.target.closest('.fas-table-scroll thead th');
    if (!th || event.target.closest('button, a, input, select, svg')) return;
    event.preventDefault();
    sortTable(th);
  });

  var observer = new MutationObserver(enhance);
  observer.observe(document.body, { childList: true, subtree: true });
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', enhance);
  } else {
    enhance();
  }
  setTimeout(enhance, 500);
})();
