import os
from datetime import datetime, timedelta
from airflow.sdk import dag, task, chain, BaseHook
from airflow.providers.postgres.hooks.postgres import PostgresHook

from ing.loader import insert_json
from ing.parser import pdf_to_text, parse_trade, export_json

default_config = {
    "owner": "airflow",
    # notification
    "email": ["airflow@example.com"],
    "email_on_failure": False,
    "email_on_retry": False,
    "depends_on_past": False,
    # retries
    "retries": 0,
    "retry_delay": timedelta(minutes=1),
    # timing
    "execution_timeout": timedelta(minutes=3),
    "depends_on_past": False,
    "wait_for_downstream": False,
}

@dag(
    description="ETL pipeline for trade data",
    schedule="@daily",
    start_date=datetime(2026,1,1),
    catchup=False,
    tags=["etl", "finance"],
    max_active_runs=1,
    max_consecutive_failed_dag_runs=3,
    default_args=default_config,
)
def trade_pipeline():

    DOCUMENT_PATH = "/opt/airflow/data/trade/document/"
    EXPORT_PATH = "/opt/airflow/data/trade/json/"
    RELATION: str = "raw.trade_json"

    @task
    def parse_export_task():
        """Parse all trade PDFs in a folder and export them as JSON."""
        labels: set[str] = {
            "Wertpapierabrechnung", "Ordernummer", "ISIN (WKN)", "Nominale", "Kurs", "Handelsplatz",
            "Ausführungstag / -zeit", "Kurswert", "Provision", "Abrechnungs-IBAN", "Wertpapierbezeichnung",
            "Endbetrag zu Ihren Lasten", "Valuta", "Depotinhaber:", "Kapitalertragsteuer 25,00 %",
            "Solidaritätszuschlag 5,50 %", "Direkt-Depot Nr.:", "Handelsplatzgebühr", "Courtage",
            "Datum:", "Seite:", "Veräußerungsgewinn nach Differenzmethode", "Veräußerungsverlust nach Differenzmethode"
        }
        for file_name in os.listdir(DOCUMENT_PATH):
            file_path = DOCUMENT_PATH + file_name
            pdf_content = pdf_to_text(file_path)
            trade = parse_trade(pdf_content, labels)
            export_json(trade, EXPORT_PATH)

    @task
    def clear_table():
        pg_hook: PostgresHook = PostgresHook(postgres_conn_id="dw_conn")
        pg_hook.run(f"TRUNCATE TABLE {RELATION} RESTART IDENTITY;")

    @task
    def load_task():
        """Loads json files into postgres database"""
        pgc = BaseHook.get_connection("dw_conn")
        pg_conn_str: str = f"postgresql://{pgc.login}:{pgc.password}@{pgc.host}:{pgc.port}/{pgc.schema}"
        for file_name in os.listdir(EXPORT_PATH):
            file_path= EXPORT_PATH + file_name
            insert_json(pg_conn_str, file_path, RELATION)

    chain(parse_export_task(), clear_table(), load_task())

trade_pipeline()
