/* =========================================
   INTERACCIONES DEL PANEL DE ADMINISTRACIÓN
   ========================================= */

document.addEventListener("DOMContentLoaded", () => {
    const confirmationForms = document.querySelectorAll("form[data-confirm]");

    confirmationForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const message = form.dataset.confirm;

            if (!window.confirm(message)) {
                event.preventDefault();
            }
        });
    });
});
