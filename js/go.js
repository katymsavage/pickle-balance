// Short links: picklebalance.co/<key> sends people straight to the next
// sign-up page for that class, using the public schedule (schedule/schedule.json).
// data-slot="2" picks the second session on that class's next day (e.g. the 12:30 Duos 'n Pros).
// data-when="evening" / "morning" only counts sessions starting from / before 3 PM, so the
// Tuesday-night and Thursday-morning Move Your Feet links still work when a holiday week
// moves them to other days.
(function () {
  var s = document.currentScript;
  var key = s.getAttribute('data-key');
  var slot = parseInt(s.getAttribute('data-slot') || '1', 10);
  var when = s.getAttribute('data-when');
  var fallback = '/schedule/';
  var done = false;
  function go(url) { if (done) return; done = true; window.location.replace(url || fallback); }
  fetch('/schedule/schedule.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (data) {
    var now = new Date();
    var up = (data.events || []).filter(function (e) {
      if (when === 'evening' && e.start < '15:00') return false;
      if (when === 'morning' && e.start >= '15:00') return false;
      return e.kind === 'class' && e.key === key && new Date(e.date + 'T' + e.end + ':00') > now;
    }).sort(function (a, b) { return (a.date + a.start) < (b.date + b.start) ? -1 : 1; });
    if (!up.length) return go(fallback);
    var sameDay = up.filter(function (e) { return e.date === up[0].date; });
    var pick = sameDay[slot - 1] || sameDay[sameDay.length - 1];
    go(pick.signup);
  }).catch(function () { go(fallback); });
})();
