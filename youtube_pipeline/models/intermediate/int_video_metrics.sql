{{ config(materialized='view') }}

SELECT 
    published_at,
    channel_id,
    title,
    tags,
    category_id,
    view_count,
    like_count,
    comment_count,
    duration_seconds,
    video_id,
    snapshot_date,
    pipeline_run_id,
    loaded_at,
    CASE WHEN duration_seconds < 60 THEN 'Shorts' ELSE 'Long Form' END as video_type,
    CASE WHEN view_count = 0 THEN 0 ELSE (like_count + comment_count)::float / view_count END as engagement_rate,
    snapshot_date -  published_at::date as video_age_days

FROM {{ ref('stg_videos') }} 


