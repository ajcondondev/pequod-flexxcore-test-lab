from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests
from dotenv import load_dotenv


@dataclass
class FlexxCoreClient:
    """Small client for safe read-only FlexxCore API discovery."""

    base_url: str

    @classmethod
    def from_env(cls) -> "FlexxCoreClient":
        load_dotenv()
        base_url = os.getenv("FLEXXCORE_BASE_URL", "http://flexxcore.app.local:7081").rstrip("/")
        return cls(base_url=base_url)

    def get_json(self, path: str) -> Any:
        url = f"{self.base_url}{path}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        if not response.text.strip():
            return None
        return response.json()

    def workcell(self) -> dict[str, Any]:
        return self.get_json("/api/v2e/workCell/")

    def workcell_status(self) -> Any:
        return self.get_json("/api/v2e/workCell/status")

    def devices(self) -> list[dict[str, Any]]:
        return self.get_json("/api/v2e/devices")

    def equipment(self) -> list[dict[str, Any]]:
        return self.get_json("/api/v2e/equipment")

    def run_records(self) -> list[dict[str, Any]]:
        return self.get_json("/api/v2e/runRecords/")


if __name__ == "__main__":
    client = FlexxCoreClient.from_env()
    print("WorkCell:", client.workcell())
    print("Devices:", client.devices())
    print("Equipment:", client.equipment())
    print("Run records:", client.run_records())
