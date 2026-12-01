"""
Быстрое создание менеджера из консоли.

Использование (из корня проекта):

    python -m scripts.create_manager manager4@example.com --name "Manager Four"

Если пароль не указан — он будет запрошен через getpass (без эха
и без попадания в shell history / `ps`).
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import hashlib
import secrets
import sys
import uuid

from sqlalchemy import select

from app.dependencies import get_pwd_manager
from app.models import RoleEnum, User, UserCredentials
from app.database import async_session_maker


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.sha256(salt + password.encode("utf-8")).digest()


async def create_manager(email: str, name: str, password: str) -> int:
    pdw_manager = get_pwd_manager()
    salt = pdw_manager.generate_salt()
    password_hash = pdw_manager.hash_password(password, salt)
    

    async with async_session_maker() as session:
        async with session.begin():
            existing = await session.scalar(
                select(User).where(User.email == email)
            )
            if existing is not None:
                print(
                    f"- Пользователь с email {email!r} уже существует "
                    f"(role={existing.role.value if hasattr(existing.role, 'value') else existing.role})",
                    file=sys.stderr,
                )
                return 1

            user = User(
                id=uuid.uuid4(),
                email=email,
                name=name,
                role=RoleEnum.MANAGER,
                is_active=True,
            )
            session.add(user)
            await session.flush()  # чтобы получить user.id

            session.add(
                UserCredentials(
                    user_id=user.id,
                    salt=salt,
                    password_hash=password_hash,
                    algorithm=pdw_manager._pwd_config.ALGORITHM,
                )
            )



    print(f"+ Менеджер создан: {name} <{email}> (id={user.id})")
    return 0


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="create_manager",
        description="Создать пользователя с ролью MANAGER и его credentials.",
    )
    parser.add_argument("email", help="email менеджера (уникальный)")
    parser.add_argument("-n", "--name", required=True, help="имя менеджера")
    parser.add_argument(
        "-p",
        "--password",
        help=(
            "пароль (не рекомендуется: попадёт в shell history и `ps`; "
            "лучше не указывать и ввести интерактивно)"
        ),
    )
    return parser.parse_args(argv)


async def _amain(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    password = args.password
    if not password:
        password = getpass.getpass("Пароль: ")
        if password != getpass.getpass("Повтори пароль: "):
            print("- Пароли не совпадают", file=sys.stderr)
            return 2

    if len(password) < 8:
        print("- Пароль короче 8 символов", file=sys.stderr)
        return 2

    return await create_manager(args.email, args.name, password)


def main() -> None:
    sys.exit(asyncio.run(_amain()))


if __name__ == "__main__":
    main()