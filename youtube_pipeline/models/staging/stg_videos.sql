{{ config(materialized='view') }}

SELECT 
    published_at,
    channel_id,
    title,
    tags,
    category_id::int as category_id,
    view_count,
    like_count,
    comment_count,
    EXTRACT(EPOCH FROM duration_iso::interval)::int as duration_seconds,
    video_id,
    snapshot_date,
    pipeline_run_id,
    loaded_at

    FROM {{ source('raw', 'raw_videos') }}