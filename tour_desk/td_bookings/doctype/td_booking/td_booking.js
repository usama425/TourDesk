frappe.ui.form.on("TD Booking", {
	setup(frm) {
		frm.set_query("departure", () => ({ filters: { status: ["in", ["Open", "Guaranteed"]] } }));
		frm.set_query("promo_code", () => ({ filters: { is_active: 1 } }));
	},
	onload(frm) {
		if (frm.is_new() && !frm.doc.sales_person) frm.set_value("sales_person", frappe.session.user);
	},
	refresh(frm) {
		if (frm.is_new()) return;
		const s = frm.doc.status;
		if (s === "Quotation") frm.add_custom_button(__("Hold Seats"), () => frm.call("hold").then(() => frm.reload_doc()));
		if (["Quotation", "On Hold"].includes(s)) frm.add_custom_button(__("Confirm"), () => frm.call("confirm").then(() => frm.reload_doc())).addClass("btn-primary");
		if (["On Hold", "Confirmed", "Fully Paid"].includes(s) && frm.doc.outstanding) {
			frm.add_custom_button(__("Payment"), () =>
				frappe.new_doc("TD Payment", { booking: frm.doc.name, amount: frm.doc.paid_amount ? frm.doc.outstanding : frm.doc.deposit_amount, payment_type: frm.doc.paid_amount ? "Balance" : "Deposit", currency: frm.doc.currency })
			, __("Create"));
		}
		if (s === "Cancelled" && frm.doc.refund_due) {
			frm.add_custom_button(__("Refund"), () => frappe.new_doc("TD Payment", { booking: frm.doc.name, amount: frm.doc.refund_due, payment_type: "Refund", currency: frm.doc.currency }), __("Create"));
		}
		if (!["Cancelled", "Travelled"].includes(s)) {
			frm.add_custom_button(__("Cancel Booking"), () =>
				frm.call("preview_cancellation").then((r) => {
					const p = r.message;
					const m = (x) => tour_desk.money(x, frm.doc.currency);
					frappe.prompt(
						[
							{ fieldtype: "HTML", options: `<p>${__("{0} days before departure under policy {1}: charge {2}% = {3}. Paid {4}; refund {5}; still owed {6}.", [p.days_before, tour_desk.e(p.policy || "-"), p.charge_pct, m(p.charge), m(frm.doc.paid_amount), m(p.refund), m(p.still_owed)])}</p>` },
							{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
							{ fieldname: "waive", fieldtype: "Check", label: __("Waive the charge (managers)") },
						],
						(v) => frm.call("cancel_booking", v).then(() => frm.reload_doc()),
						__("Cancel Booking"),
						__("Cancel Booking")
					);
				})
			, __("Actions"));
			if (frm.doc.email) frm.add_custom_button(__("Email Trip Link"), () => frm.call("send_trip_link"), __("Actions"));
		}
		frm.add_custom_button(__("Confirmation"), () => frappe.utils.print("TD Booking", frm.doc.name, "TD Booking Confirmation"), __("View"));
		frm.add_custom_button(__("Payments"), () => frappe.set_route("List", "TD Payment", { booking: frm.doc.name }), __("View"));
		if (frm.doc.hold_until && s === "On Hold") frm.dashboard.set_headline_alert(__("Seats held until {0}", [frappe.datetime.str_to_user(frm.doc.hold_until)]));
		if (frm.doc.payment_state === "Overdue") frm.dashboard.set_headline_alert(`${tour_desk.pill("Overdue")} ${__("Balance of {0} was due on {1}", [tour_desk.money(frm.doc.outstanding, frm.doc.currency), frappe.datetime.str_to_user(frm.doc.balance_due)])}`);
	},
});

frappe.ui.form.on("TD Booking Traveller", {
	traveller(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.traveller) return;
		frappe.db.get_value("TD Traveller", row.traveller, ["full_name", "date_of_birth", "passport_number", "passport_expiry"]).then(({ message }) => {
			if (!message) return;
			Object.entries(message).forEach(([k, v]) => v && frappe.model.set_value(cdt, cdn, k, v));
		});
	},
});
