import psycopg2
from app.utils.logger import get_logger

logger = get_logger()

def send_to_postgres(data, op, cfg):
    try:
        conn = psycopg2.connect(
            host=cfg["host"], port=cfg["port"],
            dbname=cfg["db"], user=cfg["user"], password=cfg["password"]
        )
        cur = conn.cursor()
        if op == "c":
            cur.execute("INSERT INTO assets (id, name, project_id) VALUES (%s, %s, %s)",
                        (data["id"], data["name"], data["project_id"]))
        elif op == "u":
            cur.execute("UPDATE assets SET name=%s WHERE id=%s",
                        (data["name"], data["id"]))
        elif op == "d":
            cur.execute("DELETE FROM assets WHERE id=%s", (data["id"],))
        conn.commit()
        cur.close()
        conn.close()
        logger.info(f"Postgres {op} success for asset {data['id']}")
    except Exception as e:
        logger.error(f"Postgres error: {e}")
