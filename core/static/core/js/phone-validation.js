(function () {
    "use strict";

    const DEBOUNCE_MS = 80;

    function initPhoneField(root) {
        if (root.dataset.phoneReady === "1") return;
        root.dataset.phoneReady = "1";

        const countryInput = root.querySelector("[data-phone-country]");
        const phoneInput = root.querySelector("[data-phone-input]");
        const toggle = root.querySelector("[data-country-toggle]");
        const current = root.querySelector("[data-country-current]");
        const menu = root.querySelector("[data-country-menu]");
        const search = root.querySelector("[data-country-search]");
        const empty = root.querySelector("[data-country-empty]");
        const options = Array.from(root.querySelectorAll("[data-country-option]"));
        if (!countryInput || !phoneInput || !toggle || !current || !menu || !search || !empty || !options.length) return;

        let activeCountry = options.find(option => option.dataset.value === countryInput.value) ||
            options.find(option => option.dataset.value === "IN|91") || options[0];
        let debounceId;
        let requestController;
        let requestVersion = 0;

        function closeMenu() {
            menu.style.display = "none";
            toggle.setAttribute("aria-expanded", "false");
        }

        function filterCountries(query) {
            const term = query.trim().toLowerCase();
            let visible = 0;
            options.forEach(option => {
                const matches = (option.dataset.label + " " + option.dataset.value).toLowerCase().includes(term);
                option.parentElement.style.display = matches ? "block" : "none";
                if (matches) visible += 1;
            });
            empty.style.display = visible ? "none" : "block";
        }

        function applyCountry(option, clearNumber) {
            activeCountry = option;
            countryInput.value = option.dataset.value;
            const label = option.dataset.label.trim();
            const flag = Array.from(label).slice(0, 2).join("");
            const code = (label.match(/\+[0-9]+/) || [""])[0];
            current.textContent = (flag + " " + code).trim();
            options.forEach(item => {
                item.setAttribute("aria-selected", item === option ? "true" : "false");
                item.style.background = item === option ? "#fffbeb" : "#fff";
            });
            if (clearNumber) phoneInput.value = "";
            phoneInput.placeholder = option.dataset.example ? "e.g. " + option.dataset.example : "Mobile number";
            phoneInput.maxLength = Number(option.dataset.maxLength || 15);
            phoneInput.setCustomValidity("");
            closeMenu();
            validateOnServer(false);
        }

        async function validateOnServer(showPopup) {
            const phone = phoneInput.value.trim();
            const version = ++requestVersion;
            if (requestController) requestController.abort();
            phoneInput.setCustomValidity("");

            if (!phone) return true;

            const form = phoneInput.closest("form");
            const csrf = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
            if (!csrf) return true;

            requestController = new AbortController();
            try {
                const response = await fetch(root.dataset.validationUrl, {
                    method: "POST",
                    credentials: "same-origin",
                    signal: requestController.signal,
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrf.value
                    },
                    body: JSON.stringify({
                        phone: phone,
                        country: countryInput.value
                    })
                });
                if (!response.ok) throw new Error("Validation request failed");
                const result = await response.json();
                if (version !== requestVersion) return false;
                phoneInput.setCustomValidity(result.valid ? "" : result.message);
                if (showPopup && !result.valid && document.activeElement === phoneInput) {
                    phoneInput.reportValidity();
                }
                return result.valid;
            } catch (error) {
                if (error.name !== "AbortError" && version === requestVersion) {
                    phoneInput.setCustomValidity("");
                }
                return false;
            }
        }

        function scheduleValidation(showPopup) {
            window.clearTimeout(debounceId);
            if (requestController) requestController.abort();

            const digits = phoneInput.value.replace(/\D/g, "");
            if (!digits) {
                requestVersion += 1;
                phoneInput.setCustomValidity("");
                return;
            }

            const maxLength = Number(activeCountry && activeCountry.dataset.maxLength || 15);
            const region = (countryInput.value.split("|")[0] || "").toUpperCase();

            // Fast client-side checks run on the very same keystroke.
            if (digits.length > maxLength) {
                phoneInput.setCustomValidity(activeCountry.dataset.ruleMessage ||
                    "This mobile number is longer than allowed for the selected country.");
                if (showPopup && document.activeElement === phoneInput) phoneInput.reportValidity();
                return;
            }

            if (region === "IN" && !/^[6789]/.test(digits)) {
                phoneInput.setCustomValidity(
                    "For India (+91), mobile numbers must be 10 digits and start with 6, 7, 8 or 9."
                );
                if (showPopup && document.activeElement === phoneInput) phoneInput.reportValidity();
                return;
            }

            phoneInput.setCustomValidity("");
            const allowedLengths = (activeCountry.dataset.allowedLengths || "")
                .split(",").map(Number).filter(Boolean);
            // Too many digits are always invalid, even for countries with
            // multiple supported national-number lengths.
            if (digits.length > maxLength) {
                phoneInput.setCustomValidity(activeCountry.dataset.ruleMessage ||
                    "This mobile number is too long for the selected country.");
                if (showPopup && document.activeElement === phoneInput) phoneInput.reportValidity();
                return;
            }

            // Validate with Django as soon as a supported complete length is reached.
            if (allowedLengths.length && !allowedLengths.includes(digits.length)) return;

            debounceId = window.setTimeout(() => validateOnServer(showPopup), DEBOUNCE_MS);
        }

        options.forEach(option => {
            option.addEventListener("click", event => {
                event.preventDefault();
                event.stopPropagation();
                applyCountry(option, true);
            });
        });

        applyCountry(activeCountry, false);
        toggle.addEventListener("click", event => {
            event.preventDefault();
            event.stopPropagation();
            if (menu.style.display === "block") {
                closeMenu();
                return;
            }
            menu.style.display = "block";
            toggle.setAttribute("aria-expanded", "true");
            search.value = "";
            filterCountries("");
            search.focus();
        });
        search.addEventListener("input", () => filterCountries(search.value));
        phoneInput.addEventListener("beforeinput", event => {
            if (!event.inputType || !event.inputType.startsWith("insert")) return;
            const currentDigits = phoneInput.value.replace(/\D/g, "");
            const insertedText = event.data || (event.dataTransfer && event.dataTransfer.getData("text")) || "";
            const incomingDigits = insertedText.replace(/\D/g, "");
            const selectedDigits = phoneInput.value.slice(
                phoneInput.selectionStart || 0,
                phoneInput.selectionEnd || 0
            ).replace(/\D/g, "").length;
            const maxLength = Number(activeCountry && activeCountry.dataset.maxLength || 15);
            if (currentDigits.length - selectedDigits + incomingDigits.length > maxLength) {
                event.preventDefault();
                phoneInput.setCustomValidity(activeCountry.dataset.ruleMessage ||
                    "This mobile number exceeds the allowed length for the selected country.");
                if (document.activeElement === phoneInput) phoneInput.reportValidity();
            }
        });

        phoneInput.addEventListener("input", () => {
            const maxLength = Number(activeCountry && activeCountry.dataset.maxLength || 15);
            phoneInput.value = phoneInput.value.replace(/[^0-9]/g, "").slice(0, maxLength);
            scheduleValidation(true);
        });
        phoneInput.addEventListener("change", () => scheduleValidation(true));
        phoneInput.addEventListener("blur", () => {
            window.clearTimeout(debounceId);
            validateOnServer(false);
        });
        document.addEventListener("click", event => {
            if (!root.contains(event.target)) closeMenu();
        });
        document.addEventListener("keydown", event => {
            if (event.key === "Escape") closeMenu();
        });
    }

    function init() {
        document.querySelectorAll("[data-phone-field]").forEach(initPhoneField);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
