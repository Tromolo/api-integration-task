from __future__ import annotations

import time
import uuid
from datetime import datetime
from http import HTTPStatus

from flask import Blueprint, g, jsonify, request
from pybreaker import CircuitBreakerError

#from .auth import requires_auth
from .config import get_activemq_config
from .exceptions import BadRequestError, DownstreamError, ServiceUnavailableError
from .logging_config import get_logger
from .queue_publisher import get_queue_publisher
from .resilience import CIRCUIT_BREAKER_RESET_TIMEOUT
from .schemas import ErrorResponse, ProcessResponse
from .xml_mapper import PayloadMappingError, xml_to_dict

logger = get_logger(__name__)

bp = Blueprint("api", __name__)

@bp.before_request
def before_request() -> None:
    """Initialize request context. WSO2 already adds X-Correlation-ID."""
    g.correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    g.request_start_time = time.time()
    
    logger.info(f"[{g.correlation_id}] {request.method} {request.path}")


@bp.after_request
def after_request(response):
    """Log request completion."""
    correlation_id = getattr(g, "correlation_id", None)
    duration_ms = (time.time() - g.get("request_start_time", time.time())) * 1000
    
    logger.info(f"[{correlation_id}] {response.status_code} in {duration_ms:.2f}ms")
    
    if correlation_id:
        response.headers["X-Correlation-ID"] = correlation_id
    
    return response



@bp.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "actors-integration-api",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }), HTTPStatus.OK


def _validate_content_type() -> None:
    """Validate request Content-Type is XML."""
    content_type = request.headers.get("Content-Type", "")
    if "xml" not in content_type.lower():
        raise BadRequestError(
            "Invalid Content-Type. Expected application/xml or text/xml",
            {"received": content_type}
        )


def _get_xml_body() -> str:
    xml_body = request.get_data(as_text=True)
    if not xml_body or not xml_body.strip():
        raise BadRequestError("Empty request body")
    return xml_body


def _parse_and_validate_xml(xml_body: str, correlation_id: str) -> dict:
    logger.debug(f"[{correlation_id}] Received XML payload ({len(xml_body)} bytes)")

    try:
        mapped_payload = xml_to_dict(xml_body)
        actor_count = len(mapped_payload.get("actors", []))
        logger.info(f"[{correlation_id}] Validated {actor_count} actor(s)")
        return mapped_payload
    except PayloadMappingError as exc:
        logger.error(f"[{correlation_id}] XML mapping failed: {exc}")
        raise BadRequestError(str(exc)) from exc


def _send_to_queue(mapped_payload: dict, correlation_id: str) -> str:
    """Send actors to ActiveMQ queue and return queue name."""
    enriched_payload = {"list": mapped_payload["actors"]}

    try:
        config = get_activemq_config()
        publisher = get_queue_publisher(config)
        publisher.send(enriched_payload)

        actor_count = len(mapped_payload["actors"])
        logger.info(
            f"[{correlation_id}] Successfully queued {actor_count} actor(s) "
            f"to {config.queue_name}"
        )
        return config.queue_name
    except CircuitBreakerError:
        logger.error(f"[{correlation_id}] Circuit breaker open - ActiveMQ unavailable")
        raise ServiceUnavailableError(
            "Message queue temporarily unavailable. Please retry later.",
            {"retry_after_seconds": CIRCUIT_BREAKER_RESET_TIMEOUT}
        )
    except Exception as exc:
        logger.exception(f"[{correlation_id}] Failed to send message to queue")
        raise DownstreamError(
            "Failed to enqueue message after retries",
            {"error": str(exc)}
        ) from exc


@bp.route("/v1/actors", methods=["POST"])
#@requires_auth  # Backend API key validation (WSO2 -> Flask) #WSO2 does not send X-API-Key header, so we don't use this
def process_actors():
    """
    Accept SOAP XML payload with actor data, validate, and enqueue to ActiveMQ.

    Request:
        - Content-Type: application/xml or text/xml
        - Body: SOAP envelope with actor list
        - Headers:
            #- X-API-Key or Authorization: Bearer <key>
            - X-Correlation-ID (optional, auto-generated if missing)

    Response:
        - 202 Accepted: Message successfully queued
        - 400 Bad Request: Invalid XML or validation failed
        - 401 Unauthorized: Missing or invalid API key
        - 503 Service Unavailable: ActiveMQ unavailable (circuit breaker open)
    """
    correlation_id = g.correlation_id
    logger.info(f"[{correlation_id}] Processing actors payload")

    _validate_content_type()
    xml_body = _get_xml_body()

    mapped_payload = _parse_and_validate_xml(xml_body, correlation_id)

    queue_name = _send_to_queue(mapped_payload, correlation_id)

    response = ProcessResponse(
        status="queued",
        queue=queue_name,
        payload=mapped_payload,
        queued_at=datetime.utcnow(),
    )

    return jsonify(response.model_dump(mode="json")), HTTPStatus.ACCEPTED


@bp.errorhandler(BadRequestError)
def handle_bad_request(error: BadRequestError):
    correlation_id = getattr(g, "correlation_id", None)
    
    response = ErrorResponse(
        error=error.message,
        detail=str(error.details) if error.details else None,
        timestamp=datetime.utcnow(),
    )
    
    logger.warning(f"[{correlation_id}] BadRequest: {error.message}")
    
    result = response.model_dump(mode="json")
    if correlation_id:
        result["correlation_id"] = correlation_id
    
    return jsonify(result), error.status_code