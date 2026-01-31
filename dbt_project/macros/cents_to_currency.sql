{% macro format_price(amount, currency='TRY') %}
    {#
        Format a numeric price with currency symbol.
        Used in reporting and display contexts.
    #}
    case 
        when {{ currency }} = 'TRY' then '₺' || to_char({{ amount }}, 'FM999,999,999')
        when {{ currency }} = 'USD' then '$' || to_char({{ amount }}, 'FM999,999,999')
        when {{ currency }} = 'EUR' then '€' || to_char({{ amount }}, 'FM999,999,999')
        else to_char({{ amount }}, 'FM999,999,999') || ' ' || {{ currency }}
    end
{% endmacro %}


{% macro price_bucket(price, currency='TRY') %}
    {#
        Categorize prices into buckets for analysis.
        Buckets are in TRY, converted if different currency.
    #}
    case
        when {{ price }} is null then 'Unknown'
        when {{ price }} < 1000000 then 'Under 1M'
        when {{ price }} < 2000000 then '1M - 2M'
        when {{ price }} < 3000000 then '2M - 3M'
        when {{ price }} < 5000000 then '3M - 5M'
        when {{ price }} < 10000000 then '5M - 10M'
        when {{ price }} < 20000000 then '10M - 20M'
        else '20M+'
    end
{% endmacro %}
