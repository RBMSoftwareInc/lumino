import json
import time
from confluent_kafka import Consumer, KafkaError
from app.utils.config_loader import load_config
from app.utils.logger import get_logger
from app.core.validator import validate_record
from app.core.sink_router import route_to_sink

config = load_config()
logger = get_logger(config.get("logging", {}))

consumer = Consumer({
    "bootstrap.servers": config["kafka"]["bootstrap_servers"],
    "group.id": config["kafka"]["group_id"],
    "auto.offset.reset": "earliest",
    "enable.auto.commit": True
})

topic = config["kafka"]["source_topic"]
consumer.subscribe([topic])
logger.info(f"Lumino CDC Router started for topic: {topic}")

def consume_loop():
    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                # No message received
                logger.debug("No message received in this poll interval")
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    logger.info(f"End of partition reached for {msg.topic()} [{msg.partition()}]")
                else:
                    logger.error(f"Kafka error: {msg.error()}")
                continue

            try:
                value_bytes = msg.value()
                if value_bytes is None:
                    logger.warning("Received message with null value")
                    continue
                msg_str = value_bytes.decode("utf-8")
                payload = json.loads(msg_str).get("payload", {})
                op = payload.get("op")
                data = payload.get("after") or payload.get("before")
                logger.info(f"Received message with op={op}, data keys={list(data.keys()) if data else None}")

                if op in ["c", "u", "d"] and data:
                    route_to_sink(data, op, config)
                    validate_record(data, config)
                else:
                    logger.warning(f"Unsupported op or missing data in message: op={op}, data={data}")
            except Exception as e:
                logger.error(f"Error processing message: {e}")

    except KeyboardInterrupt:
        logger.info("Consumer loop interrupted by user")
    finally:
        logger.info("Closing Kafka consumer")
        consumer.close()
