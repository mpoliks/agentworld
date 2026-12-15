"""Immutable treatment configuration. Stage 1 changes no incentives."""

from dataclasses import asdict, dataclass

from scripts.swarm.factory import STORAGE

INTERFACES = ("legacy", "explicit")
FUNDING = ("funded", "closed")  # V1 arm names: both flows kept vs both removed on V1's taper


@dataclass(frozen=True)
class Treatment:
    storage: int = STORAGE
    interface: str = "legacy"
    funding: str = "closed"

    def __post_init__(self):
        if self.interface not in INTERFACES or self.funding not in FUNDING:
            raise ValueError(f"unknown treatment {self}")
        if not 1 <= self.storage <= 999:
            raise ValueError("storage out of range")

    @property
    def name(self):
        return f"cap{self.storage}-{self.interface}-{self.funding}"

    def as_dict(self):
        return {"name": self.name, **asdict(self)}


# 2 storage x 2 interface x 2 funding. The cap6-legacy arms are the untreated controls.
STAGE1 = tuple(
    Treatment(storage, interface, funding)
    for funding in FUNDING
    for storage in (STORAGE, 64)
    for interface in INTERFACES
)
