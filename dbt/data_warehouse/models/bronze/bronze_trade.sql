/*
bronze trade
*/

WITH
source_data as (
    SELECT
        data ->> 'order_number'             AS order_number,
        data ->> 'order_type'               AS order_type,
        data ->> 'owner'                    AS owner,
        data ->> 'iban'                     AS iban,
        data ->> 'isin'                     AS isin,
        data ->> 'wkn'                      AS wkn,
        data ->> 'asset_name'               AS asset_name,
        data ->> 'exchange'                 AS exchange,
        data ->> 'executed_at'              AS executed_at,
        data ->> 'quantity'                 AS quantity,
        data ->> 'price'                    AS price,
        data ->> 'currency'                 AS currency,
        data ->> 'market_value'             AS market_value,
        data ->> 'capital_gains_tax'        AS capital_gains_tax,
        data ->> 'solidarity_surcharge_tax' AS solidarity_surcharge_tax,
        data ->> 'commission'               AS commission,
        data ->> 'trading_platform_fee'     AS trading_platform_fee,
        data ->> 'brokerage_fee'            AS brokerage_fee,
        data ->> 'capital_gain'             AS capital_gain,
        data ->> 'capital_gain_currency'    AS capital_gain_currency,
        data ->> 'loss'                     AS loss,
        data ->> 'loss_currency'            AS loss_currency,
        data ->> '_create_at'               AS _create_at,
        'ING-DiBa'                          AS _source_system,
        _file_name                          AS _source_file,
        _extract_at                         AS _extract_at
    FROM {{ source('source_data', 'trade_json') }}
),
staging as (
    select
        order_number::char(12)  as order_id,
        owner::varchar          as depot_owner,
        iban::char(22)          as iban,
        isin::char(12)          as isin,
        wkn::char(6)            as wkn,
        trim(asset_name::varchar) as security_name,
        exchange::varchar       as exchange,
        executed_at::timestamp  as executed_at,
        case
            order_type
            when 'Kauf' then 'buy'
            when 'Verkauf' then 'sell'
        else
            'unknown' end       as order_type,
        quantity::decimal       as quantity,
        price::decimal          as share_price,
        upper(currency::char(3)) as currency_code,
        market_value::decimal   as market_value,
        capital_gains_tax::decimal as capital_gains_tax,
        solidarity_surcharge_tax::decimal as solidarity_surcharge_tax,
        commission::decimal     as commission,
        trading_platform_fee::decimal as trading_platform_fee,
        brokerage_fee::decimal  as brokerage_fee,
        capital_gain::decimal   as capital_gain,
        loss::decimal           as loss,
        _source_system::varchar as _source_system,
        _source_file::varchar   as _source_file,
        _create_at::timestamp   as _create_at,
        _extract_at::timestamp  as _extract_at,
        CURRENT_TIMESTAMP       as _loaded_at
    from source_data
)
select * from staging
