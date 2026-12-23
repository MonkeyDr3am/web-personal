/* =========================================
   FUNCIONALIDADES GENERALES
   ========================================= */

document.addEventListener("DOMContentLoaded", function () {

    // -------------------------------------
    // AÑO AUTOMÁTICO DEL PIE DE PÁGINA
    // -------------------------------------

    const currentYear = document.getElementById("current-year");

    if (currentYear) {
        currentYear.textContent = new Date().getFullYear();
    }


    // -------------------------------------
    // MENÚ DE NAVEGACIÓN PARA MÓVILES
    // -------------------------------------

    const menuButton = document.getElementById("menu-toggle");
    const navigation = document.getElementById("primary-navigation");

    if (!menuButton || !navigation) {
        return;
    }

    function closeMenu() {

        navigation.classList.remove("is-open");

        menuButton.setAttribute("aria-expanded", "false");
        menuButton.setAttribute(
            "aria-label",
            "Abrir menú de navegación"
        );

    }

    function toggleMenu() {

        const isOpen = navigation.classList.toggle("is-open");

        menuButton.setAttribute("aria-expanded", String(isOpen));

        menuButton.setAttribute(
            "aria-label",
            isOpen
                ? "Cerrar menú de navegación"
                : "Abrir menú de navegación"
        );

    }

    menuButton.addEventListener("click", toggleMenu);


    // Cerrar el menú al seleccionar una página.
    navigation.querySelectorAll("a").forEach(function (link) {

        link.addEventListener("click", closeMenu);

    });


    // Cerrar el menú al pulsar Escape.
    document.addEventListener("keydown", function (event) {

        if (
            event.key === "Escape" &&
            navigation.classList.contains("is-open")
        ) {
            closeMenu();
            menuButton.focus();
        }

    });


    // Cerrar el menú al volver a una pantalla grande.
    window.addEventListener("resize", function () {

        if (window.innerWidth > 680) {
            closeMenu();
        }

    });

});
