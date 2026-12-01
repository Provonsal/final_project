import uuid

from fastapi import APIRouter, status

from app.dependencies import AnyAuthDep, EvaluationServiceDep, UserServiceDep, CurrentUserDep
from app.schemas.response_evaluation import ResponseEvaluationSchema
from app.schemas.response_evaluation_summary import ResponseEvaluationSummarySchema, ResponseEvaluationTaskRateSchema
from app.schemas.response_user_me import ResponseUserMe


router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={404: {"description": "Not found"}}
)
"""
API роутер для управления пользователями.

Этот роутер предоставляет эндпоинты для работы с информацией о пользователе.
"""

@router.get("/me", status_code=status.HTTP_200_OK)
async def me(current_user: AnyAuthDep, user_service: UserServiceDep):
    """
    Получает информацию о текущем авторизованном пользователе.

    Args:
        current_user (User): Текущий авторизованный пользователь
        user_service (UserService): Сервис для работы с пользователями

    Returns:
        ResponseUserMe: Информация о текущем пользователе

    Example:
        GET /api/v1/users/me
    """
    return ResponseUserMe(
        id=current_user.id,
        username=current_user.email,
        role=current_user.role.value
    )

@router.get("/evaluations")
async def get_user_evaluations(
    current_user: CurrentUserDep,
    evalutation_service: EvaluationServiceDep
):
    """
    Получает все оценки, связанные с текущим пользователем.

    Args:
        current_user (User): Текущий авторизованный пользователь
        user_service (UserService): Сервис для работы с пользователями

    Returns:
        List[ResponseEvaluationSummarySchema]: Список оценок пользователя по командам и их средние значения
    """
    summary = await evalutation_service.get_evaluations_for_user(current_user)
    summary_list = []
    for team_id, data in summary.items():
        summary_list.append(ResponseEvaluationSummarySchema(
            team_id=uuid.UUID(team_id),
            rates=[ResponseEvaluationTaskRateSchema(**rate) for rate in data["rates"]],
            average=data["average"]
        ))
    return summary_list