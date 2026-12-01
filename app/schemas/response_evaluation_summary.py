import uuid

from pydantic import BaseModel, Field

from app.models import RoleEnum

class ResponseEvaluationTaskRateSchema(BaseModel):
    """
    Схема ответа с информацией о задаче и ее оценке.

    Args:
        task_id: Уникальный идентификатор задачи
        rate: Оценка задачи
    """
    task_id: uuid.UUID = Field(..., description="Уникальный идентификатор задачи")
    rate: str = Field(..., description="Оценка задачи")

class ResponseEvaluationSummarySchema(BaseModel):
    """
    Схема ответа с информацией о пользователе.

    Args:
        team_id: Уникальный идентификатор команды пользователя
        rates: Список оценок пользователя
        average: Средняя оценка пользователя в команде
    """
    team_id: uuid.UUID = Field(..., description="Уникальный идентификатор команды пользователя")
    rates: list[ResponseEvaluationTaskRateSchema] = Field(..., description="Список оценок пользователя")
    average: str = Field(..., description="Средняя оценка пользователя в команде")