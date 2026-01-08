
from app.utils.config_loader import load_config
from app.utils.logger import get_logger
from app.core.router import consume_loop

config = load_config()
logger = get_logger(config.get("logging", {}))

if __name__ == "__main__":
    print("Starting consume loop")
    consume_loop()