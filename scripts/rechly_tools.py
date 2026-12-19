"""Rechly MCP tool definitions in OpenAI function format, compact for small local models.

Same tool names and parameters as rechly_web src/lib/mcp/server.ts, with short German
descriptions so the tool block costs ~half the tokens. Pass this list as `tools` when
running the local model; the server-side MCP descriptions stay the source of truth.
"""


def _tool(name, description, properties=None, required=None):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": required or [],
            },
        },
    }


ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "description": {"type": "string"},
        "quantity": {"type": "number"},
        "price": {"type": "number", "description": "netto pro Einheit"},
        "tax_rate_percent": {"type": "number"},
        "unit_of_measure": {"type": "string"},
        "discount_percent": {"type": "number"},
        "product_id": {"type": "string"},
    },
    "required": ["description", "quantity", "price", "tax_rate_percent"],
}

RECHLY_TOOLS = [
    _tool("whoami", "Zeigt das verbundene Rechly-Konto."),
    _tool("list_invoices", "Listet Rechnungen, neueste zuerst. Optional nach Status filtern.",
          {"status": {"type": "string", "enum": ["draft", "sent", "paid", "cancelled"]},
           "limit": {"type": "integer", "minimum": 1, "maximum": 100}}),
    _tool("get_invoice", "Eine Rechnung mit Positionen (id aus list_invoices).",
          {"invoice_id": {"type": "string"}}, ["invoice_id"]),
    _tool("list_clients", "Listet Kunden, optional Namenssuche.",
          {"search": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 100}}),
    _tool("list_products", "Listet Produkte und Leistungen mit Preisen.",
          {"limit": {"type": "integer", "minimum": 1, "maximum": 100}}),
    _tool("list_offers", "Listet Angebote, neueste zuerst.",
          {"limit": {"type": "integer", "minimum": 1, "maximum": 100}}),
    _tool("list_expenses", "Listet Ausgaben, neueste zuerst.",
          {"limit": {"type": "integer", "minimum": 1, "maximum": 100}}),
    _tool("get_stats", "Anzahl Rechnungen je Status sowie bezahlte und offene Bruttobeträge."),
    _tool("get_invoice_pdf", "Erzeugt das ZUGFeRD-PDF einer Rechnung, Link 15 Minuten gültig.",
          {"invoice_id": {"type": "string"}}, ["invoice_id"]),
    _tool("create_client", "Legt einen Kunden an. Pflicht: name, address_line1 (Straße + Nr.), postal_code, city.",
          {"name": {"type": "string"}, "address_line1": {"type": "string"}, "postal_code": {"type": "string"},
           "city": {"type": "string"}, "contact_person": {"type": "string"}, "address_line2": {"type": "string"},
           "country": {"type": "string"}, "email": {"type": "string"}, "phone": {"type": "string"},
           "vat_id": {"type": "string"}},
          ["name", "address_line1", "postal_code", "city"]),
    _tool("create_product", "Legt ein Produkt an: Nettopreis und USt-Satz in Prozent.",
          {"name": {"type": "string"}, "price": {"type": "number"}, "tax_rate_percent": {"type": "number"},
           "description": {"type": "string"}, "unit_of_measure": {"type": "string"}},
          ["name", "price", "tax_rate_percent"]),
    _tool("create_invoice", "Legt einen Rechnungsentwurf an. client_id über list_clients finden. Preise netto pro Einheit.",
          {"client_id": {"type": "string"}, "items": {"type": "array", "items": ITEM_SCHEMA},
           "issue_date": {"type": "string"}, "due_date": {"type": "string"},
           "notes": {"type": "string"}, "payment_terms": {"type": "string"}},
          ["client_id", "items"]),
    _tool("set_invoice_status", "Ändert den Status. Erst ohne confirm aufrufen (Vorschau), Nummer und Betrag zeigen, erst nach ausdrücklichem Ja mit confirm=true.",
          {"invoice_id": {"type": "string"}, "status": {"type": "string", "enum": ["sent", "paid", "cancelled"]},
           "confirm": {"type": "boolean"}},
          ["invoice_id", "status"]),
    _tool("create_expense", "Erfasst eine Ausgabe mit Bruttobetrag; USt-Satz Standard 19.",
          {"vendor_name": {"type": "string"}, "amount_gross": {"type": "number"}, "date": {"type": "string"},
           "description": {"type": "string"}, "vat_rate_percent": {"type": "number"}, "category": {"type": "string"}},
          ["vendor_name", "amount_gross"]),
]
