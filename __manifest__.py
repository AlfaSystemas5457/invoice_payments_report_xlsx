{
    "name": "Reporte de Pagos Facturas (XLSX)",
    "version": "19.0.1.0",
    "description": "Genere un reporte XLSX para los métodos de pago en facturas (account.move).",
    "summary": "Reporte de Métodos de Pago en Facturas | Exportación XLSX",
    "category": "Invoicing",
    "license": "OPL-1",
    "author": "DGV",
    "depends": ["account", "cdfi_invoice"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/account_invoice_payment_report_wizard.xml",
    ],
    "installable": True,
}
