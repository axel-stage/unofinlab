import os
import json
from typing import LiteralString

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb
from psycopg.sql import SQL

load_dotenv(override=True)

def _get_json_data(file_path: str) -> Jsonb:
    with open(file_path) as f:
        return Jsonb(json.load(f))


def _get_file_name(file_path: str) -> str:
    return file_path.split("/")[-1]


def _make_query(relation: LiteralString) -> SQL:
    return SQL("""
    INSERT INTO {} (data, _file_name)
    VALUES (%s, %s)
    RETURNING id, _file_name;
    """.format(relation))


def insert_json(pg_config: str, file_path:str, relation: LiteralString) -> None:
    pg_conn = psycopg.connect(pg_config)
    with pg_conn.cursor() as pg_cur:
        pg_cur.execute(
            _make_query(relation),
            (_get_json_data(file_path), _get_file_name(file_path))
        )
        db_response = pg_cur.fetchone()
        print(db_response)
    pg_conn.commit()
    pg_conn.close()


def main():
    pg_config: str = f"postgresql://{os.getenv("DB_ADMIN")}:{os.getenv("DB_PASS")}@{os.getenv("DB_HOST")}:{os.getenv("DB_PORT")}/{os.getenv("DB_NAME")}"
    relation: LiteralString = "raw.trade_json"
    folder_path = "/home/xl/projects/unofinlab/data/trade/json/"

    for file in os.listdir(folder_path):
        file_path= folder_path + file
        insert_json(pg_config, file_path, relation)

if __name__ == "__main__":
    main()
