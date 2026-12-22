// AquaDay leaderboard bridge.
// The Python game (running in WebAssembly) can't easily make HTTP calls, so it
// talks to this script through localStorage:
//   game writes  "aquaday_submit"         -> we POST it to /api/scores
//   game writes  "aquaday_board_request"  -> we GET /api/scores
//   we write     "aquaday_leaderboard"    <- the latest board
// It also gives the game window.aquadayCopy(text) for the share button.
// Nothing is fetched unless the game asks, so an idle or background tab sends no
// requests (and Railway's app sleeping can work).
(function () {
  var SUBMIT = "aquaday_submit";
  var WANT = "aquaday_board_request";
  var BOARD = "aquaday_leaderboard";
  var busy = false;

  function refresh() {
    if (busy) return;
    busy = true;
    fetch("/api/scores", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.text() : null; })
      .then(function (t) { if (t) localStorage.setItem(BOARD, t); })
      .catch(function () {})
      .then(function () { busy = false; });
  }

  function tick() {
    var payload = localStorage.getItem(SUBMIT);
    if (payload) {
      localStorage.removeItem(SUBMIT);
      localStorage.removeItem(WANT);          // the refresh after posting covers it
      fetch("/api/scores", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: payload
      }).catch(function () {}).then(refresh);
      return;
    }
    if (!document.hidden && localStorage.getItem(WANT)) {
      localStorage.removeItem(WANT);
      refresh();
    }
  }

  setInterval(tick, 1000);                    // local check only, no network

  // Clipboard helper for the Daily Crisis "SHARE RESULT" button.
  window.aquadayCopy = function (text) {
    text = String(text);
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta);
      if (!ok) window.prompt("Copy your AquaDay result:", text);   // last resort: copy by hand
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).catch(fallback);
    } else {
      fallback();
    }
  };
})();
