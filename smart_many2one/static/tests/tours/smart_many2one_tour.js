/** @odoo-module **/

import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_service/tour_utils";


registry.category("web_tour.tours").add("smart_many2one_form_tour", {
    url: "/web",
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open the Smart Fields application",
            trigger: '.o_app[data-menu-xmlid="smart_many2one.menu_smart_fields_root"]',
            run: "click",
        },
        {
            content: "Create a real Smart Many2one demo record",
            trigger: ".o_list_button_add",
            run: "click",
        },
        {
            content: "Set the first dependency value",
            trigger: ".o_field_widget[name='department_id'] input",
            run: "text Tour Department A",
        },
        {
            content: "Choose the first department",
            trigger: ".o-autocomplete--dropdown-item:contains('Tour Department A')",
            run: "click",
        },
        {
            content: "Wait for the dependency-driven domain refresh",
            trigger:
                ".o_field_widget[name='employee_id'] .o_field_many2one_selection[data-smart-domain-revision='2']",
        },
        {
            content: "Search through the real Smart Many2one widget",
            trigger: ".o_field_widget[name='employee_id'] input",
            run: "text Tour Employee",
        },
        {
            content: "The first dynamic domain exposes Employee A",
            trigger: ".o-autocomplete--dropdown-item:contains('Tour Employee A')",
            run: "click",
        },
        {
            content: "The selected employee is displayed",
            trigger: ".o_field_widget[name='employee_id'] input:propValue('Tour Employee A')",
        },
        {
            content: "Change the declared dependency",
            trigger: ".o_field_widget[name='department_id'] input",
            run: "text Tour Department B",
        },
        {
            content: "Choose the second department",
            trigger: ".o-autocomplete--dropdown-item:contains('Tour Department B')",
            run: "click",
        },
        {
            content: "The clear policy removes the stale Employee A value",
            trigger: ".o_field_widget[name='employee_id'] input:propValue('')",
            run: "text Tour Employee",
        },
        {
            content: "The refreshed domain exposes Employee B only",
            trigger: ".o-autocomplete--dropdown-item:contains('Tour Employee B')",
            run() {
                const menu = this.$anchor[0].closest(".o-autocomplete--dropdown-menu");
                if (menu.textContent.includes("Tour Employee A")) {
                    throw new Error("The stale Employee A result was not invalidated");
                }
                this.$anchor[0].click();
            },
        },
        {
            content: "Save through the normal form controller",
            trigger: ".o_form_button_save",
            run: "click",
        },
        {
            content: "The valid Smart Many2one was saved",
            trigger: ".o_pager_counter:contains('1 / 1')",
        },
    ],
});
