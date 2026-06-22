(function () {
  function animateRing(el) {
    const score = parseInt(el.dataset.score || "0", 10);
    const circle = el.querySelector(".score-ring-fill");
    const numEl = el.querySelector(".num");
    if (!circle) return;

    const radius = circle.r.baseVal.value;
    const circumference = 2 * Math.PI * radius;
    circle.style.strokeDasharray = `${circumference} ${circumference}`;
    circle.style.strokeDashoffset = circumference;

    let color = "#22C55E";
    if (score < 50) color = "#EF4444";
    else if (score < 75) color = "#F59E0B";
    circle.style.stroke = color;

    requestAnimationFrame(function () {
      const offset = circumference - (score / 100) * circumference;
      circle.style.strokeDashoffset = offset;
    });

    if (numEl) {
      let current = 0;
      const step = Math.max(1, Math.round(score / 40));
      const interval = setInterval(function () {
        current += step;
        if (current >= score) {
          current = score;
          clearInterval(interval);
        }
        numEl.textContent = current;
      }, 20);
    }
  }

  function animateBar(el) {
    const value = el.dataset.value || "0";
    const fill = el.querySelector(".progress-fill");
    if (!fill) return;
    requestAnimationFrame(function () {
      fill.style.width = value + "%";
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".score-ring-wrap").forEach(animateRing);
    document.querySelectorAll(".progress-bar-anim").forEach(animateBar);
  });
})();
