"""Fixed disclaimer carried by every evaluation document."""

from pydantic import BaseModel, ConfigDict

DISCLAIMER_VERSION = "1.0"
DISCLAIMER_TEXT = (
    "This output describes patterns as defined in published literature. "
    "It is not a diagnosis, not a statement about a person, and not a recommendation "
    "for any supplement, dose, diet, or protocol. "
    "Hair mineral pattern names are interpretive frameworks; some are contested. "
    "Nothing in this output is medical advice."
)


class Disclaimer(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    version: str
    text: str


def current_disclaimer() -> Disclaimer:
    return Disclaimer(version=DISCLAIMER_VERSION, text=DISCLAIMER_TEXT)
