(function () {
    "use strict";

    const style = document.createElement("style");
    style.textContent = ".live-field-error{display:block;margin-top:.35rem;color:#dc2626;font-size:.75rem;line-height:1.4}.live-field-invalid{border-color:#dc2626!important;box-shadow:0 0 0 2px rgba(220,38,38,.08)!important}.live-field-valid{border-color:#16a34a!important}";
    document.head.appendChild(style);

    const NAME_FIELDS = /(^|[\\s_-])(name|full_name|first_name|last_name|contact_name|applicant_name)([\\s_-]|$)/i;
    function validEmail(value) {
        if (value.length > 254 || /\\s/.test(value)) return false;
        const parts = value.split("@");
        if (parts.length !== 2 || !parts[0] || parts[0].length > 64) return false;
        const labels = parts[1].split(".");
        if (labels.length < 2 || labels.some(label => !label || label.length > 63 || label.startsWith("-") || label.endsWith("-"))) return false;
        return /^[A-Za-z]{2,}$/.test(labels[labels.length - 1]) &&
            /^[A-Za-z0-9.!#$%&'*+/=?^_{}|~-]+$/.test(parts[0]);
    }

    function isNameField(field) {
        return NAME_FIELDS.test((field.name || "") + " " + (field.id || ""));
    }

    function validName(value) {
        const normalized = value.trim().replace(/\\s+/g, " ");
        if (!normalized || normalized.length > 200) return false;
        // Full names may contain spaces, Unicode letters, combining marks, apostrophes and hyphens.
        if (!/^[\\p{L}\\p{M}]+(?:[ '’.-][\\p{L}\\p{M}]+)*$/u.test(normalized)) return false;
        return (normalized.match(/\\p{L}/gu) || []).length >= 2;
    }

    function messageFor(field) {
        const value = (field.value || "").trim();
        if (field.type === "file") {
            if (field.required && (!field.files || !field.files.length)) return "Please choose a file.";
            if (field.files && field.files.length && field.accept) {
                const accepted = field.accept.split(",").map(x => x.trim().toLowerCase());
                const file = field.files[0];
                const ext = "." + file.name.split(".").pop().toLowerCase();
                if (accepted.length && !accepted.some(rule => rule.startsWith(".") ? rule === ext : rule.endsWith("/*") ? file.type.startsWith(rule.slice(0, -1)) : file.type === rule)) {
                    return "Choose a file in the accepted format.";
                }
            }
            return "";
        }
        if (field.required && !value) return "This field is required.";
        if (!value) return "";
        if (isNameField(field) && !validName(value)) return "Enter a valid full name using letters. Spaces between names, apostrophes and hyphens are allowed.";
        if (field.type === "email" && !validEmail(value)) return "Enter a complete email address, for example name@company.com.";
        if (field.minLength > 0 && value.length < field.minLength) return "Enter at least " + field.minLength + " characters.";
        if (field.maxLength > 0 && value.length > field.maxLength) return "Use no more than " + field.maxLength + " characters.";
        if (field.type === "url" && !/^https?:\\/\\//i.test(value)) return "Enter a complete URL beginning with https:// or http://.";
        if (field.id === "phone" && !field.validity.valid) return field.validationMessage || "Enter a valid phone number for the selected country.";
        if (field.pattern && !new RegExp("^(?:" + field.pattern + ")$").test(value)) return field.title || "Please use the requested format.";
        return "";
    }

    function getErrorNode(field) {
        const group = field.closest("[data-validation-group]") || field.parentElement;
        if (!group) return null;
        let node = group.querySelector(":scope > [data-live-error]");
        if (!node) {
            node = document.createElement("p");
            node.className = "live-field-error";
            node.dataset.liveError = "true";
            node.setAttribute("role", "alert");
            group.appendChild(node);
        }
        return node;
    }

    function validate(field, force) {
        if (!field || field.disabled || field.type === "hidden" || ["submit", "button", "reset"].includes(field.type)) return true;
        if (!force && !field.dataset.liveTouched) return true;
        const value = (field.value || "").trim();
        const error = messageFor(field);
        if (field.id === "phone") {
            // The country-aware phone widget owns its dedicated inline message.
            const phoneError = document.getElementById("phone-live-error");
            if (phoneError) {
                phoneError.textContent = error;
                phoneError.hidden = !error;
            }
            field.classList.toggle("live-field-invalid", !!error);
            field.setAttribute("aria-invalid", error ? "true" : "false");
            return !error;
        }
        if (!value && !field.required) {
            field.classList.remove("live-field-invalid", "live-field-valid");
            field.removeAttribute("aria-invalid");
            const old = (field.closest("[data-validation-group]") || field.parentElement)?.querySelector(":scope > [data-live-error]");
            if (old) old.remove();
            return true;
        }
        const node = getErrorNode(field);
        if (node) {
            node.textContent = error;
            node.hidden = !error;
        }
        field.classList.toggle("live-field-invalid", !!error);
        field.classList.toggle("live-field-valid", !error && !!value);
        field.setAttribute("aria-invalid", error ? "true" : "false");
        return !error;
    }

    function eligibleFields(form) {
        return Array.from(form.querySelectorAll("input, textarea, select")).filter(field =>
            !field.disabled && field.type !== "hidden" && !["submit", "button", "reset"].includes(field.type)
        );
    }

    function initForm(form) {
        if (form.dataset.liveValidationReady === "1") return;
        form.dataset.liveValidationReady = "1";
        form.noValidate = true;

        eligibleFields(form).forEach(field => {
            field.addEventListener("input", () => {
                field.dataset.liveTouched = "1";
                validate(field, false);
            });
            field.addEventListener("change", () => {
                field.dataset.liveTouched = "1";
                validate(field, true);
            });
            field.addEventListener("blur", () => {
                field.dataset.liveTouched = "1";
                validate(field, true);
            });
        });
    }

    // Capture at document level, before submit-feedback or any page-specific submit handler.
    // This guarantees an invalid form never enters its "Submitting..." state.
    document.addEventListener("submit", function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || form.hasAttribute("data-no-live-validation")) return;
        initForm(form);
        let valid = true;
        eligibleFields(form).forEach(field => {
            field.dataset.liveTouched = "1";
            if (!validate(field, true)) valid = false;
        });
        if (!valid) {
            event.preventDefault();
            event.stopImmediatePropagation();
            const firstInvalid = form.querySelector('[aria-invalid="true"], .live-field-invalid');
            if (firstInvalid) firstInvalid.focus();
        }
    }, true);

    function init() {
        document.querySelectorAll("form").forEach(initForm);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();
