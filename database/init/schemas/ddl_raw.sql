CREATE TABLE IF NOT EXISTS raw.trade_json (
    id                SERIAL,
    data			  jsonb 	    NOT NULL,
    _file_name        varchar,
    _extract_at       timestamp     DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_trade_id PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS raw.dividend_json (
    id		          SERIAL,
    data			  jsonb 		NOT NULL,
    _file_name        varchar,
    _extract_at       timestamp     DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_dividend_id PRIMARY KEY (id)
);
