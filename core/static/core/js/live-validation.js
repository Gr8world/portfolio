(function () {
    "use strict";

    // Use the browser's native constraint-validation UI (the same popup shown
    // for required fields). Never create inline error paragraphs or disable
    // native validation with form.noValidate.

    const NAME_FIELDS = /(^|[\\s_-])(name|full_name|first_name|last_name|contact_name|applicant_name)([\\s_-]|$)/i;

    function isNameField(field) {
        return NAME_FIELDS.test((field.name || "") + " " + (field.id || ""));
    }

    function validName(value) {
        const normalized = value.normalize("NFC");
        if (!normalized.trim() || normalized.length > 200) return false;
        if (/^\\s|\\s$|\\s{2,}/u.test(normalized)) return false;
        if (!/^[\\p{L}\\p{M}]+(?:[ '\\u2019.\\-][\\p{L}\\p{M}]+)*$/u.test(normalized)) return false;
        return (normalized.match(/\\p{L}/gu) || []).length >= 2;
    }

    function validCompleteEmail(value) {
        if (!value || value.length > 254 || /\\s/.test(value)) return false;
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
        const value = (field.value || "");

        if (isNameField(field) && value.trim() && !validName(value)) {
            message = "Enter a valid full name. Use letters, with single spaces, apostrophes or hyphens between names.";
        } else if (field.type === "email" && value && !validCompleteEmail(value)) {
            message = "Enter a complete email address, for example name@gmail.com.";
        }
        field.setCustomValidity(message);
    }

    function initForm(form) {
        if (form.dataset.nativeValidationReady === "1") return;
        form.dataset.nativeValidationReady = "1";
        form.querySelectorAll("input, textarea, select").forEach(field => {
            field.addEventListener("input", () => updateValidity(field));
            field.addEventListener("change", () => updateValidity(field));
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