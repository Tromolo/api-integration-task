from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import stomp

from src.flask_app.logging_config import get_logger

logger = get_logger(__name__)

CSV_LIST_MARKER = "list"

class QueueListener(stomp.ConnectionListener):

    def __init__(self, output_directory: Path) -> None:
        super().__init__()
        self.output_directory = output_directory
        self.output_directory.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory: {self.output_directory}")

    def on_error(self, frame):
        logger.error(f"STOMP error: {frame.body}")

    def on_message(self, frame):
        try:
            payload = json.loads(frame.body)
            logger.info(f"Received message from queue")
            
            actors = payload.get("list", [])
            if actors:
                self._write_actors_csv(actors)
            else:
                logger.warning("No actors found in payload")

        except Exception as exc:
            logger.exception(f"Failed to process message: {exc}")

    def _write_actors_csv(self, actors: list[Dict[str, Any]]) -> None:
        if not actors:
            logger.warning("No actors to write, skipping CSV creation")
            return

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = self.output_directory / f"OutputFile_{timestamp}.csv"

        logger.info(f"Writing {len(actors)} actor(s) to {filename.name}")

        with filename.open("w", newline="", encoding="utf-8") as csvfile:
            fieldnames = [
                "list", "id", "firstName", "lastName", "streetName", "postCode",
                "cityName", "countryCode", "isPostBox", "streetName2", "addressLine1",
                "country", "phoneNumber", "cellularPhoneNumber", "emailAddress",
                "dateOfBirth", "hasSecretAddress", "isReservedAgainstSalesMaterial"
            ]

            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=";")

            for actor in actors:
                row = self._transform_actor_for_csv(actor)
                writer.writerow(row)

        logger.info(f"CSV file created: {filename}")
    
    def _format_phone_number(self, phone_number: str | None) -> str:
        """Format phone number: add + prefix if not present, return empty string if None."""
        if not phone_number:
            return ""
        phone_str = str(phone_number).strip()
        if phone_str.startswith("+"):
            return phone_str
        return f"+{phone_str}"
    
    def _transform_actor_for_csv(self, actor: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "list": CSV_LIST_MARKER,
            "id": actor.get("id", ""),
            "firstName": actor.get("firstName", ""),
            "lastName": actor.get("lastName", ""),
            "streetName": actor.get("streetName", ""),
            "postCode": actor.get("postCode", ""),
            "cityName": actor.get("cityName", "").title(),
            "countryCode": actor.get("countryCode", ""),
            "isPostBox": str(actor.get("isPostBox", False)).lower(),
            "streetName2": actor.get("streetName", ""),
            "addressLine1": actor.get("addressLine1", ""),
            "country": actor.get("country", ""),
            "phoneNumber": self._format_phone_number(actor.get("phoneNumber")),
            "cellularPhoneNumber": self._format_phone_number(actor.get("cellularPhoneNumber")),
            "emailAddress": actor.get("emailAddress", ""),
            "dateOfBirth": actor.get("dateOfBirth", ""),
            "hasSecretAddress": str(actor.get("hasSecretAddress", False)).lower(),
            "isReservedAgainstSalesMaterial": str(actor.get("isReservedAgainstSalesMaterial", False)).lower(),
        }
        