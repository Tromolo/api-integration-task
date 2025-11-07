from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ActiveMQConfig:
    host: str
    port: int
    username: str
    password: str
    queue_name: str

    def __post_init__(self) -> None:
        if not self.host:
            raise ValueError("ACTIVEMQ_HOST is required")
        if not (1 <= self.port <= 65535):
            raise ValueError(f"Invalid port: {self.port}")
        if not self.username or not self.password:
            raise ValueError("ACTIVEMQ_USERNAME and ACTIVEMQ_PASSWORD are required")
        if not self.queue_name:
            raise ValueError("ACTIVEMQ_QUEUE_NAME is required")


@dataclass(frozen=True)
class AppConfig:
    environment: Literal["development", "production"]
    debug: bool
    log_level: str
    max_content_length: int
    output_directory: Path

    activemq: ActiveMQConfig

    auth_enabled: bool
    api_key: str | None

    def __post_init__(self) -> None:
        if self.auth_enabled and not self.api_key:
            raise ValueError("API_KEY is required when AUTH_ENABLED=true")
        
        self.output_directory.mkdir(parents=True, exist_ok=True)


def load_config() -> AppConfig:
    environment = os.getenv("FLASK_ENV", "production")
    
    activemq = ActiveMQConfig(
        host=os.getenv("ACTIVEMQ_HOST", "localhost"),
        port=int(os.getenv("ACTIVEMQ_PORT", "61613")),
        username=os.getenv("ACTIVEMQ_USERNAME", "admin"),
        password=os.getenv("ACTIVEMQ_PASSWORD", "admin"),
        queue_name=os.getenv("ACTIVEMQ_QUEUE_NAME", "actors.queue"),
    )
    
    config = AppConfig(
        environment=environment,
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        max_content_length=int(os.getenv("MAX_CONTENT_LENGTH", str(5 * 1024 * 1024))),
        output_directory=Path(os.getenv("OUTPUT_DIRECTORY", "./output")),
        activemq=activemq,
        auth_enabled=os.getenv("AUTH_ENABLED", "false").lower() == "true",
        api_key=os.getenv("API_KEY"),
    )
    
    return config


def get_activemq_config() -> ActiveMQConfig:
    config = load_config()
    return config.activemq
