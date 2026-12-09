(function () {
    "use strict";

    // Native browser validation bubbles only. No inline error nodes and no
    // form.noValidate: the browser blocks submission before submit handlers run.
    const NAME_FIELDS = /(^|[\s_-])(name|full_name|first_name|last_name|contact_name|applicant_name)([\s_-]|$)/i;

    function isNameField(field) {
        return NAME_FIELDS.test((field.name || "") + " " + (field.id || ""));
    }

    function validName(value) {
        const normalized = value.normalize("NFC").trim().replace(/\s+/gu, " ");
        if (!normalized || normalized.length > 200) return false;
        if (!/^[\p{L}\p{M}]+(?:[ '\u2019.-][\p{L}\p{M}]+)*$/u.test(normalized)) return false;
        return (normalized.match(/\p{L}/gu) || []).length >= 2;
    }

    function validCompleteEmail(value) {
        if (!value || value.length > 254 || /\s/.test(value)) return false;
        const parts = value.split("@");
        if (parts.length !== 2 || !parts[0] || parts[0].length > 64) return false;
        const labels = parts[1].split(".");
        if (labels.length < 2 || labels.some(label =>
            !label || label.length > 63 || label.startsWith("-") || label.endsWith("-")
        )) return false;
        return /^[A-Za-z]{2,}$/.test(labels[labels.length - 1]) &&
            /^[A-Za-z0-9.!#$%&'*+/=?^_{}|~-]+$/.test(parts[0]);
    }

    function updateValidity(field) {
        if (!(field instanceof HTMLElement) || !("setCustomValidity" in field)) return;
        if (field.disabled || field.type === "hidden" || ["submit", "button", "reset"].includes(field.type)) return;

        let message = "";
        const value = field.value || "";
        if (isNameField(field) && value.length && !validName(value)) {
            message = "Enter a valid full name using letters. Spaces, apostrophes and hyphens are allowed between names.";
        } else if (field.type === "email" && value && !validCompleteEmail(value)) {
            message = "Enter a complete email address, for example name@gmail.com.";
        }
        field.setCustomValidity(message);
    }

    function initForm(form) {
        if (form.dataset.nativeValidationReady === "1") return;
        form.dataset.nativeValidationReady = "1";
        form.querySelectorAll("input, textarea, select").forEach(field => {
            field.addEventListener("input", () => {
                updateValidity(field);
                if (field.value && !field.validity.valid) field.reportValidity();
            });
            field.addEventListener("change", () => {
                updateValidity(field);
                if (field.value && !field.validity.valid) field.reportValidity();
            });
            field.addEventListener("blur", () => updateValidity(field));
            updateValidity(field);
        });
    }

    function init() {
        document.querySelectorAll("form").forEach(initForm);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();