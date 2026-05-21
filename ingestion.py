from dotenv import load_dotenv
from datetime import datetime
import os
import requests
import psycopg2
import uuid
import json

load_dotenv()


CHANNEL_ID = "UCzwCEE_PchiBULMnAJqhGVg"
YOUR_KEY = os.getenv("APP_KEY")
video_ids = []
PLAYLIST_ID = os.getenv("PLAYLIST_ID")

if not YOUR_KEY:
    raise SystemExit("APP_KEY is not set in environment")

url = f"https://www.googleapis.com/youtube/v3/search?part=id&channelId={CHANNEL_ID}&type=video&maxResults=5&key={YOUR_KEY}"

playlist_url = f"https://www.googleapis.com/youtube/v3/playlists?part=snippet&channelId={CHANNEL_ID}&maxResults=100&key={YOUR_KEY}"



def get_channel_stats():
    try:
        response = requests.get(
            f"https://youtube.googleapis.com/youtube/v3/channels?part=snippet%2CcontentDetails%2Cstatistics&forHandle=%40rajshamani&key={YOUR_KEY}"
        )
        print(f"Response status code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(data)
    except requests.RequestException as e:
        print(f"Error fetching YouTube data: {e}")

def start_pipeline_run():

    try:
        # Placeholder for pipeline table logic
        with psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
        ) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    
                                INSERT INTO raw.pipeline_runs(
                                run_date,
                                status
                    
                                )VALUES(
                                 %s, %s
                                )ON CONFLICT (run_date) DO UPDATE
                                SET status = 'running',
                                started_at = now() RETURNING run_id """,
                    (datetime.today().strftime("%Y-%m-%d"), "running"),
                )

                run_id = cur.fetchone()[0]
                print(run_id)

            conn.commit()
            print("Pipeline run completed successfully.")

        return run_id

    except psycopg2.Error as e:
        print(f"Database error: {e}")

    finally:
        if conn:
            conn.close()


def upsert_channel_stats(pipeline_run_id):
    resp = requests.get(f"https://youtube.googleapis.com/youtube/v3/channels?part=snippet%2CcontentDetails%2Cstatistics&forHandle=%40rajshamani&key={YOUR_KEY}")
    if resp.status_code == 200:
        data = resp.json()
        for each_data in data["items"]:
            channel_id = each_data["id"]
            channel_title = each_data["snippet"]["title"]
            subscriber_count = each_data["statistics"].get("subscriberCount", 0)
            view_count = each_data["statistics"].get("viewCount", 0)
            video_count = each_data["statistics"].get("videoCount", 0)
            snapshot_date = datetime.today().strftime("%Y-%m-%d")
            raw_payload = json.dumps(each_data)
            #print(f"Channel ID: {channel_id}, Title: {title}, Subscribers: {subscriber_count}, Views: {view_count}, Videos: {video_count}")
            try:
                with psycopg2.connect(
                    dbname=os.getenv("DB_NAME"),
                    user=os.getenv("DB_USER"),
                    password=os.getenv("DB_PASSWORD"),
                    host=os.getenv("DB_HOST"),
                    port=os.getenv("DB_PORT"),
                ) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO raw.raw_channel_stats(
                                channel_id,
                                channel_title,
                                subscriber_count,
                                view_count,
                                video_count,
                                snapshot_date,
                                raw_payload,
                                pipeline_run_id
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s,%s)
                            ON CONFLICT (channel_id, snapshot_date) DO UPDATE SET
                            subscriber_count = EXCLUDED.subscriber_count,
                            view_count = EXCLUDED.view_count,
                            video_count = EXCLUDED.video_count,
                            raw_payload = EXCLUDED.raw_payload,
                            pipeline_run_id = EXCLUDED.pipeline_run_id,
                            loaded_at = now()
                                  
                            """,
                            (
                                channel_id,
                                channel_title,
                                subscriber_count,
                                view_count,
                                video_count,
                                snapshot_date,
                                raw_payload,
                                pipeline_run_id
                            ),
                        )
                        conn.commit()       
                        print(f"Upserted channel stats for Channel ID: {channel_id}")
            except psycopg2.Error as e:
                print(f"Database error: {e}")


