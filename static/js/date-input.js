/**
 * FloodSense MY — date input enhancements
 * - Ensures every input[type=date] gets a bold solid calendar icon
 * - Icon is overlaid inside the field (does not change input box height)
 * - Click opens the native date picker via showPicker() when available
 */
(function initFloodSenseDateInputs() {
    const ICON_HTML = '<i class="bi bi-calendar3-fill" aria-hidden="true"></i>';

    function openDatePicker(input) {
        if (!input || input.disabled || input.readOnly) return;
        try {
            if (typeof input.showPicker === "function") {
                input.showPicker();
                return;
            }
        } catch (_) {
            /* showPicker can throw if not user-activated or unsupported */
        }
        input.focus();
        input.click();
    }

    function ensureDateField(input) {
        if (!(input instanceof HTMLInputElement) || input.type !== "date") return;

        const existing = input.closest(".fs-date-field");
        if (existing) {
            input.classList.add("fs-date-input");
            if (!existing.querySelector("[data-date-trigger]")) {
                existing.appendChild(makeTriggerButton());
            }
            return;
        }

        const wrapper = document.createElement("div");
        wrapper.className = "fs-date-field";
        input.parentNode.insertBefore(wrapper, input);
        wrapper.appendChild(input);

        input.classList.add("fs-date-input");
        if (!input.classList.contains("fs-input") && !input.classList.contains("form-control")) {
            input.classList.add("fs-input");
        }

        wrapper.appendChild(makeTriggerButton());
    }

    function makeTriggerButton() {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "fs-date-icon-btn";
        btn.setAttribute("aria-label", "Open calendar");
        btn.setAttribute("title", "Open calendar");
        btn.setAttribute("data-date-trigger", "");
        btn.tabIndex = -1;
        btn.innerHTML = ICON_HTML;
        return btn;
    }

    function wireTriggers(root) {
        (root || document).querySelectorAll(".fs-date-field [data-date-trigger]").forEach((btn) => {
            if (btn.dataset.dateWired === "1") return;
            btn.dataset.dateWired = "1";
            btn.addEventListener("click", (event) => {
                event.preventDefault();
                event.stopPropagation();
                const field = btn.closest(".fs-date-field");
                const input = field && field.querySelector('input[type="date"]');
                openDatePicker(input);
            });
        });
    }

    function enhanceAll(root) {
        const scope = root || document;
        scope.querySelectorAll('input[type="date"]').forEach(ensureDateField);
        wireTriggers(scope);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => enhanceAll());
    } else {
        enhanceAll();
    }

    window.FloodSenseDateInput = { enhance: enhanceAll, open: openDatePicker };
})();
