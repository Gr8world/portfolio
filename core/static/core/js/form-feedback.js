(function () {
    "use strict";
    const selector = 'button[type="submit"], input[type="submit"], button:not([type])';
    document.addEventListener("submit", function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || (form.getAttribute("method") || "get").toLowerCase() !== "post" || form.hasAttribute("data-no-submit-feedback")) return;
        // A validation handler has already cancelled this submit: never show "Submitting...".
        if (event.defaultPrevented) return;
        if (form.dataset.submitting === "true") {
            event.preventDefault();
            event.stopImmediatePropagation();
            return;
        }
        form.dataset.submitting = "true";
        form.setAttribute("aria-busy", "true");
        const submitter = event.submitter;
        form.querySelectorAll(selector).forEach(function (button) {
            if (button === submitter) {
                button.dataset.originalSubmitLabel = button.tagName === "INPUT" ? button.value : button.innerHTML;
                if (button.tagName === "INPUT") button.value = "Submitting...";
                else button.innerHTML = '<span class="inline-flex items-center gap-2"><span class="form-submit-spinner" aria-hidden="true"></span>Submitting...</span>';
            } else button.disabled = true;
            button.setAttribute("aria-disabled", "true");
            button.classList.add("form-is-submitting");
        });
    }, false);
    window.addEventListener("pageshow", function () {
        document.querySelectorAll('form[aria-busy="true"]').forEach(function (form) {
            delete form.dataset.submitting;
            form.removeAttribute("aria-busy");
            form.querySelectorAll(".form-is-submitting").forEach(function (button) {
                const original = button.dataset.originalSubmitLabel;
                if (original !== undefined) {
                    if (button.tagName === "INPUT") button.value = original;
                    else button.innerHTML = original;
                    delete button.dataset.originalSubmitLabel;
                }
                button.disabled = false;
                button.removeAttribute("aria-disabled");
                button.classList.remove("form-is-submitting");
            });
        });
    });
})();