import os
import json
from pathlib import Path
from datetime import datetime

import pymupdf


def pdf_to_text(file_path: str | Path) -> str:
    """Read a PDF file and return its text."""
    with pymupdf.Document(file_path) as pdf:
        return "\n".join(page.get_text() for page in pdf)


def text_blocks(text: str, labels: set[str]) -> dict[str, list[str]]:
    """Chunks a text into blocks by seperated by label"""
    blocks: dict[str, list[str]] = {
        "no label": []
    }
    current = None
    for line in text.splitlines():
        if line in labels:
            current = line
            blocks[line] = []
        else:
            label = next((l for l in labels if line.startswith(l)), None)
            if label and label not in blocks.keys():
                blocks[label] = [line]
            else:
                if current:
                    blocks[current].append(line)
                else:
                    blocks["no label"].append(line)
    return blocks


def normalize_german_number(s: str) -> str:
    """Example: 2.111,00 -> 2111.00"""
    return s.replace(".", "").replace(",", ".")


def parse_trade(text: str, labels: set[str]) -> dict[str, str]:
    """Parsing the text from the trade pdf into a dictionary"""
    b = text_blocks(text, labels)
    category = "trade"
    now = datetime.now().isoformat()
    iban = b["Abrechnungs-IBAN"][0].replace(" ", "")
    order_number = b["Ordernummer"][0]
    isin, wkn = b["ISIN (WKN)"][0].rstrip(")").split(" (")
    capital_gain, capital_gain_currency = b["Veräußerungsgewinn nach Differenzmethode"][0].split(" ") if "Veräußerungsgewinn nach Differenzmethode" in b else ("0,00", "EUR") # do not change to "0.00"
    loss, loss_currency = b["Veräußerungsverlust nach Differenzmethode"][0].split(" ") if "Veräußerungsverlust nach Differenzmethode" in b else ("0,00", "EUR") # do not change to "0.00"

    return {
        "category": category,
        "owner": b["Depotinhaber:"][0],
        "iban": iban,
        "order_type": b["Wertpapierabrechnung"][0],
        "order_number": order_number,
        "isin": isin,
        "wkn": wkn,
        "asset_name": " ".join(b["Wertpapierbezeichnung"]),
        "exchange": b["Handelsplatz"][0],
        "executed_at": datetime.strptime(b["Ausführungstag / -zeit"][0], "%d.%m.%Y um %H:%M:%S Uhr").isoformat(),
        "quantity": normalize_german_number(b["Nominale"][1]),
        "price": normalize_german_number(b["Kurs"][1]),
        "currency": b["Kurs"][0],
        "market_value": normalize_german_number(b["Kurswert"][1]),
        "capital_gains_tax": normalize_german_number(b["Kapitalertragsteuer 25,00 %"][1]) if "Kapitalertragsteuer 25,00 %" in b else "0.00",
        "solidarity_surcharge_tax": normalize_german_number(b["Solidaritätszuschlag 5,50 %"][1]) if "Solidaritätszuschlag 5,50 %" in b else "0.00",
        "commission": normalize_german_number(b["Provision"][1]) if "Provision" in b else "0.00",
        "trading_platform_fee": normalize_german_number(b["Handelsplatzgebühr"][1]) if "Handelsplatzgebühr" in b else "0.00",
        "brokerage_fee": normalize_german_number(b["Courtage"][1]) if "Courtage" in b else "0.00",
        "capital_gain": normalize_german_number(capital_gain),
        "capital_gain_currency": capital_gain_currency,
        "loss": normalize_german_number(loss),
        "loss_currency": loss_currency,
        "_create_at": now,
        "_file_name": f"{category}_{iban}_{isin}_{order_number}.json",
    }

