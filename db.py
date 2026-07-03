import mysql.connector
import json
from datetime import *

def get_connection():
    return mysql.connector.connect(
        host="172.27.131.163",
        user="root",
        password="actowiz",
        database="apify"
    )

def fetch_category_url():
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    SELECT product_url FROM product_url
    WHERE status = 'pending'
    """

    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    # FIX 1: unpack tuples → return flat list of URL strings
    return [row[0] for row in rows]

def create_table():
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    CREATE TABLE IF NOT EXISTS apify_actor_details (
        id INT AUTO_INCREMENT PRIMARY KEY,
        url VARCHAR(500) UNIQUE,
        title VARCHAR(250),
        page_hash VARCHAR(100),
        title_des LONGTEXT,
        pricing VARCHAR(255),
        rating VARCHAR(50),
        review_count VARCHAR(50),
        actor_state JSON,
        categories JSON,
        compass VARCHAR(500),
        developer VARCHAR(255),
        table_data JSON,
        timestamp TEXT
    )
    """
    # FIX 2: removed trailing comma after `timestamp TEXT,` — caused SQL syntax error

    cursor.execute(query)
    conn.commit()
    cursor.close()
    conn.close()
    print("Table created successfully")


def insert_data(data):
    conn = get_connection()
    cursor = conn.cursor()

    ts = datetime.now(timezone.utc).strftime("%Y-%d-%mT%H:%M:%SZ")

    query = """
    INSERT INTO apify_actor_details (
        url,
        title,
        page_hash,
        title_des,
        pricing,
        rating,
        review_count,
        actor_state,
        categories,
        compass,
        developer,
        table_data,
        timestamp
    )
    VALUES (%s,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        page_hash = VALUES(page_hash),
        title_des = VALUES(title_des),
        pricing = VALUES(pricing),
        rating = VALUES(rating),
        review_count = VALUES(review_count),
        actor_state = VALUES(actor_state),
        categories = VALUES(categories),
        compass = VALUES(compass),
        developer = VALUES(developer),
        table_data = VALUES(table_data)
    """

    values = (
        data.get("url"),
        data.get("title"),
        data.get("page_hash"),
        data.get("title_des"),
        data.get("pricing"),
        data.get("rating"),
        data.get("review_count"),
        json.dumps(data.get("actor_state"), ensure_ascii=False) if data.get("actor_state") else None,
        json.dumps(data.get("categories"), ensure_ascii=False) if data.get("categories") else None,
        data.get("compass"),
        data.get("developer"),
        json.dumps(data.get("table_data"), ensure_ascii=False) if data.get("table_data") else None,
        ts
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()
    print("Data inserted successfully")

def update_status(url):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    UPDATE product_url
    SET status='success'
    WHERE product_url=%s
    """

    # FIX 3: must pass a tuple (url,) — a bare string iterates char-by-char
    cursor.execute(query, (url,))
    conn.commit()
    cursor.close()
    conn.close()