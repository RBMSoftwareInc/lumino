from utils.logger import get_logger
from datetime import datetime

logger = get_logger()

def update_last_scan(data, op):
    logger.info(f"Last scan updated: {datetime.utcnow()} | OP={op} | Project={data.get('project_id')}")