def parse_dividend(text: str, labels: set[str]) -> dict[str, str]:
    """Parsing the text from the dividend pdf into a dictionary"""
    b = text_blocks(text, labels)
    category = "dividend"
    iban = b["Abrechnungs-IBAN"][0].replace(" ", "")
    record_date = b["Ex-Tag"][0]
    now = datetime.now().isoformat()
    isin, wkn = b["ISIN (WKN)"][0].rstrip(")").split(" (")
    dividend_rate, currency = b["Zins-/Dividendensatz"][0].split(" ")

    return {
        "category": category,
        "owner": b["Depotinhaber:"][0],
        "iban": b["Abrechnungs-IBAN"][0].replace(" ", ""),
        "isin": isin,
        "wkn": wkn,
        "asset_name": " ".join(b["Wertpapierbezeichnung"]),
        "quantity": b["Nominale"][0],
        "dividend_rate": dividend_rate,
        "dividend_rate_currency": currency,
        "gross_dividend": b["Brutto"][1],
        "gross_dividend_currency": b["Brutto"][0],
        "withholding tax": b["QuSt"][0] if "QuSt" in b else "0,00",
        "sum_before_exchange":  b["Zwischensumme"][1] if "Zwischensumme" in b else b["Brutto"][1],
        "before_exchange_currency":  b["Zwischensumme"][0] if "Zwischensumme" in b else b["Brutto"][0],
        "exchange_rate":b["Umg. z. Dev.-Kurs"][0] if "Umg. z. Dev.-Kurs" in b else "1",
        "capital_gains_tax": b["Kapitalertragsteuer 25,00%"][1] if "Kapitalertragsteuer 25,00%" in b else "0,00",
        "solidarity_surcharge_tax": b["Solidaritätszuschlag 5,50%"][1] if "Solidaritätszuschlag 5,50%" in b else "0,00",
        "net_dividend": b["Gesamtbetrag zu Ihren Gunsten"][1],
        "net_dividend_currency": b["Gesamtbetrag zu Ihren Gunsten"][0],
        "record_date": record_date,
        "payment_date": b["Zahltag"][0],
        "valuta": b["Valuta"][0],
        "_create_at": now,
        "_file_name": f"{category}_{iban}_{isin}_{record_date.replace(".", "-")}.json",
    }

def export_json(data: dict[str, str], folder: str | Path) -> None:
    """export as a json file"""
    folder_path = Path(folder)
    folder_path.mkdir(parents=True, exist_ok=True)

    file =  Path(folder) / data["_file_name"]

    n = 2
    while file.exists() and data["category"] == "dividend":
        file = Path(folder) / f"{data["_file_name"][:-5]}_{n}.json"
        n += 1

    file.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

def pipeline_trade() -> None:
    """Parse all trade PDFs from a folder and export them as JSON."""
    DOCUMENT_PATH = "/home/xl/projects/unofinlab/data/trade/document/"
    EXPORT_PATH = "/home/xl/projects/unofinlab/data/trade/json/"
    LABELS = {
        "Wertpapierabrechnung", "Ordernummer", "ISIN (WKN)", "Nominale", "Kurs", "Handelsplatz",
        "Ausführungstag / -zeit", "Kurswert", "Provision", "Abrechnungs-IBAN", "Wertpapierbezeichnung",
        "Endbetrag zu Ihren Lasten", "Valuta", "Depotinhaber:", "Kapitalertragsteuer 25,00 %",
        "Solidaritätszuschlag 5,50 %", "Direkt-Depot Nr.:", "Handelsplatzgebühr", "Courtage",
        "Datum:", "Seite:", "Veräußerungsgewinn nach Differenzmethode", "Veräußerungsverlust nach Differenzmethode"
    }

    files = os.listdir(DOCUMENT_PATH)
    for file_name in files:
        pdf_content = pdf_to_text(DOCUMENT_PATH + file_name)
        trade = parse_trade(pdf_content, LABELS)
        export_json(trade, EXPORT_PATH)

def pipeline_dividend() -> None:
    """Parse all dividend PDFs from a folder and export them as JSON."""
    DOCUMENT_PATH = "/home/xl/projects/unofinlab/data/dividend/document/"
    EXPORT_PATH = "/home/xl/projects/unofinlab/data/dividend/json/"
    LABELS = {
        "ISIN (WKN)", "Wertpapierbezeichnung", "Nominale", "Umg. z. Dev.-Kurs",
        "Ex-Tag", "Zahltag", "Zins-/Dividendensatz", "Brutto", "QuSt",
        "Gesamtbetrag zu Ihren Gunsten", "Abrechnungs-IBAN", "Zwischensumme",
        "Kapitalertragsteuer 25,00%", "Solidaritätszuschlag 5,50%", "Valuta", "Depotinhaber:",
        "Direkt-Depot Nr.:", "Datum:", "Seite:"
    }

    files = os.listdir(DOCUMENT_PATH)
    for file_name in files:
        pdf_content = pdf_to_text(DOCUMENT_PATH + file_name)
        dividend = parse_dividend(pdf_content, LABELS)
        export_json(dividend, EXPORT_PATH)


if __name__ == "__main__":
    pipeline_dividend()
    pipeline_trade()
