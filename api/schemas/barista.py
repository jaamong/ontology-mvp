from pydantic import BaseModel, ConfigDict


class BaristaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_available: bool
