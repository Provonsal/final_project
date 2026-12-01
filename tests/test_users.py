from datetime import datetime, timedelta, timezone
import random

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RateEnum, TaskStatusEnum
from app.models.models import Task, TaskRate, Team, TeamUser, User, UserCredentials
from app.models.RoleEnum import RoleEnum
from app.schemas.response_evaluation_summary import ResponseEvaluationSummarySchema
from utils.password_manager import PWDManager
from utils.config import PWDConfig


EVALUATION_MAP = {
    "fail": 1,
    "bad": 2,
    "decent": 3,
    "good": 4,
    "perfect": 5
}

EVALUATION_MAP_INVERSED = {
    1: "fail",
    2: "bad",
    3: "decent",
    4: "good",
    5: "perfect"
}

@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession):
    """Создаём тестового пользователя"""
    pwd_manager = PWDManager(PWDConfig())
    password = "testpass123"
    
    salt = pwd_manager.generate_salt()
    password_hash = pwd_manager.hash_password(password, salt)
    
    user = User(
        email="testuser@example.com",
        name="Test User",
        role=RoleEnum.MEMBER,
        is_active=True,
        user_credentials=UserCredentials(
            salt=salt,
            password_hash=password_hash,
            algorithm="sha256"
        )
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest_asyncio.fixture
async def manager_user(db_session: AsyncSession):
    """Создаём тестового менеджера"""
    pwd_manager = PWDManager(PWDConfig())
    password = "managerpass123"
    
    salt = pwd_manager.generate_salt()
    password_hash = pwd_manager.hash_password(password, salt)
    
    user = User(
        email="manager@example.com",
        name="Manager User",
        role=RoleEnum.MANAGER,
        is_active=True,
        user_credentials=UserCredentials(
            salt=salt,
            password_hash=password_hash,
            algorithm="sha256"
        )
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user


@pytest_asyncio.fixture
async def member_user(db_session: AsyncSession):
    """Создаём тестового обычного участника"""
    pwd_manager = PWDManager(PWDConfig())
    password = "memberpass123"
    
    salt = pwd_manager.generate_salt()
    password_hash = pwd_manager.hash_password(password, salt)
    
    user = User(
        email="member@example.com",
        name="Member User",
        role=RoleEnum.MEMBER,
        is_active=True,
        user_credentials=UserCredentials(
            salt=salt,
            password_hash=password_hash,
            algorithm="sha256"
        )
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user

@pytest_asyncio.fixture
async def manager_token(client: AsyncClient, manager_user):
    """Получаем токен для менеджера"""
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": manager_user.email,
            "password": "managerpass123"
        }
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture
async def user_token(client: AsyncClient, test_user):
    """Получаем токен для пользователя"""
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "testpass123"
        }
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture
async def member_token(client: AsyncClient, member_user):
    """Получаем токен для обычного участника"""
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": member_user.email,
            "password": "memberpass123"
        }
    )
    return response.json()["access_token"]

@pytest_asyncio.fixture
async def test_team(db_session: AsyncSession, manager_user, member_user):
    """Создаём тестовую команду с участниками"""
    team = Team(
        name="Test Team",
        max_per_team=10,
        owner=manager_user.id
    )
    
    db_session.add(team)
    await db_session.commit()
    await db_session.refresh(team)
    
    # Добавляем менеджера как участника
    manager_member = TeamUser(
        team_id=team.id,
        user_id=manager_user.id
    )
    db_session.add(manager_member)
    
    # Добавляем обычного участника
    member_member = TeamUser(
        team_id=team.id,
        user_id=member_user.id
    )
    db_session.add(member_member)
    
    await db_session.commit()
    
    return team

@pytest_asyncio.fixture
async def test_ended_tasks(db_session: AsyncSession, test_team, manager_user, member_user):
    """Создаём тестовую задачу"""
    due_date = datetime.now(timezone.utc) + timedelta(days=7)
    tasks = []
    for _ in range(3):  # Создаём несколько задач
        number = random.randint(1,100)

        task = Task(
            title=f"Test Task {number}",
            description="Test Description",
            assignee=member_user.id,
            due_date=due_date,
            status=TaskStatusEnum.DONE,
            team_id=test_team.id
        )
        
        db_session.add(task)
        await db_session.commit()
        await db_session.refresh(task)
        
        # Создаём оценку для задачи
        evaluation = TaskRate(
            task_id=task.id,
            rate=random.choice(list(RateEnum)),
            rater=manager_user.id
        )
        db_session.add(evaluation)
        await db_session.commit()
        await db_session.refresh(task)
        
        tasks.append(task)
    
    return tasks

