{{ config(materialized='view') }}


SELECT 
channel_id,
snapshot_date::date as snapshot_date,
channel_title,
subscriber_count::bigint as subscriber_count,
video_count::bigint as video_count,
view_count::bigint as view_count,
pipeline_run_id,
loaded_at::timestamptz as loaded_at

FROM {{ source('raw', 'raw_channel_stats') }}