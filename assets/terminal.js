/* =====================================================================
   FIPS TERMINAL: the one small JavaScript helper. app.py loads it on
   every page. Everything here is optional decoration: if this file fails
   to run, every page still works (the clock just shows the server time
   and the F-keys still work as links).
   Later stages add the ticker, count-up numbers and sound here.
   ===================================================================== */
(function () {
  // Streamlit may insert this script again on every rerun; set things up only once.
  if (window.FIPS_READY) { return; }
  window.FIPS_READY = true;

  // ---- live clock in the top bar -------------------------------------
  // The element is looked up on every tick because Streamlit can replace it.
  var MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function tick() {
    var el = document.getElementById("fips-clock-time");
    if (!el) { return; }
    var d = new Date();
    el.textContent = pad(d.getDate()) + " " + MONTHS[d.getMonth()] + " " + d.getFullYear() + "  " +
      pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds()) + " LOCAL";
  }
  tick();
  setInterval(tick, 1000);

  // ---- keyboard shortcuts: F1-F5 open the pages ----------------------
  // They click the matching F-key link, so the shortcut and the button do the same thing.
  document.addEventListener("keydown", function (e) {
    var m = /^F([1-5])$/.exec(e.key);
    if (!m || e.altKey || e.ctrlKey || e.metaKey) { return; }
    var links = document.querySelectorAll(".st-key-fkeys [data-testid='stPageLink'] a");
    var link = links[parseInt(m[1], 10) - 1];
    if (link) { e.preventDefault(); link.click(); }
  });
})();
