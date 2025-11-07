from __future__ import annotations

from typing import Any, Dict, List

import xmltodict
from pydantic import ValidationError

from .logging_config import get_logger
from .schemas import ProcessRequest

logger = get_logger(__name__)


class PayloadMappingError(ValueError):
    """Raised when the XML payload cannot be mapped to the expected JSON."""


def xml_to_dict(xml_payload: str) -> Dict[str, Any]:
    """Parse SOAP XML payload and convert it to a validated JSON-serialisable dict.

    Uses xmltodict for parsing with XXE protection enabled.

    Returns:
        Dictionary representation ready for JSON serialization (validated)
    """
    try:
        parsed = xmltodict.parse(
            xml_payload,
            process_namespaces=False,
        )
        logger.debug("XML parsed successfully with xmltodict")
    except Exception as exc:
        logger.error(f"XML parsing failed: {exc}")
        raise PayloadMappingError(f"Failed to parse XML: {exc}") from exc

    actors_data = _extract_actors_from_dict(parsed)

    if not actors_data:
        raise PayloadMappingError("No actor data found in SOAP envelope")

    try:
        validated_model = ProcessRequest(actors=actors_data)
        result = validated_model.model_dump(mode="json")
        logger.info(f"Successfully validated {len(actors_data)} actor(s) from XML")
        return result
    except ValidationError as exc:
        logger.error(f"Pydantic validation failed: {exc}")
        errors = "; ".join([f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()])
        raise PayloadMappingError(f"Validation failed: {errors}") from exc


def _extract_actors_from_dict(parsed: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract actor list from parsed XML dict.
    
    Supports both SOAP Envelope and plain XML formats:
    - SOAP: <soapenv:Envelope><soapenv:Body><actor>...
    - Plain: <actor><list>...

    Args:
        parsed: Parsed XML as dictionary (from xmltodict)

    Returns:
        List of actor dictionaries
    """
    try:
        # Try SOAP Envelope first (with or without namespace)
        envelope = parsed.get("soapenv:Envelope") or parsed.get("Envelope")
        
        if envelope:
            # SOAP format: Navigate through Envelope > Body > actor
            body = envelope.get("soapenv:Body") or envelope.get("Body")
            if not body:
                raise PayloadMappingError("SOAP Body not found in Envelope")
            actor_element = body.get("actor")
        else:
            actor_element = parsed.get("actor")
        
        if not actor_element:
            raise PayloadMappingError("Actor element not found in XML payload")

        actor_list = actor_element.get("list")
        if not actor_list:
            raise PayloadMappingError("No actor list found")

        if isinstance(actor_list, list):
            actors = [_normalize_actor(actor) for actor in actor_list]
        else:
            actors = [_normalize_actor(actor_list)]

        logger.debug(f"Extracted {len(actors)} actor(s) from XML")
        return actors

    except PayloadMappingError:
        raise
    except Exception as exc:
        logger.error(f"Failed to extract actors: {exc}")
        raise PayloadMappingError(f"Failed to extract actors: {exc}") from exc


def _normalize_actor(actor: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize actor data from xmltodict format to flat structure.

    Args:
        actor: Raw actor dict from xmltodict

    Returns:
        Normalized actor dictionary with flat structure
    """
    normalized = {}

    if "id" in actor:
        normalized["id"] = int(actor["id"])

    for field in ["firstName", "lastName", "addressLine1", "country", "emailAddress", "dateOfBirth"]:
        if field in actor and actor[field]:
            normalized[field] = actor[field]

    if "phoneNumber" in actor and actor["phoneNumber"]:
        phone = str(actor["phoneNumber"]).strip()
        normalized["phoneNumber"] = phone.lstrip("+")

    if "cellularPhoneNumber" in actor and actor["cellularPhoneNumber"]:
        cellular = str(actor["cellularPhoneNumber"]).strip()
        normalized["cellularPhoneNumber"] = cellular.lstrip("+")

    for field in ["hasSecretAddress", "isReservedAgainstSalesMaterial"]:
        if field in actor:
            value = actor[field]
            normalized[field] = str(value).lower() == "true" if value else False

    if "address" in actor and actor["address"]:
        addr = actor["address"]
        normalized["streetName"] = addr.get("streetName", "")
        normalized["postCode"] = str(addr.get("postCode", ""))
        normalized["cityName"] = addr.get("cityName", "")
        normalized["countryCode"] = addr.get("countryCode", "")
        normalized["isPostBox"] = str(addr.get("isPostBox", "false")).lower() == "true"

    return normalized

