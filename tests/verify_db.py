from src.db_utils import get_postgres_connection
import psycopg2.extras

def check_cuisines():
    conn = get_postgres_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM cuisines")
            rows = cur.fetchall()
            print(f"Found {len(rows)} cuisines:")
            for row in rows:
                print(row)
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_cuisines()
