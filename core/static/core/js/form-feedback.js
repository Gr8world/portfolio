(function () {
    "use strict";
    const selector = 'button[type="submit"], input[type="submit"], button:not([type])';
    document.addEventListener("submit", function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || (form.getAttribute("method") || "get").toLowerCase() !== "post" || form.hasAttribute("data-no-submit-feedback")) return;
        if (form.dataset.submitting === "true") {
            event.preventDefault();
            event.stopImmediatePropagation();
            return;
        }
        form.dataset.submitting = "true";
        form.setAttribute("aria-busy", "true");
        const submitter = event.submitter;
        if (submitter && submitter.name && !submitter.disabled) {
            const mirror = document.createElement("input");
            mirror.type = "hidden";
            mirror.name = submitter.name;
            mirror.value = submitter.value;
            mirror.dataset.submitterMirror = "true";
            form.appendChild(mirror);
        }
        form.querySelectorAll(selector).forEach(function (button) {
            if (button === submitter) {
                button.dataset.originalSubmitLabel = button.tagName === "INPUT" ? button.value : button.innerHTML;
                if (button.tagName === "INPUT") button.value = "Submitting...";
                else button.innerHTML = '<span class="inline-flex items-center gap-2"><span class="form-submit-spinner" aria-hidden="true"></span>Submitting...</span>';
            } else button.disabled = true;
            button.setAttribute("aria-disabled", "true");
            button.classList.add("form-is-submitting");
        });
    }, true);
    window.addEventListener("pageshow", function () {
        document.querySelectorAll('form[aria-busy="true"]').forEach(function (form) {
            delete form.dataset.submitting;
            form.removeAttribute("aria-busy");
            form.querySelectorAll("[data-submitter-mirror]").forEach(node => node.remove());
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