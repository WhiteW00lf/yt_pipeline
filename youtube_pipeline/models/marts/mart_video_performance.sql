{{ config(materialized='table') }}

WITH ranked AS (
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
    video_type,
    engagement_rate,
    video_age_days,
    ROW_NUMBER() OVER (PARTITION BY video_id ORDER BY snapshot_date DESC) as rn

    FROM {{ ref('int_video_metrics') }}
)

select * from ranked
where rn = 1