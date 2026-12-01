"""seed default managers

Revision ID: 20241201_0001_seed_managers
Revises: <поставь свой предыдущий head>
Create Date: 2024-12-01

Создаёт 3 пользователей с ролью "manager" и их credentials.
Пароли (сохрани в надёжном месте, после запуска их стоит сменить):

    manager1@example.com : ManagerPass1!
    manager2@example.com : ManagerPass2!
    manager3@example.com : ManagerPass3!

ВНИМАНИЕ:
- Предполагается, что у `users` / `user_credentials` есть колонки
  created_at / updated_at с server_default=func.now(), если нет — добавь их
  в `users_table` / `creds_table` и передавай значения.
- Хэширование имитирует логику приложения: sha256(salt + password).
  Если в проде используется другой алгоритм — подставь свой helper.
"""

import hashlib
import os
import secrets
import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.dependencies import get_pwd_manager
from app.models import RoleEnum


# revision identifiers, used by Alembic.
revision = "20241201_0001_seed_managers"
down_revision = 'e86b6e8edd51'
branch_labels = None
depends_on = None


# (email, name, password)
MANAGERS: list[tuple[str, str, str]] = [
    (os.getenv("SEED_MANAGER1_EMAIL", "manager1@example.com"), "Manager One", os.getenv("SEED_MANAGER1_PASSWORD", "ManagerPass1!")),
    (os.getenv("SEED_MANAGER2_EMAIL", "manager2@example.com"), "Manager Two", os.getenv("SEED_MANAGER2_PASSWORD", "ManagerPass2!")),
    (os.getenv("SEED_MANAGER3_EMAIL", "manager3@example.com"), "Manager Three", os.getenv("SEED_MANAGER3_PASSWORD", "ManagerPass3!")),
]


# ---------------------------------------------------------------- helpers

users_table = sa.table(
    "users",
    sa.column("id", postgresql.UUID(as_uuid=True)),
    sa.column("email", sa.String),
    sa.column("name", sa.String),
    sa.column("role", postgresql.ENUM(
            "GUEST", "AUTH", "MANAGER", "MEMBER",
            name="user_role_enum",
            create_type=False,
        )),
    sa.column("is_active", sa.Boolean),
)

creds_table = sa.table(
    "user_credentials",
    sa.column("user_id", postgresql.UUID(as_uuid=True)),
    sa.column("salt", sa.LargeBinary),        
    sa.column("password_hash", sa.LargeBinary),
    sa.column("algorithm", sa.String),
)


# ---------------------------------------------------------------- upgrade

def upgrade() -> None:
    bind = op.get_bind()

    for email, name, password in MANAGERS:
        pwd_manager = get_pwd_manager()
        salt = pwd_manager.generate_salt()
        password_hash = pwd_manager.hash_password(password, salt)

        # 1) вставляем пользователя (или ничего не делаем, если уже есть)
        bind.execute(
            postgresql.insert(users_table)
            .values(
                id=uuid.uuid4(),
                email=email,
                name=name,
                role=RoleEnum.MANAGER.name,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=[users_table.c.email])
        )

        # 2) достаём фактический id (может быть старый, если email уже был)
        user_id = bind.execute(
            sa.select(users_table.c.id).where(users_table.c.email == email)
        ).scalar_one()

        # 3) вставляем credentials
        bind.execute(
            postgresql.insert(creds_table)
            .values(
                user_id=user_id,
                salt=salt,
                password_hash=password_hash,
                algorithm="sha256",
            )
            .on_conflict_do_nothing(index_elements=[creds_table.c.user_id])
        )


# ---------------------------------------------------------------- downgrade

def downgrade() -> None:
    bind = op.get_bind()
    emails = [m[0] for m in MANAGERS]

    # удаляем именно тех, кого сеяли; credentials уйдут каскадом
    # (в модели ForeignKey(ondelete="CASCADE"))
    bind.execute(
        sa.delete(users_table).where(users_table.c.email.in_(emails))
    )