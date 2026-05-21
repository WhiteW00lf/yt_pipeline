{{config(materialized='table')}}

SELECT 
channel_id,
snapshot_date,
subscriber_count,
view_count,
video_count,
COALESCE(subscriber_count - LAG(subscriber_count) OVER (PARTITION BY channel_id ORDER BY snapshot_date), 0) as subscriber_growth

from {{ref('stg_channel_stats') }} 