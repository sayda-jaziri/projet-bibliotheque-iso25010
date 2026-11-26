// Effet de bascule 3D (« tilt ») sur les éléments [data-tilt].
// Fichier externe : compatible avec la CSP « script-src 'self' » (aucun script inline).
(function () {
  "use strict";

  const mouvementReduit = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pointeurFin = window.matchMedia("(pointer: fine)").matches;
  if (mouvementReduit || !pointeurFin) return;

  const ANGLE_MAX = 10; // degrés

  document.querySelectorAll("[data-tilt]").forEach(function (el) {
    let image = null;

    el.addEventListener("pointermove", function (e) {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width; // 0 → 1
      const y = (e.clientY - r.top) / r.height;
      if (image) cancelAnimationFrame(image);
      image = requestAnimationFrame(function () {
        el.style.setProperty("--ry", ((x - 0.5) * 2 * ANGLE_MAX).toFixed(2) + "deg");
        el.style.setProperty("--rx", ((0.5 - y) * 2 * ANGLE_MAX).toFixed(2) + "deg");
        el.style.setProperty("--mx", (x * 100).toFixed(1) + "%");
        el.style.setProperty("--my", (y * 100).toFixed(1) + "%");
      });
    });

    el.addEventListener("pointerleave", function () {
      if (image) cancelAnimationFrame(image);
      el.style.setProperty("--rx", "0deg");
      el.style.setProperty("--ry", "0deg");
    });
  });
})();
