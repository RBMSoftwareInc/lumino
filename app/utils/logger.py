from app.utils.config_loader import load_config
import logging

def get_logger(config=None):
    if config is None:
        config = load_config().get("logging", {})
    logger = logging.getLogger("lumino")
    level = getattr(logging, config.get("level", "INFO"))
    logger.setLevel(level)
    fh = logging.FileHandler(config.get("file", "logs/lumino.log"))
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    return logger