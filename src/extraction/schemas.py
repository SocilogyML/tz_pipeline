from pydantic import BaseModel, Field


class RequirementItem(BaseModel):
    requirement_id: int = Field(..., description="Порядковый номер требования")
    section: str = Field(..., description="Раздел или подраздел ТЗ")
    requirement_text: str = Field(..., description="Текст требования")


class RequirementList(BaseModel):
    items: list[RequirementItem]