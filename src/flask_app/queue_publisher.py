from __future__ import annotations

import atexit
import json
import logging
from threading import Lock
from typing import Any, TYPE_CHECKING

import stomp
from tenacity import (
    after_log,
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .logging_config import get_logger
from .resilience import activemq_circuit_breaker

if TYPE_CHECKING:
    from .config import ActiveMQConfig

logger = get_logger(__name__)


class QueuePublisher:
    """Publishes JSON payloads to ActiveMQ queue with persistent connection."""

    def __init__(self, config: ActiveMQConfig) -> None:
        self.config = config
        self._connection: stomp.Connection12 | None = None
        self._connection_lock = Lock()

        logger.info(
            f"QueuePublisher initialized for queue '{config.queue_name}' "
            f"at {config.host}:{config.port}"
        )

    def _ensure_connected(self) -> stomp.Connection12:
        with self._connection_lock:
            if self._connection is None or not self._connection.is_connected():
                logger.info("Establishing STOMP connection to ActiveMQ")
                self._connection = stomp.Connection12(
                    host_and_ports=[(self.config.host, self.config.port)]
                )
                self._connection.connect(
                    self.config.username, self.config.password, wait=True
                )
                logger.info("STOMP connection established")
            return self._connection

    def _invalidate_connection(self) -> None:
        with self._connection_lock:
            if self._connection:
                try:
                    if self._connection.is_connected():
                        self._connection.disconnect()
                except Exception as e:
                    logger.warning(f"Error disconnecting: {e}")
                finally:
                    self._connection = None

    @retry(
        retry=retry_if_exception_type((ConnectionError, TimeoutError, OSError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=after_log(logger, logging.INFO),
        reraise=True,
    )
    def send(self, message: dict[str, Any]) -> None:
        """Sends message to queue with retry logic and circuit breaker."""
        activemq_circuit_breaker.call(self._send_message, message)

    def _send_message(self, message: dict[str, Any]) -> None:
        conn = self._ensure_connected()
        body = json.dumps(message)

        logger.debug(f"Sending message to queue '{self.config.queue_name}'")

        try:
            conn.send(
                destination=f"/queue/{self.config.queue_name}",
                body=body,
                content_type="application/json",
            )
            logger.info(f"Message sent successfully to queue '{self.config.queue_name}'")
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            self._invalidate_connection()

            if isinstance(e, (ConnectionError, TimeoutError, OSError)):
                raise
            raise ConnectionError(f"Failed to send message: {e}") from e

    def close(self) -> None:
        with self._connection_lock:
            if self._connection and self._connection.is_connected():
                logger.info("Closing STOMP connection")
                try:
                    self._connection.disconnect()
                except Exception as e:
                    logger.warning(f"Error during disconnect: {e}")
                finally:
                    self._connection = None


_publisher_instance: QueuePublisher | None = None
_publisher_lock: Lock = Lock()


def get_queue_publisher(config: ActiveMQConfig) -> QueuePublisher:
    """Gets or creates a singleton QueuePublisher instance."""
    global _publisher_instance

    if _publisher_instance is None:
        with _publisher_lock:
            if _publisher_instance is None:
                _publisher_instance = QueuePublisher(config)
                atexit.register(_publisher_instance.close)

    return _publisher_instance
