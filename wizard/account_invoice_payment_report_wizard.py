import base64
import io
import xlsxwriter

from odoo import _, fields, models
from odoo.exceptions import UserError


class AccountInvoicePaymentReportWizard(models.TransientModel):
    _name = "account.invoice.payment.report.wizard"
    _description = "Asistente de Reporte de Pagos en Facturas"

    date_start = fields.Date(
        string="Fecha de Inicio", default=fields.Date.context_today
    )
    date_end = fields.Date(string="Fecha de Fin", default=fields.Date.context_today)

    invoice_payment_method_ids = fields.Many2many(
        "catalogo.forma.pago", string="Forma de pago"
    )
    generated_xlsx_file = fields.Binary(string="Reporte XLSX Generado")

    def action_generate_xlsx_report(self):
        return self._generate_invoice_report()

    def _get_base_domain(self):
        domain = [
            ("state", "=", "posted"),
            (
                "move_type",
                "in",
                ("out_invoice", "out_refund", "in_invoice", "in_refund"),
            ),
        ]
        if self.date_start:
            domain += [("invoice_date", ">=", self.date_start)]
        if self.date_end:
            domain += [("invoice_date", "<=", self.date_end)]
        if self.invoice_payment_method_ids:
            domain += [("forma_pago_id", "in", self.invoice_payment_method_ids.ids)]
        return domain

    def _generate_invoice_report(self):
        domain = self._get_base_domain()
        invoices = (
            self.env["account.move"]
            .sudo()
            .search(domain, order="invoice_date DESC, name DESC")
        )

        if not invoices:
            raise UserError(
                _("No se encontraron facturas para el rango de fechas especificado.")
            )

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet("Facturas")

        bold = workbook.add_format({"bold": True})
        date_format = workbook.add_format({"num_format": "dd-mm-yyyy"})

        headers = [
            "Factura",
            "Tipo",
            "Cliente / Proveedor",
            "Fecha Factura",
            "Fecha Vencimiento",
            "Moneda",
            "Total",
            "Saldo Pendiente",
            "Estado de Pago",
            "Forma de pago CFDI",
            "Método de pago CFDI",
            "Origen",
        ]
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, bold)

        row = 1
        for inv in invoices:
            invoice_type = dict(inv._fields["move_type"].selection).get(
                inv.move_type, inv.move_type
            )

            worksheet.write(row, 0, inv.name)
            worksheet.write(row, 1, invoice_type)
            worksheet.write(row, 2, inv.partner_id.name if inv.partner_id else "")
            worksheet.write(row, 3, inv.invoice_date or "", date_format)
            worksheet.write(row, 4, inv.invoice_date_due or "", date_format)
            worksheet.write(row, 5, inv.currency_id.name if inv.currency_id else "")
            worksheet.write(row, 6, inv.amount_total)
            worksheet.write(row, 7, inv.amount_residual)
            worksheet.write(
                row,
                8,
                dict(inv._fields["payment_state"].selection).get(
                    inv.payment_state, inv.payment_state
                ),
            )
            worksheet.write(
                row, 9, inv.forma_pago_id.description if inv.forma_pago_id else ""
            )
            worksheet.write(
                row,
                10,
                (
                    dict(inv._fields["methodo_pago"].selection).get(
                        inv.methodo_pago, inv.methodo_pago
                    )
                    if inv.methodo_pago
                    else ""
                ),
            )
            worksheet.write(row, 11, inv.invoice_origin or "")
            row += 1

        if row == 1:
            raise UserError(
                _(
                    "No se encontraron registros de pago para el rango de fechas especificado."
                )
            )

        workbook.close()
        output.seek(0)

        self.generated_xlsx_file = base64.b64encode(output.getvalue())

        return {
            "type": "ir.actions.act_url",
            "target": "new",
            "url": "/web/content?model=account.invoice.payment.report.wizard"
            "&field=generated_xlsx_file"
            "&download=true"
            "&filename={filename}"
            "&id={record_id}".format(
                filename=f'Reporte de Facturas {fields.Date.today().strftime("%d-%b-%Y")}.xlsx',
                record_id=self.id,
            ),
        }