def finish_pipeline_run(run_id, status, counter):
    try:
        with psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE raw.pipeline_runs
                    SET status = %s,
                     rows_loaded = %s,
                    finished_at = now()
                    WHERE run_id = %s
                    """,
                    (status, counter, run_id),
                )
            conn.commit()
            print("Pipeline run updated successfully.")
    except psycopg2.Error as e:
        print(f"Database error: {e}")


def upsertvideos(run_id):
    all_vids_url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&playlistId={PLAYLIST_ID}&maxResults=50&key={YOUR_KEY}"
    counter = 0
    next_page_token = None
    conn = None
    #run_id = start_pipeline_run()
    conn = psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
    )
    try:
        while True:

            response = requests.get(all_vids_url)
            if response.status_code == 200:
                data = response.json()
                next_page_token = data.get("nextPageToken")
                for each_item in data["items"]:
                    video_id = each_item["contentDetails"]["videoId"]
                    video_ids.append(video_id)
                    video_resp = requests.get(
                        f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id={video_id}&key={YOUR_KEY}"
                    )
                    if video_resp.status_code == 200:
                        video_data = video_resp.json()
                        # print(f"Video ID: {video_id}")
                        # get the required fields
                        for each_video in video_data["items"]:
                            published_at = each_video["snippet"]["publishedAt"]
                            channel_id = each_video["snippet"]["channelId"]
                            title = each_video["snippet"]["title"]
                            tags = each_video["snippet"].get("tags", [])
                            catgeory_id = each_video["snippet"]["categoryId"]
                            duration_iso = each_video["contentDetails"]["duration"]
                            view_count = each_video["statistics"].get("viewCount", 0)
                            like_count = each_video["statistics"].get("likeCount", 0)
                            comment_count = each_video["statistics"].get(
                                "commentCount", 0
                            )
                            video_id = each_video["id"]
                            snapshot_date = datetime.today().strftime("%Y-%m-%d")
                            pipeline_run_id = run_id
                            raw_payload = json.dumps(each_video)
                            # upsert into database
                            try:

                                with conn.cursor() as cur:
                                    cur.execute(
                                        """
                                        INSERT INTO raw.raw_videos(
                                            video_id,
                                            published_at,
                                            channel_id,
                                            title,
                                            tags,
                                            category_id,
                                            duration_iso,
                                            view_count,
                                            like_count,
                                            comment_count,
                                            snapshot_date,
                                            pipeline_run_id,
                                            raw_payload
                                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                        ON CONFLICT (video_id, snapshot_date) DO UPDATE SET
                                        view_count = EXCLUDED.view_count,
                                        like_count = EXCLUDED.like_count,
                                        comment_count = EXCLUDED.comment_count,
                                        raw_payload = EXCLUDED.raw_payload,
                                        pipeline_run_id = EXCLUDED.pipeline_run_id,
                                        loaded_at = now()
                                              
                                        """,
                                        (
                                            video_id,
                                            published_at,
                                            channel_id,
                                            title,
                                            tags,
                                            catgeory_id,
                                            duration_iso,
                                            view_count,
                                            like_count,
                                            comment_count,
                                            snapshot_date,
                                            pipeline_run_id,
                                            raw_payload,
                                        ),
                                    )
                                    counter += 1
                                    print(f"Upserted video ID: {video_id}")

                            except psycopg2.Error as e:
                                print(f"Database error: {e}")
                conn.commit()
                if not next_page_token:
                    print("No more pages to fetch.")
                    break

                else:
                    all_vids_url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&playlistId={PLAYLIST_ID}&maxResults=50&key={YOUR_KEY}&pageToken={next_page_token}"

        finish_pipeline_run(run_id, "success", counter)
    except requests.RequestException as e:
        print(f"Error fetching YouTube data: {e}")
    
    

    finally:
        if conn:
            conn.close()


def main():
    run_id = start_pipeline_run()
    upsertvideos(run_id)
    upsert_channel_stats(run_id)
    


if __name__ == "__main__":
    main()

