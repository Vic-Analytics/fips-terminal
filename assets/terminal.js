/* =====================================================================
   FIPS TERMINAL: the one small JavaScript helper. app.py loads it on
   every page. Everything here is optional decoration: if this file fails
   to run, every page still works. The numbers are already in the page,
   the ticker and the top-5 reveal move by CSS alone, the clock shows the
   server time, and the F-keys are ordinary links.

   What it adds:
     1. the live clock in the top bar
     2. F1-F5 keyboard shortcuts
     3. numbers that count up (elements with data-countup)
     4. the SKIP ANIMATION button of the top-5 reveal
     5. SOUND ON/OFF: short blips and a chime made with the Web Audio API
        (no sound files). Off by default; the choice is kept in this browser.
   Visitors who ask for reduced motion get no count-up (CSS stops the rest).

   WARNING: never write an HTML tag in this file, not even inside a comment.
   Streamlit passes the file through an HTML step, and a tag in it stops the
   whole script from running (found the hard way in Stage 10).
   ===================================================================== */
(function () {
  // Streamlit may insert this script again on every rerun; set things up only once.
  if (window.FIPS_READY) { return; }
  window.FIPS_READY = true;

  // Tells the CSS that the helper is running, so it can show the SKIP and SOUND buttons.
  document.documentElement.classList.add("fips-js");
  var reducedMotion = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- 1. live clock in the top bar ----------------------------------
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

  // ---- 2. keyboard shortcuts: F1-F5 open the pages -------------------
  // They click the matching F-key link, so the shortcut and the button do the same thing.
  document.addEventListener("keydown", function (e) {
    var m = /^F([1-5])$/.exec(e.key);
    if (!m || e.altKey || e.ctrlKey || e.metaKey) { return; }
    var links = document.querySelectorAll(".st-key-fkeys [data-testid='stPageLink'] a");
    var link = links[parseInt(m[1], 10) - 1];
    if (link) { e.preventDefault(); link.click(); }
  });

  // ---- 3. count-up numbers -------------------------------------------
  // Example: a bold tag with data-countup="1358" and data-countup-key="scored" that shows 1,358.
  // The page already shows the final number; this only animates up to it.
  // With a key, the number counts from the value it showed last time (and not
  // at all if it did not change), so the status bar does not replay on every click.
  var lastShown = {};
  function decimals(text) { var i = text.indexOf("."); return i < 0 ? 0 : text.length - i - 1; }
  function fmt(v, dec) {
    return v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }
  function countUp(el, from, to, ms) {
    var dec = decimals(el.getAttribute("data-countup"));
    var finalText = el.textContent;          // exactly what the server wrote
    var start = null;
    function step(now) {
      if (start === null) { start = now; }
      var p = Math.min(1, (now - start) / ms);
      var eased = 1 - Math.pow(1 - p, 3);    // fast start, gentle stop
      el.textContent = p < 1 ? fmt(from + (to - from) * eased, dec) : finalText;
      if (p < 1) { requestAnimationFrame(step); }
    }
    requestAnimationFrame(step);
  }
  function scanCountUps() {
    var els = document.querySelectorAll("[data-countup]:not([data-cu-done])");
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      el.setAttribute("data-cu-done", "1");
      if (reducedMotion || el.closest(".fips-boot-card")) { continue; }  // reveal cards: see below
      var to = parseFloat(el.getAttribute("data-countup"));
      if (isNaN(to)) { continue; }
      var key = el.getAttribute("data-countup-key");
      var from = key && key in lastShown ? lastShown[key] : 0;
      if (key) { lastShown[key] = to; }
      if (from !== to) { countUp(el, from, to, 700); }
    }
  }
  // Streamlit adds and replaces page pieces all the time; look for new numbers when it does.
  var pending = false;
  new MutationObserver(function () {
    if (pending) { return; }
    pending = true;
    requestAnimationFrame(function () {
      pending = false; scanCountUps(); syncSoundButtons(); watchReveal();
    });
  }).observe(document.body, { childList: true, subtree: true });

  // The top-5 reveal sits below the input panel. While this helper runs, the CSS holds the
  // reveal (html.fips-js ... :not(.in-view)) until the panel is on screen, then this starts it.
  // Without the helper nothing is held, so the cards can never stay hidden.
  var revealWatcher = window.IntersectionObserver ? new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.classList.add("in-view"); revealWatcher.unobserve(en.target); }
    });
  }, { threshold: 0.25 }) : null;
  function watchReveal() {
    var boots = document.querySelectorAll(".fips-boot.booting:not([data-watched])");
    for (var i = 0; i < boots.length; i++) {
      boots[i].setAttribute("data-watched", "1");
      if (revealWatcher) { revealWatcher.observe(boots[i]); } else { boots[i].classList.add("in-view"); }
    }
  }

  // ---- 5. sound (before 4, because the reveal uses it) ---------------
  var audioCtx = null;
  function soundOn() {
    try { return localStorage.getItem("fips-sound") === "on"; } catch (e) { return false; }
  }
  function audio() {
    if (!audioCtx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) { return null; }
      audioCtx = new AC();
    }
    if (audioCtx.state === "suspended") { audioCtx.resume(); }
    return audioCtx;
  }
  // One short tone: frequency in Hz, start delay and length in seconds, volume 0-1.
  function tone(freq, delay, length, volume, wave) {
    var ctx = audio();
    if (!ctx) { return; }
    var osc = ctx.createOscillator(), gain = ctx.createGain();
    var t = ctx.currentTime + delay;
    osc.type = wave;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.01);      // quick fade in
    gain.gain.exponentialRampToValueAtTime(0.0001, t + length);    // and out, so no click
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + length + 0.02);
  }
  function tickSound() { if (soundOn()) { tone(1400, 0, 0.03, 0.02, "square"); } }
  function blip(rank) { if (soundOn()) { tone(330 + (5 - rank) * 110, 0, 0.09, 0.05, "square"); } }
  function chime() {
    if (!soundOn()) { return; }
    [523.25, 659.25, 783.99, 1046.5].forEach(function (f, i) { tone(f, 0.12 + i * 0.09, 0.6, 0.06, "sine"); });
  }
  function syncSoundButtons() {
    var on = soundOn(), btns = document.querySelectorAll("[data-fips-sound]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].textContent = on ? "SOUND: ON" : "SOUND: OFF";
      btns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  syncSoundButtons();

  // ---- 4. buttons inside our HTML: SOUND and SKIP ANIMATION ----------
  document.addEventListener("click", function (e) {
    var sound = e.target.closest && e.target.closest("[data-fips-sound]");
    if (sound) {
      try { localStorage.setItem("fips-sound", soundOn() ? "off" : "on"); } catch (err) { /* private mode */ }
      syncSoundButtons();
      if (soundOn()) { tone(880, 0, 0.08, 0.05, "square"); }      // a click you can hear
      return;
    }
    var skip = e.target.closest && e.target.closest("[data-fips-skip]");
    if (skip) {
      var boot = skip.closest(".fips-boot");
      if (boot) { boot.classList.remove("booting"); boot.classList.add("static"); }
    }
  });

  // The reveal itself is CSS. When each piece starts to appear, play its sound and
  // count the fit score up from 0. #1 appears last and gets the chime.
  document.addEventListener("animationstart", function (e) {
    var el = e.target;
    if (!el.closest || !el.closest(".fips-boot.booting")) { return; }
    if (el.classList.contains("ln")) { tickSound(); return; }
    if (!el.classList.contains("fips-boot-card")) { return; }
    var rank = parseInt(el.getAttribute("data-rank"), 10);
    blip(rank);
    if (rank === 1) { chime(); }
    var num = el.querySelector("[data-countup]");
    if (num && !reducedMotion) { countUp(num, 0, parseFloat(num.getAttribute("data-countup")), 500); }
  }, true);
})();
