import time

import stomp

from src.flask_app.config import load_config
from src.flask_app.logging_config import get_logger, setup_logging
from src.listener.consumer import QueueListener

config = load_config()
setup_logging(level=config.log_level)
logger = get_logger(__name__)

HOST = config.activemq.host
PORT = config.activemq.port
USERNAME = config.activemq.username
PASSWORD = config.activemq.password
QUEUE_NAME = config.activemq.queue_name
OUTPUT_DIR = config.output_directory

listener = QueueListener(output_directory=OUTPUT_DIR)

logger.info(f"Connecting to ActiveMQ at {HOST}:{PORT}")
conn = stomp.Connection12(host_and_ports=[(HOST, PORT)])
conn.set_listener("csv-writer", listener)
conn.connect(USERNAME, PASSWORD, wait=True)
conn.subscribe(destination=f"/queue/{QUEUE_NAME}", id=1, ack="auto")

logger.info(f"✓ Listening on queue '{QUEUE_NAME}'. Press Ctrl+C to stop.")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    logger.info("Shutting down...")
finally:
    if conn.is_connected():
        conn.disconnect()
    logger.info("Disconnected from ActiveMQ")

