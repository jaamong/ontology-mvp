from pydantic import BaseModel, ConfigDict


class MenuRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: float
    category: str
    is_available: bool
