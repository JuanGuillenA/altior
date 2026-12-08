// Aplica el tema guardado antes de pintar la página, para que el modo oscuro no parpadee al cargar.
// Va en un archivo propio (no en línea) para cumplir la política de seguridad de contenido (CSP).
(function () {
  try {
    var preferencia = localStorage.getItem("altior-tema");
    var oscuro =
      preferencia === "oscuro" ||
      (preferencia !== "claro" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    if (oscuro) {
      document.documentElement.classList.add("dark");
      document.documentElement.style.colorScheme = "dark";
    }
  } catch (error) {
    document.documentElement.classList.remove("dark");
  }
})();
