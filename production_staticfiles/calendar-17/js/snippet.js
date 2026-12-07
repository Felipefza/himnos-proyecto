/*!
 * calendar-17 - Colorlib. No jQuery, no framework.
 * Behaviours: rome
 */
(function () {
  'use strict';

  /* Date pickers: shared calendar maths and formatting. */
  var DP_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DP_DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  function dpDay(d) { var x = new Date(d); x.setHours(0, 0, 0, 0); return x; }
  function dpSame(a, b) { return !!a && !!b && dpDay(a).getTime() === dpDay(b).getTime(); }
  function dpPad(n) { return (n < 10 ? '0' : '') + n; }
  /* moment-style tokens: YYYY MMMM MMM MM M DD D dddd ddd hh HH mm ss A */
  function dpFormat(d, f) {
    var h = d.getHours();
    return f.replace(/YYYY|MMMM|MMM|MM|M|DD|D|dddd|ddd|hh|HH|mm|ss|A/g, function (t) {
      return { YYYY: d.getFullYear(), MMMM: DP_MONTHS[d.getMonth()], MMM: DP_MONTHS[d.getMonth()].slice(0, 3), MM: dpPad(d.getMonth() + 1), M: d.getMonth() + 1,
        DD: dpPad(d.getDate()), D: d.getDate(), dddd: DP_DAYS[d.getDay()], ddd: DP_DAYS[d.getDay()].slice(0, 3), hh: dpPad(h % 12 || 12), HH: dpPad(h),
        mm: dpPad(d.getMinutes()), ss: dpPad(d.getSeconds()), A: h < 12 ? 'AM' : 'PM' }[t];
    });
  }
  /* Weeks covering a month, Sunday first; six weeks when asked (pickadate). */
  function dpWeeks(year, month, six) {
    var first = new Date(year, month, 1), start = new Date(year, month, 1 - first.getDay());
    var last = new Date(year, month + 1, 0), rows = six ? 6 : Math.ceil((first.getDay() + last.getDate()) / 7), out = [];
    for (var w = 0; w < rows; w++) { var row = []; for (var k = 0; k < 7; k++) row.push(new Date(start.getFullYear(), start.getMonth(), start.getDate() + w * 7 + k)); out.push(row); }
    return out;
  }
  var dpOpen = [];
  document.addEventListener('mousedown', function (e) { dpOpen.slice().forEach(function (p) { if (!p.contains(e.target)) p._close(); }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') dpOpen.slice().forEach(function (p) { p._close(); }); });

  var romes = {};
  function rome(el, o) {
    var inline = el.tagName !== 'INPUT', fmt = o.inputFormat || 'YYYY-MM-DD', picked = inline ? dpDay(new Date()) : null;
    var view = new Date(), listeners = [];
    var c = document.createElement('div');
    c.className = 'rd-container' + (inline ? '' : ' rd-container-attachment');
    c.style.display = inline ? 'inline-block' : 'none';
    (inline ? el : document.body).appendChild(c);
    el.setAttribute('data-rome-id', Object.keys(romes).length);
    var api = { el: el, value: function () { return picked; }, on: function (ev, fn) { if (ev === 'data') listeners.push(fn); return api; }, refresh: draw };
    romes[el.id] = api;
    function allowed(d) {
      if (o.before) { var other = romes[o.before]; if (other && other.value() && dpDay(d) > other.value()) return false; }
      if (o.after) { var other2 = romes[o.after]; if (other2 && other2.value() && dpDay(d) < other2.value()) return false; }
      return true;
    }
    function draw() {
      var y = view.getFullYear(), m = view.getMonth();
      var html = '<div class="rd-date"><div class="rd-month"><button class="rd-back" type="button" aria-label="Previous month"></button><button class="rd-next" type="button" aria-label="Next month"></button>'
        + '<div class="rd-month-label">' + DP_MONTHS[m] + ' ' + y + '</div><table class="rd-days"><thead class="rd-days-head"><tr class="rd-days-row">'
        + DP_DAYS.map(function (d) { return '<th class="rd-day-head">' + d.slice(0, 2) + '</th>'; }).join('') + '</tr></thead><tbody class="rd-days-body" data-rome-offset="0">';
      dpWeeks(y, m, false).forEach(function (row) {
        html += '<tr class="rd-days-row">' + row.map(function (d) {
          var cls = 'rd-day-body' + (d.getMonth() < m || d.getFullYear() < y ? ' rd-day-prev-month' : d.getMonth() > m || d.getFullYear() > y ? ' rd-day-next-month' : '')
            + (dpSame(d, picked) ? ' rd-day-selected' : '') + (allowed(d) ? '' : ' rd-day-disabled');
          return '<td class="' + cls + '" data-date="' + d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate() + '">' + dpPad(d.getDate()) + '</td>';
        }).join('') + '</tr>';
      });
      c.innerHTML = html + '</tbody></table></div></div>';
    }
    function pick(d) {
      if (!allowed(d)) return;
      picked = dpDay(d); view = new Date(d);
      var text = dpFormat(picked, fmt);
      if (!inline) { el.value = text; el.dispatchEvent(new Event('change', { bubbles: true })); }
      listeners.forEach(function (fn) { fn(text); });
      Object.keys(romes).forEach(function (k) { if (romes[k] !== api) romes[k].refresh(); });
      draw();
      if (!inline) api._close();
    }
    c.addEventListener('mousedown', function (e) {
      e.preventDefault();
      if (e.target.closest('.rd-back')) { view = new Date(view.getFullYear(), view.getMonth() - 1, 1); draw(); return; }
      if (e.target.closest('.rd-next')) { view = new Date(view.getFullYear(), view.getMonth() + 1, 1); draw(); return; }
      var td = e.target.closest('td.rd-day-body');
      if (td) { var p = td.getAttribute('data-date').split('-'); pick(new Date(+p[0], p[1] - 1, +p[2])); }
    });
    if (!inline) {
      c.contains = function (n) { return Node.prototype.contains.call(c, n) || n === el; };
      api._close = function () { c.style.display = 'none'; var i = dpOpen.indexOf(c); if (i >= 0) dpOpen.splice(i, 1); };
      c._close = api._close;
      var open = function () {
        if (c.style.display !== 'none') return;
        var r = el.getBoundingClientRect();
        c.style.left = (r.left + window.scrollX) + 'px'; c.style.top = (r.bottom + window.scrollY) + 'px';
        c.style.display = 'inline-block'; draw(); dpOpen.push(c);
      };
      el.addEventListener('focus', open); el.addEventListener('click', open);
    }
    draw();
    return api;
  }

  var ROME_CALLS = [{"id":"inline_cal","o":{"inputFormat":"MMMM DD, YYYY","before":null,"after":null}}], ROME_DATA = [{"from":"inline_cal","to":"result"}];
  ROME_CALLS.forEach(function (r) { var el = document.getElementById(r.id); if (el) rome(el, r.o); });
  ROME_DATA.forEach(function (d) { var r = romes[d.from], out = document.getElementById(d.to); if (r && out) r.on('data', function (v) { out.value = v; }); });
})();
