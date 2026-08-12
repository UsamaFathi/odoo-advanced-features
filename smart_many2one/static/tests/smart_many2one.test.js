import { describe, expect, test } from "@odoo/hoot";
import { press } from "@odoo/hoot-dom";
import { animationFrame, runAllTimers } from "@odoo/hoot-mock";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import {
    clickFieldDropdown,
    clickFieldDropdownItem,
    contains,
    defineModels,
    fields,
    models,
    mountView,
    onRpc,
    selectFieldDropdownItem,
} from "@web/../tests/web_test_helpers";

import "@smart_many2one/fields/smart_many2one";


describe.current.tags("desktop");

class SmartDepartment extends models.Model {
    _name = "smart.department";
    name = fields.Char();

    _records = [
        { id: 1, name: "Department A" },
        { id: 2, name: "Department B" },
    ];
}

class SmartEmployee extends models.Model {
    _name = "smart.employee";
    name = fields.Char();
    department_id = fields.Many2one({ relation: "smart.department" });

    _records = [
        { id: 10, name: "Employee A", department_id: 1 },
        { id: 20, name: "Employee B", department_id: 2 },
    ];

    _views = {
        form: '<form><field name="name"/><field name="department_id"/></form>',
        list: '<list><field name="name"/><field name="department_id"/></list>',
        search: '<search><field name="name"/></search>',
    };
}

class SmartDemo extends models.Model {
    _name = "smart.demo";
    name = fields.Char();
    department_id = fields.Many2one({ relation: "smart.department" });
    employee_id = fields.Many2one({
        relation: "smart.employee",
        smart_many2one: true,
        dynamic_domain: true,
        domain_depends: ["department_id"],
        invalid_value: "clear",
        enforce_domain: true,
    });
    warning_employee_id = fields.Many2one({
        relation: "smart.employee",
        smart_many2one: true,
        dynamic_domain: true,
        domain_depends: ["department_id"],
        invalid_value: "warn",
        enforce_domain: false,
    });
    kept_employee_id = fields.Many2one({
        relation: "smart.employee",
        smart_many2one: true,
        dynamic_domain: true,
        domain_depends: ["department_id"],
        invalid_value: "keep",
        enforce_domain: false,
    });

    _records = [
        {
            id: 1,
            name: "Smart demo",
            department_id: 1,
            employee_id: 10,
            warning_employee_id: 10,
            kept_employee_id: 10,
        },
    ];
}

defineMailModels();
defineModels([SmartDepartment, SmartEmployee, SmartDemo]);

function installSmartDomainRpc(counter) {
    onRpc("smart.demo", "get_smart_many2one_domain", ({ kwargs }) => {
        counter.count += 1;
        const departmentId = Number(kwargs.record_values.department_id) || false;
        const candidateId = Number(kwargs.candidate_id) || false;
        const employeeDepartments = { 10: 1, 20: 2 };
        return {
            domain: departmentId ? [["department_id", "=", departmentId]] : [],
            effective_domain: departmentId ? [["department_id", "=", departmentId]] : [],
            allowed:
                !candidateId ||
                !departmentId ||
                employeeDepartments[candidateId] === departmentId,
        };
    });
}

test("renders with stock Odoo 19 autocomplete and refreshes only on record changes", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);
    const searchDomains = [];
    onRpc("smart.employee", "web_name_search", ({ kwargs }) => {
        searchDomains.push(kwargs.domain);
    });

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one" options="{'no_create': True}"/>
            </form>`,
    });

    expect(".o_field_widget[name='employee_id'] input").toHaveValue("Employee A");
    expect(counter.count).toBe(1);

    await clickFieldDropdown("employee_id");
    await runAllTimers();
    expect(searchDomains.at(-1)).toEqual([["department_id", "=", 1]]);

    await contains(".o_field_widget[name='employee_id'] input").edit("Emp", {
        confirm: false,
    });
    await runAllTimers();
    expect(counter.count).toBe(1, {
        message: "typing uses web_name_search and does not refresh the smart domain",
    });
});

test("dependency change invalidates results and clear policy clears the value", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one" options="{'no_create': True}"/>
            </form>`,
    });
    await selectFieldDropdownItem("department_id", "Department B");
    await animationFrame();

    expect(".o_field_widget[name='employee_id'] input").toHaveValue("");
    expect(counter.count).toBe(2);

    await clickFieldDropdown("employee_id");
    await runAllTimers();
    expect(
        ".o_field_widget[name='employee_id'] .o-autocomplete--dropdown-item:contains('Employee B')"
    ).toHaveCount(1);
    expect(
        ".o_field_widget[name='employee_id'] .o-autocomplete--dropdown-item:contains('Employee A')"
    ).toHaveCount(0);
});

test("warn and keep preserve values, with a warning only for warn", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="warning_employee_id" widget="smart_many2one"/>
                <field name="kept_employee_id" widget="smart_many2one"/>
            </form>`,
    });
    await selectFieldDropdownItem("department_id", "Department B");
    await animationFrame();

    expect(".o_field_widget[name='warning_employee_id'] input").toHaveValue("Employee A");
    expect(".o_field_widget[name='warning_employee_id'] .o_smart_many2one_warning").toHaveCount(1);
    expect(".o_field_widget[name='kept_employee_id'] input").toHaveValue("Employee A");
    expect(".o_field_widget[name='kept_employee_id'] .o_smart_many2one_warning").toHaveCount(0);
});

test("keyboard accessibility and search-more remain available", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one"/>
            </form>`,
    });
    expect(".o_field_widget[name='employee_id'] input").toHaveAttribute("role", "combobox");
    await clickFieldDropdown("employee_id");
    await runAllTimers();
    expect(".o_m2o_dropdown_option_search_more").toHaveCount(1);
});

test("search-more dialog remains functional", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one"/>
            </form>`,
    });

    await selectFieldDropdownItem("employee_id", "Search more...");
    expect(".modal .o_data_row").toHaveCount(1);
    expect(counter.count).toBe(1);
});

test("create-edit dialog remains functional", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one"/>
            </form>`,
    });

    await contains(".o_field_widget[name='employee_id'] input").edit("New Employee", {
        confirm: false,
    });
    await runAllTimers();
    await clickFieldDropdownItem("employee_id", "Create and edit...");
    expect(".modal .o_form_view").toHaveCount(1);
    expect(".modal .o_field_widget[name='name'] input").toHaveValue("New Employee");
    expect(counter.count).toBe(1);
});

test("standard quick-create path remains functional", async () => {
    const counter = { count: 0 };
    installSmartDomainRpc(counter);
    onRpc("smart.employee", "name_create", ({ args }) => {
        expect.step(`name_create:${args[0]}`);
    });

    await mountView({
        type: "form",
        resModel: "smart.demo",
        resId: 1,
        arch: `
            <form>
                <field name="department_id"/>
                <field name="employee_id" widget="smart_many2one"/>
            </form>`,
    });

    await contains(".o_field_widget[name='employee_id'] input").edit("Quick Employee", {
        confirm: false,
    });
    await runAllTimers();
    await press("tab");
    expect.verifySteps(["name_create:Quick Employee"]);
});
