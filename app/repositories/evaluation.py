


from typing import Sequence
import uuid

from sqlalchemy import select

from app.models.models import Task, TaskRate
from app.repositories.crud_protocol import BaseRepo
from sqlalchemy.orm import contains_eager, joinedload, selectinload


class EvaluationRepo(BaseRepo[TaskRate]):
    """
    Репозиторий для работы с оценками.

    Класс для управления оценками задач.
    """

    model = TaskRate

    async def get_evaluation_for_task(self, task_id: uuid.UUID) -> TaskRate:
        """
        Получить оценку для задачи.

        Args:
            task_id: Идентификатор задачи

        Returns:
            TaskRate: Оценка для задачи

        Raises:
            NoResultFound: Если оценка не найдена
        """
        return (await self.session.scalars(
            select(
                self.model
            ).where(
                self.model.task_id == task_id
            )
        )).one()

    async def get_evaluations_for_user(self, user_id: uuid.UUID) -> Sequence[TaskRate]:
        stmt = select(TaskRate).join(TaskRate.task).where(Task.assignee == user_id).options(contains_eager(TaskRate.task))
        evaluations = (await self.session.execute(stmt)).unique().scalars()
        return evaluations.all()