class TestGetMe:
    """Тесты для GET /api/v1/users/me"""
    
    @pytest.mark.asyncio
    async def test_get_me_success(self, client: AsyncClient, user_token, test_user):
        """Успешное получение информации о себе"""
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Проверяем структуру ответа
        assert "id" in data
        assert "username" in data
        assert "role" in data
        
        # Проверяем значения
        assert str(data["id"]) == str(test_user.id)
        assert data["username"] == test_user.email
        assert data["role"] == test_user.role.value
    
    @pytest.mark.asyncio
    async def test_get_me_without_auth(self, client: AsyncClient):
        """Попытка доступа без авторизации → 401"""
        response = await client.get("/api/v1/users/me")
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_me_with_invalid_token(self, client: AsyncClient):
        """Попытка доступа с невалидным токеном → 401"""
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_me_with_malformed_token(self, client: AsyncClient):
        """Попытка доступа с неправильно сформированным токеном → 401"""
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer not.a.jwt"}
        )
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_me_response_schema(self, client: AsyncClient, user_token):
        """Проверяем, что ответ соответствует ожидаемой схеме"""
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Все поля из ResponseUserMe
        assert isinstance(data["id"], str)  # UUID как строка
        assert isinstance(data["username"], str)
        assert isinstance(data["role"], str)
        
        # role должен быть одним из допустимых значений
        assert data["role"] in ["guest", "auth", "manager", "member"]

    @pytest.mark.asyncio
    async def test_get_tasks_summary_for_user(self, client: AsyncClient, member_token, test_ended_tasks: list[Task]):
        """Проверяем получение сводки оценок для пользователя"""
        response = await client.get(
            "/api/v1/users/evaluations",
            headers={"Authorization": f"Bearer {member_token}"}
        )
        
        assert response.status_code == 200
        data: list[dict] = response.json()
        
        # Проверяем, что ответ является списком
        assert isinstance(data, list)
        
        # Если есть данные, проверяем структуру элементов списка
        for summary in data:
            assert isinstance(summary["team_id"], str)
            assert isinstance(summary["rates"], list)
            
            
            # Проверяем, что average является строкой
            assert isinstance(summary["average"], (str))

            # Создаем переменную для проверки среднего значения
            check_average = 0
            
            # Проверяем структуру оценок
            for evaluation in summary["rates"]:
                assert "task_id" in evaluation
                assert "rate" in evaluation
                
                
                # Проверяем типы полей оценки
                assert isinstance(evaluation["task_id"], str)
                assert isinstance(evaluation["rate"], str)

                # поскольку мы знаем что данные валидны к этому моменту 
                # мы складываем преобразованное числовое значение для проверки среднего значения
                check_average += EVALUATION_MAP[evaluation["rate"]]

            # Вычисляем и преобразуем среднее значение для проверки в текстовое представление
            check_average = check_average / len(summary["rates"]) if summary["rates"] else None
            check_average = round(check_average, 2) if check_average is not None else None
            check_average = EVALUATION_MAP_INVERSED[int(check_average)] if check_average is not None else None

            # сверяем то что посчитал сервис и то что мы посчитали сами из полученных данных
            assert summary["average"] == check_average

            # поскольку мы знаем какие задачи были созданы в тесте, можем проверить что среднее значение совпадает с тем что мы посчитали из этих задач
            truly_average = 0
            
            for task in test_ended_tasks:
                # складываем так же как и раньше но уже из данных в БД, а не из ответа сервиса
                await task.awaitable_attrs.rate
                truly_average += EVALUATION_MAP[task.rate.rate.value]

            # вычисляем среднее значение и преобразуем его в текстовое представление
            truly_average = truly_average / len(test_ended_tasks) if test_ended_tasks else None
            truly_average = round(truly_average, 2) if truly_average is not None else None
            truly_average = EVALUATION_MAP_INVERSED[int(truly_average)] if truly_average is not None else None
            
            assert check_average == truly_average