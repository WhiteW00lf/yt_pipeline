CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.pipeline_runs(
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_date DATE NOT NULL UNIQUE ,
    started_at timestamptz DEFAULT now(),
    finished_at timestamptz,
    status TEXT NOT NULL default 'running',
    CHECK (
        status IN ('success',
                   'failure',
                  'running')
        ),
    rows_loaded INT,
    error_message TEXT

);




CREATE TABLE IF NOT EXISTS raw.raw_videos (
    published_at timestamptz NOT NULL,
    channel_id VARCHAR(100) NOT NULL,
    title TEXT NOT NULL,
    tags TEXT[] ,
    category_id TEXT,
    duration_iso VARCHAR(50),
    view_count BIGINT,
    like_count BIGINT,
    comment_count BIGINT,
    video_id TEXT NOT NULL,
    snapshot_date DATE NOT NULL,
    pipeline_run_id UUID NOT NULL REFERENCES raw.pipeline_runs(run_id),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    raw_payload JSONB,
    primary key (video_id,snapshot_date)


);




CREATE TABLE raw.raw_channel_stats (
    channel_id VARCHAR(100) NOT NULL,
    snapshot_date DATE NOT NULL,
    channel_title TEXT NOT NULL,
    subscriber_count BIGINT ,
    video_count BIGINT NOT NULL,
    view_count BIGINT NOT NULL,
    hidden_subscriber_count BOOLEAN,
    country TEXT,
    raw_payload JSONB,
    pipeline_run_id UUID NOT NULL REFERENCES raw.pipeline_runs(run_id),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (channel_id, snapshot_date)
);
