
/* =========================================
   GESTIÓN DEL TEMA VISUAL
   ========================================= */

(function () {

    const STORAGE_KEY = "personal-web-theme";

    const root = document.documentElement;

    // Detectar la preferencia del sistema operativo.
    const systemPrefersDark = window.matchMedia(
        "(prefers-color-scheme: dark)"
    );

    // Recuperar el tema guardado, si existe.
    function getSavedTheme() {

        try {
            return localStorage.getItem(STORAGE_KEY);
        } catch (error) {
            return null;
        }

    }

    // Determinar qué tema debe utilizarse.
    function getInitialTheme() {

        const savedTheme = getSavedTheme();

        if (savedTheme === "light" || savedTheme === "dark") {
            return savedTheme;
        }

        return systemPrefersDark.matches ? "dark" : "light";

    }

    // Aplicar el tema al documento.
    function applyTheme(theme) {

        root.setAttribute("data-theme", theme);

    }

    // Inicializar el tema antes de mostrar la página.
    applyTheme(getInitialTheme());


    // Actualizar el botón del selector.
    function updateThemeButton(theme) {

        const button = document.getElementById("theme-toggle");
        const icon = document.getElementById("theme-icon");
        const label = document.getElementById("theme-label");

        if (!button || !icon || !label) {
            return;
        }

        const isDark = theme === "dark";

        icon.textContent = isDark ? "☾" : "☀";
        label.textContent = isDark ? "Modo claro" : "Modo oscuro";

        button.setAttribute("aria-pressed", String(isDark));

    }


    // Cambiar el tema manualmente.
    function toggleTheme() {

        const currentTheme = root.getAttribute("data-theme");

        const newTheme = currentTheme === "dark"
            ? "light"
            : "dark";

        applyTheme(newTheme);
        updateThemeButton(newTheme);

        try {
            localStorage.setItem(STORAGE_KEY, newTheme);
        } catch (error) {
            console.warn("No se pudo guardar la preferencia de tema.");
        }

    }


    // Configurar los eventos cuando el documento esté preparado.
    function initializeThemeControls() {

        updateThemeButton(root.getAttribute("data-theme"));

        const button = document.getElementById("theme-toggle");

        if (button) {
            button.addEventListener("click", toggleTheme);
        }

    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeThemeControls
        );
    } else {
        initializeThemeControls();
    }


    // Escuchar cambios del tema del sistema.
    // Solo se aplican si el usuario no ha elegido uno manualmente.
    systemPrefersDark.addEventListener("change", function (event) {

        if (getSavedTheme() !== "light" &&
            getSavedTheme() !== "dark") {

            const newTheme = event.matches ? "dark" : "light";

            applyTheme(newTheme);
            updateThemeButton(newTheme);

        }

    });

})();
