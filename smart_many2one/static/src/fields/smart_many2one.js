/** @odoo-module **/

import { Domain } from "@web/core/domain";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import {
    Many2OneField,
    many2OneField,
} from "@web/views/fields/many2one/many2one_field";
import { useRecordObserver } from "@web/model/relational_model/utils";

import { useState } from "@odoo/owl";


export class SmartMany2OneField extends Many2OneField {
    static template = "smart_many2one.SmartMany2OneField";

    setup() {
        super.setup();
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
                // Read record.data so the observer is subscribed to the field,
                // while sending the already server-shaped eval-context value.
                if (dependency in record.data) {
                    void record.data[dependency];
                    dependencyValues[dependency] = record.evalContext[dependency] ?? false;
                }
            }
            const selected = record.data[this.props.name];
            const candidateId = selected ? selected[0] : false;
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
        return _t(
            "The selected %s no longer matches the current selection criteria.",
            this.string
        );
    }

    getDomain() {
        const standardDomain = super.getDomain();
        if (!this.smart.ready) {
            return standardDomain;
        }
        return Domain.and([standardDomain, this.smart.dynamicDomain]).toList();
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

            if (candidateId && result.allowed === false && this.resId === candidateId) {
                if (this.smartConfig.invalid_value === "clear") {
                    this.smartSignature = JSON.stringify([dependencyValues, false]);
                    await this.updateRecord(false);
                } else if (this.smartConfig.invalid_value === "warn") {
                    this.smart.warning = true;
                }
            }

            // Remount autocomplete after policy handling.  A real form update
            // can await onchange; remounting before it resolves would preserve
            // the stale display name even though record.data was cleared.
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
    ...many2OneField,
    component: SmartMany2OneField,
    displayName: _t("Smart Many2one"),
    supportedTypes: ["many2one"],
};

registry.category("fields").add("smart_many2one", smartMany2OneField);
