(function () {
    "use strict";
    const style = document.createElement("style");
    style.textContent = ".live-field-error{display:block;margin-top:.35rem;color:#dc2626;font-size:.75rem;line-height:1.4}.live-field-invalid{border-color:#dc2626!important;box-shadow:0 0 0 2px rgba(220,38,38,.08)!important}.live-field-valid{border-color:#16a34a!important}";
    document.head.appendChild(style);

    function isValidEmail(value) {
        if (!value) return true;
        if (value.length > 254 || /\\s/.test(value)) return false;
        const parts = value.split("@");
        if (parts.length !== 2 || !parts[0] || parts[0].length > 64) return false;
        const labels = parts[1].split(".");
        if (labels.length < 2 || labels.some(label => !label || label.length > 63 || label.startsWith("-") || label.endsWith("-"))) return false;
        return /^[A-Za-z]{2,}$/.test(labels[labels.length - 1]) && /^[A-Za-z0-9.!#$%&'*+/=?^_{}|~-]+$/.test(parts[0]);
    }

    function isNameField(field) {
        const identity = ((field.name || "") + " " + (field.id || "")).toLowerCase();
        return /(^|[\\s_-])(name|full_name|first_name|last_name|contact_name|applicant_name)([\\s_-]|$)/.test(identity);
    }

    function isValidName(value) {
        if (!value || !/^[\\p{L}\\p{M}]+(?:[ .’'-][\\p{L}\\p{M}]+)*$/u.test(value)) return false;
        return (value.match(/[\\p{L}]/gu) || []).length >= 2;
    }

    function getError(field) {
        const value = (field.value || "").trim();
        if (field.type === "email" && value && !isValidEmail(value)) return "Enter a complete email address, for example name@gmail.com.";
        if (field.required && !value) return field.type === "file" ? "Please choose a file." : "This field is required.";
        if (isNameField(field) && value && !isValidName(value)) return "Enter a valid name using letters only (spaces, apostrophes and hyphens are allowed).";
        if (value && field.minLength > 0 && value.length < field.minLength) return "Enter at least " + field.minLength + " characters.";
        if (value && field.maxLength > 0 && value.length > field.maxLength) return "Use no more than " + field.maxLength + " characters.";
        if (field.type === "url" && value && !field.validity.valid) return "Enter a complete URL beginning with https:// or http://.";
        if (field.type === "file" && field.required && !field.files.length) return "Please choose a file.";
        if (!field.validity.valid) return field.validationMessage || "Please check this value.";
        return "";
    }

    function errorNode(field) {
        let node = field.parentElement && field.parentElement.querySelector(":scope > [data-live-error]");
        if (!node) {
            node = document.createElement("p");
            node.className = "live-field-error";
            node.dataset.liveError = "true";
            node.setAttribute("role", "alert");
            const wrapper = field.closest("[data-validation-group]") || field.parentElement;
            if (wrapper) wrapper.appendChild(node);
        }
        return node;
    }

    function validate(field, force) {
        if (!field || field.disabled || field.type === "hidden" || ["submit", "button", "reset"].includes(field.type) || field.id === "phone" || field.id === "phone_country_search") return true;
        const value = (field.value || "").trim();
        if (!force && !field.dataset.liveTouched) return true;
        if (!value && !field.required) {
            field.classList.remove("live-field-invalid", "live-field-valid");
            field.removeAttribute("aria-invalid");
            const old = field.parentElement && field.parentElement.querySelector(":scope > [data-live-error]");
            if (old) old.remove();
            return true;
        }
        const error = getError(field);
        const node = errorNode(field);
        node.textContent = error;
        node.hidden = !error;
        field.classList.toggle("live-field-invalid", !!error);
        field.classList.toggle("live-field-valid", !error && !!value);
        field.setAttribute("aria-invalid", error ? "true" : "false");
        return !error;
    }

    function initForm(form) {
        if (form.dataset.liveValidationReady === "1") return;
        form.dataset.liveValidationReady = "1";
        // Keep custom inline errors visible instead of browser popups. checkValidity()
        // still evaluates required/pattern/type constraints during our submit pass.
        form.noValidate = true;
        form.querySelectorAll("input, textarea, select").forEach(field => {
            if (field.type === "hidden" || ["submit", "button", "reset"].includes(field.type)) return;
            field.addEventListener("input", () => { field.dataset.liveTouched = "1"; validate(field, false); });
            field.addEventListener("change", () => { field.dataset.liveTouched = "1"; validate(field, true); });
            field.addEventListener("blur", () => { field.dataset.liveTouched = "1"; validate(field, true); });
        });
        // Capture at the form, before the submit-feedback handler runs on document bubble.
        form.addEventListener("submit", event => {
            let valid = true;
            form.querySelectorAll("input, textarea, select").forEach(field => {
                if (field.type === "hidden" || ["submit", "button", "reset"].includes(field.type)) return;
                field.dataset.liveTouched = "1";
                if (!validate(field, true)) valid = false;
            });
            if (!valid) {
                event.preventDefault();
                event.stopPropagation();
                const firstInvalid = form.querySelector('[aria-invalid="true"]');
                if (firstInvalid) firstInvalid.focus();
            }
        }, true);
    }

    function init() { document.querySelectorAll("form").forEach(initForm); }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();