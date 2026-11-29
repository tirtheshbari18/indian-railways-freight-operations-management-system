"""Mock/Demo FOIS Integration Adapter Boundary.

IMPORTANT DISCLAIMER:
This prototype is NOT connected to Indian Railways FOIS (Freight Operations Information System),
CRIS APIs, RailTel networks, or any live railway database. All telemetry and tracking
methods in this adapter emit clearly labelled synthetic responses for demonstration and
architecture testing only.
"""

from datetime import UTC, datetime
from typing import Protocol

from pydantic import BaseModel


class ExternalRakeSnapshot(BaseModel):
    rake_number: str
    source: str
    is_live_fois: bool
    reported_station_code: str
    speed_kmph: float
    last_polled_at: datetime
    disclaimer: str


class FreightTelemetryGateway(Protocol):
    """Contract for plugging in an authorized external gateway in future phases."""

    def fetch_rake_snapshot(
        self, rake_number: str, fallback_terminal: str
    ) -> ExternalRakeSnapshot: ...


class MockDemoFoisAdapter:
    """Deterministic synthetic adapter used when INTEGRATION_MODE=mock_demo."""

    def fetch_rake_snapshot(self, rake_number: str, fallback_terminal: str) -> ExternalRakeSnapshot:
        return ExternalRakeSnapshot(
            rake_number=rake_number,
            source="MOCK_DEMO_ADAPTER",
            is_live_fois=False,
            reported_station_code=fallback_terminal,
            speed_kmph=42.5,
            last_polled_at=datetime.now(UTC),
            disclaimer=(
                "Synthetic telemetry snapshot from MockDemoFoisAdapter. "
                "No live CRIS/FOIS connectivity."
            ),
        )


def get_telemetry_gateway(mode: str) -> FreightTelemetryGateway:
    if mode != "mock_demo":
        raise NotImplementedError(
            "Live FOIS/CRIS integration requires authorized credentials and VPN/API gateway "
            "onboarding. Only 'mock_demo' mode is implemented in this prototype."
        )
    return MockDemoFoisAdapter()
