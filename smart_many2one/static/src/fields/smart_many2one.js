/** @odoo-module **/

import { useState } from "@odoo/owl";
import { Domain } from "@web/core/domain";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useRecordObserver } from "@web/model/relational_model/utils";
import { computeM2OProps } from "@web/views/fields/many2one/many2one";
import {
    buildM2OFieldDescription,
    Many2OneField,
} from "@web/views/fields/many2one/many2one_field";


export class SmartMany2OneField extends Many2OneField {
    static template = "smart_many2one.SmartMany2OneField";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.smart = useState({
            dynamicDomain: [],
            ready: false,
            revision: 0,
            warning: false,
        });
        this.smartRequest = 0;
        this.smartSignature = null;

        useRecordObserver(async (record) => {
            const config = record.fields[this.props.name];
            const dependencyValues = {};
            for (const dependency of config.domain_depends || []) {
                if (dependency in record.data) {
                    // Subscribe to the dependency and send its server-shaped
                    // eval-context value, not a frontend record object.
                    void record.data[dependency];
                    dependencyValues[dependency] = record.evalContext[dependency] ?? false;
                }
            }
            const selected = record.data[this.props.name];
            const candidateId = selected?.id || false;
            const signature = JSON.stringify([dependencyValues, candidateId]);
            if (signature === this.smartSignature) {
                return;
            }
            this.smartSignature = signature;
            await this.refreshSmartDomain(record, dependencyValues, candidateId);
        });
    }

    get smartConfig() {
        return this.props.record.fields[this.props.name];
    }

    get smartWarningMessage() {
        const string = this.props.string || this.smartConfig.string || this.props.name;
        return _t(
            "The selected %s no longer matches the current selection criteria.",
            string
        );
    }

    get m2oProps() {
        const props = computeM2OProps(this.props);
        const standardDomain = props.domain;
        return {
            ...props,
            domain: () => {
                const domain = standardDomain();
                if (!this.smart.ready) {
                    return domain;
                }
                return Domain.and([domain, this.smart.dynamicDomain]).toList();
            },
            // Odoo 19 memoizes empty autocomplete searches. Dynamic fields
            // must re-evaluate those searches after dependencies change.
            preventMemoization: true,
        };
    }

    async refreshSmartDomain(record, dependencyValues, candidateId) {
        const request = ++this.smartRequest;
        try {
            const result = await this.orm.call(
                record.resModel,
                "get_smart_many2one_domain",
                [this.props.name],
                {
                    record_values: dependencyValues,
                    record_id: record.resId || false,
                    candidate_id: candidateId || false,
                    context: record.context,
                }
            );
            if (request !== this.smartRequest) {
                return;
            }

            this.smart.dynamicDomain = result.domain || [];
            this.smart.ready = true;
            this.smart.warning = false;

            const currentId = record.data[this.props.name]?.id || false;
            if (candidateId && result.allowed === false && currentId === candidateId) {
                if (this.smartConfig.invalid_value === "clear") {
                    this.smartSignature = JSON.stringify([dependencyValues, false]);
                    await record.update({ [this.props.name]: false });
                } else if (this.smartConfig.invalid_value === "warn") {
                    this.smart.warning = true;
                }
            }

            // Remount native Many2One after policy handling to invalidate
            // results and display text without replacing its implementation.
            this.smart.revision += 1;
        } catch (error) {
            if (request !== this.smartRequest) {
                return;
            }
            this.smartSignature = null;
            this.notification.add(_t("The Smart Many2one domain could not be refreshed."), {
                type: "warning",
            });
            throw error;
        }
    }
}

export const smartMany2OneField = {
    ...buildM2OFieldDescription(SmartMany2OneField),
    displayName: _t("Smart Many2one"),
    supportedTypes: ["many2one"],
};

registry.category("fields").add("smart_many2one", smartMany2OneField);
