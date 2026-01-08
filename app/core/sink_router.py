from app.sinks.postgres import send_to_postgres
from app.sinks.singlestore import send_to_singlestore

def route_to_sink(data, op, config):
    if config["sinks"]["postgres"]["enabled"]:
        send_to_postgres(data, op, config["sinks"]["postgres"])
    if config["sinks"]["singlestore"]["enabled"]:
        send_to_singlestore(data, op, config["sinks"]["singlestore"])
