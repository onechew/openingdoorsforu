/* Winter touches, until mid-February.
   Snow: round dots falling at a steady pace with a slight drift, in the background only (behind text and cards).
   Greeting: a speech bubble when the pointer is on the portrait, and a little snow settled on the portrait circle. */
(function () {
  var now = new Date();
  if (now >= new Date(2027, 1, 16)) return;
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var style = document.createElement("style");
  style.textContent =
    ".site-snow{top:0;left:0;right:0;bottom:0;pointer-events:none;overflow:hidden}" +
    ".site-snow--page{position:fixed;z-index:-1}" +
    ".site-snow--hero{position:absolute;z-index:1}" +
    ".site-snow-clip{position:absolute;top:0;left:0;right:0;bottom:0;z-index:-1;pointer-events:none;clip-path:inset(0)}" +
    ".site-snow-clip .site-snow{position:fixed}" +
    ".has-site-snow{isolation:isolate}" +
    ".site-snow i{position:absolute;top:-16px;animation:site-snow linear infinite}" +
    ".site-snow b{display:block;animation:site-snow-sway ease-in-out infinite alternate}" +
    "@keyframes site-snow{from{transform:translateY(0)}to{transform:translateY(calc(100vh + 32px))}}" +
    "@keyframes site-snow-sway{from{margin-left:-7px}to{margin-left:7px}}" +
    ".agent-photo-frame{position:relative}" +
    /* Keep the name above the portrait's soft shadow, otherwise it looks grey */
    ".hero h1,.hero-eyebrow{position:relative;z-index:1}" +
    ".holiday-hello{position:absolute;left:calc(100% + 14px);top:10px;transform:translateX(-6px);opacity:0;" +
    "white-space:nowrap;padding:9px 15px;border-radius:19px;background:#F2EFE4;color:#14161a;font-weight:500;font-size:15px;line-height:1.15;" +
    "letter-spacing:0;pointer-events:none;transition:opacity .25s ease,transform .25s ease}" +
    ".holiday-hello::after{content:'';position:absolute;left:-6px;bottom:0;width:18px;height:16px;background:url(\"data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20viewBox%3D%270%200%2018%2016%27%3E%3Cpath%20fill%3D%27%23F2EFE4%27%20d%3D%27M10%200C10%208%206%2013%200%2016c7%201%2014-1%2018-6V0z%27/%3E%3C/svg%3E\") no-repeat center/100% 100%}" +
    ".agent-photo-frame:hover .holiday-hello{opacity:1;transform:translateX(0)}" +
    /* Phones: no room beside the portrait, so the bubble sits just above it */
    "@media (max-width:700px){.holiday-hello{left:66%;top:-44px}}" +
    ".snow-cap{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none;transform-origin:50% 50%;transition:opacity 5s ease}" +
    ".snow-cap.is-off{opacity:0}" +
        ".snow-ball{position:absolute;border-radius:52% 48% 50% 50%;background:#FBFAF6;pointer-events:none}";
  document.head.appendChild(style);

  /* Greeting on the portrait */
  var frame = document.querySelector(".agent-photo-frame");
  /* Happy Holidays to Dec 31, Happy New Year Jan 1 to 7, then Stay warm until the snow stops. */
  var greeting = now < new Date(2027, 0, 1) ? "Happy Holidays" : now < new Date(2027, 0, 8) ? "Happy New Year" : "Stay warm";
  if (frame && greeting) {
    var hello = document.createElement("span");
    hello.className = "holiday-hello";
    hello.setAttribute("aria-hidden", "true");
    hello.textContent = greeting;
    frame.appendChild(hello);
  }

  /* A little snow settled on top of the portrait circle. */
  if (frame) {
    var cap = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    cap.setAttribute("class", "snow-cap");
    cap.setAttribute("viewBox", "0 0 140 140");
    cap.setAttribute("aria-hidden", "true");
    var capPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
    capPath.setAttribute("fill", "#FBFAF6");
    capPath.setAttribute("stroke", "#FBFAF6");
    capPath.setAttribute("stroke-width", "0.8");
    capPath.setAttribute("stroke-linejoin", "round");
    /* Drifted snow: deepest a little off the top, thinning to nothing down both sides. */
    var capShape = function (depth) {
      var outer = [];
      var inner = [];
      for (var deg = -66; deg <= 62; deg += 2) {
        var u = (deg + 4) / (deg < -4 ? 62 : 66);
        var fall = Math.pow(Math.cos(u * Math.PI / 2), 0.85);
        var lump = 1 + 0.16 * Math.sin(deg * 0.11 + 0.6) + 0.07 * Math.sin(deg * 0.27 + 2.1);
        var r = 69.2 + 8.5 * depth * fall * lump;
        var a = deg * Math.PI / 180;
        outer.push((70 + Math.sin(a) * r).toFixed(1) + " " + (70 - Math.cos(a) * r).toFixed(1));
        inner.unshift((70 + Math.sin(a) * 68.6).toFixed(1) + " " + (70 - Math.cos(a) * 68.6).toFixed(1));
      }
      capPath.setAttribute("d", "M" + outer.concat(inner).join(" L") + " Z");
    };
    capShape(1);
    cap.appendChild(capPath);
    frame.appendChild(cap);

    /* The snow follows the pointer (or a finger) left and right along the top of the circle.
       Keep waving and it gets pushed off the side; it settles again after a while. */
    var travelled = 0;
    var turns = 0;
    var lastX = null;
    var dir = 1;
    var resettle;
    var angle = 0;
    var brush = function () {
      /* One sweep knocks the snow off: it breaks into a few snowballs that are
         tossed in the direction of the sweep and drop. */
      cap.style.transition = "opacity .18s ease";
      cap.classList.add("is-off");
      var radius = frame.offsetWidth / 2;
      var sizes = [14, 10, 7];
      var start = [34, 50, 22];
      sizes.forEach(function (size, n) {
        var ball = document.createElement("span");
        var a = dir * start[n] * Math.PI / 180;
        ball.className = "snow-ball";
        ball.style.width = size + "px";
        ball.style.height = size + "px";
        ball.style.left = radius + Math.sin(a) * (radius + 3) - size / 2 + "px";
        ball.style.top = radius - Math.cos(a) * (radius + 3) - size / 2 + "px";
        frame.appendChild(ball);
        if (typeof ball.animate !== "function") { ball.remove(); return; }
        /* Slides off the round shoulder, clears the edge, then drops, speeding up like a real fall. */
        var out = dir * (radius * (1 - Math.abs(Math.sin(a))) + 8 + n * 5);
        ball.animate(
          [
            { transform: "translate(0,0)", opacity: 1 },
            { transform: "translate(" + out * 0.8 + "px," + radius * 0.3 + "px)", opacity: 1, offset: 0.4 },
            { transform: "translate(" + out + "px," + radius * 1.2 + "px)", opacity: 1, offset: 0.75 },
            { transform: "translate(" + out * 1.05 + "px," + (radius * 2 + 30) + "px)", opacity: 0 }
          ],
          { duration: 560 + n * 80, delay: n * 45, easing: "cubic-bezier(.45,0,.95,.6)", fill: "both" }
        ).onfinish = function () { ball.remove(); };
      });
      window.clearTimeout(resettle);
      resettle = window.setTimeout(function () {
        /* Snow builds up again from a thin dusting. */
        cap.style.transition = "none";
        cap.style.transform = "";
        capShape(0.12);
        void cap.getBoundingClientRect();
        cap.style.transition = "opacity 1.6s ease";
        cap.classList.remove("is-off");
        var began = null;
        var grow = function (now) {
          if (began === null) began = now;
          var k = Math.min(1, (now - began) / 2800);
          capShape(0.12 + 0.88 * (1 - Math.pow(1 - k, 2)));
          if (k < 1 && !cap.classList.contains("is-off")) window.requestAnimationFrame(grow);
          else if (k >= 1) cap.style.transition = "";
        };
        window.requestAnimationFrame(grow);
      }, 2200);
    };
    /* Listen on the whole page: the snow sits on and above the top edge of the circle,
       so the pointer is often just outside the portrait while sweeping it. */
    var inside = false;
    document.addEventListener("pointermove", function (event) {
      var box = frame.getBoundingClientRect();
      var near = event.clientX > box.left - 36 && event.clientX < box.right + 36 &&
        event.clientY > box.top - 46 && event.clientY < box.bottom + 10;
      if (!near) {
        if (inside) {
          inside = false;
          lastX = null;
          travelled = 0;
          turns = 0;
          if (!cap.classList.contains("is-off")) {
            cap.style.transition = "transform .6s ease";
            cap.style.transform = "rotate(0deg)";
          }
        }
        return;
      }
      inside = true;
      if (cap.classList.contains("is-off")) return;
      var rel = (event.clientX - (box.left + box.width / 2)) / (box.width / 2);
      rel = Math.max(-1, Math.min(1, rel));
      if (lastX !== null) {
        var step = event.clientX - lastX;
        if (Math.abs(step) > 1) {
          var now = step > 0 ? 1 : -1;
          if (now !== dir) turns += 1;
          dir = now;
        }
        travelled += Math.abs(step);
      }
      lastX = event.clientX;
      angle = rel * 9;
      cap.style.transition = "transform .32s cubic-bezier(.2,.7,.3,1)";
      cap.style.transform = "rotate(" + angle.toFixed(1) + "deg)";
      /* Needs a real left-right wave: several changes of direction. */
      if (turns >= 4 && travelled > 280) { travelled = 0; turns = 0; brush(); }
    }, { passive: true });
  }

  if (still) return;

  /* Light snow: tiny uneven specks, some a little longer than wide and tilted, each falling and drifting at its own pace. */
  var small = window.innerWidth < 700;
  var SHAPES = ["58% 42% 55% 45%", "46% 54% 40% 60%", "62% 38% 48% 52%", "50%"];
  var seed = 7;
  function rnd() {
    seed = (seed * 16807) % 2147483647;
    return (seed % 10000) / 10000;
  }

  function build(kind) {
    var color = kind === "hero" ? "#F2EFE4" : "#b7c4d6";
    var layer = document.createElement("div");
    layer.className = "site-snow site-snow--" + kind;
    layer.setAttribute("aria-hidden", "true");
    seed = 7;
    var count = small ? 22 : 44;
    for (var i = 0; i < count; i += 1) {
      var fall = document.createElement("i");
      var flake = document.createElement("b");
      var w = 1.4 + rnd() * 1.8;
      var h = w * (1 + rnd() * 0.55);
      var d = 14 + rnd() * 14;
      fall.style.left = (rnd() * 100).toFixed(2) + "%";
      fall.style.animationDuration = d.toFixed(1) + "s";
      fall.style.animationDelay = (-rnd() * d).toFixed(1) + "s";
      flake.style.width = w.toFixed(2) + "px";
      flake.style.height = h.toFixed(2) + "px";
      flake.style.opacity = (0.5 + rnd() * 0.45).toFixed(2);
      flake.style.backgroundColor = color;
      flake.style.borderRadius = SHAPES[i % SHAPES.length];
      flake.style.rotate = Math.round(rnd() * 180) + "deg";
      flake.style.animationDuration = (4 + rnd() * 5).toFixed(1) + "s";
      flake.style.animationDelay = (-rnd() * 6).toFixed(1) + "s";
      fall.appendChild(flake);
      layer.appendChild(fall);
    }
    return layer;
  }

  /* Over the hero photo, under the hero text. */
  var heroMedia = document.querySelector(".hero-media");
  if (heroMedia) heroMedia.appendChild(build("hero"));

  /* Page background, for the gaps between sections. */
  document.body.appendChild(build("page"));

  /* Each section paints its own background, so the same viewport-fixed snow is shown
     inside every section, above its background and below its content. */
  var clips = [];
  var sections = document.querySelectorAll("section");
  for (var k = 0; k < sections.length; k += 1) {
    var sec = sections[k];
    if (sec.classList.contains("hero") || (sec.parentElement && sec.parentElement.closest("section"))) continue;
    if (window.getComputedStyle(sec).position === "static") sec.style.position = "relative";
    sec.classList.add("has-site-snow");
    var clip = document.createElement("div");
    clip.className = "site-snow-clip";
    clip.setAttribute("aria-hidden", "true");
    clip.appendChild(build("page"));
    sec.insertBefore(clip, sec.firstChild);
    clips.push(clip);
  }

  /* Only the sections on screen keep their snow running. */
  if ("IntersectionObserver" in window) {
    var watcher = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        var layer = entry.target.querySelector(".site-snow-clip");
        if (layer) layer.style.display = entry.isIntersecting ? "" : "none";
      });
    }, { rootMargin: "120px 0px" });
    clips.forEach(function (c) { watcher.observe(c.parentElement); });
  }
})();
