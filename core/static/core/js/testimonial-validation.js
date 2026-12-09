(function () {
    "use strict";

    const rules = {
        name: {
            test: value => /^[\p{L}\p{M} .’'-]+$/u.test(value) && (value.match(/[\p{L}]/gu) || []).length >= 2,
            message: "Enter a valid name using letters, spaces, apostrophes or hyphens."
        },
        position: {
            test: value => /^[\p{L}\p{M} .’'&/+,()-]+$/u.test(value) && (value.match(/[\p{L}]/gu) || []).length >= 2,
            message: "Enter a valid position using letters and common punctuation. Numbers are not allowed."
        },
        company: {
            test: value => !value || (/^[\p{L}\p{M}\p{N} .’'&/+,()-]+$/u.test(value) && (value.match(/[\p{L}]/gu) || []).length >= 2),
            message: "Enter a valid company name containing at least two letters."
        },
        message: {
            test: value => value.length >= 10 && value.length <= 3000,
            message: "Your review must contain at least 10 characters."
        }
    };

    function init() {
        document.querySelectorAll("#public-testimonial-form [data-testimonial-validate]").forEach(input => {
            const kind = input.dataset.testimonialValidate;
            const rule = rules[kind];
            if (!rule) return;

            const validate = showPopup => {
                const value = input.value.trim();
                let message = "";
                if (input.required && !value) {
                    message = "This field is required.";
                } else if (value && !rule.test(value)) {
                    message = rule.message;
                }
                input.setCustomValidity(message);
                if (showPopup && message && document.activeElement === input) {
                    input.reportValidity();
                }
                return !message;
            };

            input.addEventListener("input", () => validate(true));
            input.addEventListener("blur", () => validate(true));
            input.addEventListener("change", () => validate(true));
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();