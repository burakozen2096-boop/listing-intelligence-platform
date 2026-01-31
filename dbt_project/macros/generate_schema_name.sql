{% macro generate_schema_name(custom_schema_name, node) -%}
    {#
        Override default schema naming to use custom schema directly
        without prefixing with target schema name.
        
        This allows models to land in exactly the schema specified
        in their config (staging, marts, snapshots).
    #}
    {%- set default_schema = target.schema -%}
    
    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
