import pymysql
import logging

logger = logging.getLogger(__name__)

# Example config, ideally loaded from your app config or environment variables
SINGlestore_CONFIG = {
    "host": "your-singlestore-host",
    "port": 3306,
    "user": "your_username",
    "password": "your_password",
    "database": "your_database"
}

def send_to_singlestore(data, table_name="your_table"):
    """
    Send data (list of dicts or a single dict) to SingleStore table.
    Example inserts rows; adapt for updates/upserts if needed.

    Args:
        data (dict or list[dict]): Records to insert
        table_name (str): Target table name in SingleStore
    """
    if not data:
        logger.warning("No data provided to send_to_singlestore")
        return False

    # Normalize data to list of dicts
    if isinstance(data, dict):
        data = [data]

    try:
        conn = pymysql.connect(
            host=SINGlestore_CONFIG["host"],
            port=SINGlestore_CONFIG["port"],
            user=SINGlestore_CONFIG["user"],
            password=SINGlestore_CONFIG["password"],
            database=SINGlestore_CONFIG["database"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )
        with conn.cursor() as cursor:
            # Prepare insert statement dynamically from first record keys
            columns = data[0].keys()
            cols_str = ", ".join(f"`{col}`" for col in columns)
            placeholders = ", ".join("%s" for _ in columns)
            sql = f"INSERT INTO `{table_name}` ({cols_str}) VALUES ({placeholders})"

            # Prepare all rows values
            values = [tuple(record[col] for col in columns) for record in data]

            cursor.executemany(sql, values)
            logger.info(f"Inserted {cursor.rowcount} rows into {table_name}")
    except Exception as e:
        logger.error(f"Error sending data to SingleStore: {e}")
        return False
    finally:
        if conn:
            conn.close()

    return True
