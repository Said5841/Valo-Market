from pathlib import Path

import pytest

import config
from user_manager import UserManager


@pytest.fixture()
def manager(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> UserManager:
    monkeypatch.setattr(config, "AUTHORIZED_CHAT_ID", 0)
    return UserManager(db_path=tmp_path / "test_users.db")


def test_register_update_and_get_user(manager: UserManager) -> None:
    assert manager.get_user(101) is None

    created = manager.register_or_update_user(101, username="alice", first_name="Alice")
    assert created.chat_id == 101
    assert created.username == "alice"
    assert created.first_name == "Alice"
    assert created.shard == "eu"
    assert created.daily_notify is True
    assert created.language == "tr"

    updated = manager.register_or_update_user(101, username="alice_new")
    assert updated.username == "alice_new"
    assert updated.first_name == "Alice"


def test_update_riot_info_and_unlink(manager: UserManager) -> None:
    manager.register_or_update_user(202, username="bob")
    manager.update_riot_info(202, riot_name="Bob#EUW", shard="eu")

    user = manager.get_user(202)
    assert user is not None
    assert user.riot_name == "Bob#EUW"
    assert user.shard == "eu"

    manager.unlink_riot(202)
    unlinked = manager.get_user(202)
    assert unlinked is not None
    assert unlinked.riot_name is None


def test_set_user_language(manager: UserManager) -> None:
    manager.register_or_update_user(303, username="carol")
    manager.set_user_language(303, "en")

    user = manager.get_user(303)
    assert user is not None
    assert user.language == "en"


def test_toggle_daily_notify_persists(manager: UserManager) -> None:
    manager.register_or_update_user(404, username="dave")
    assert manager.get_user(404).daily_notify is True

    state_after_first_toggle = manager.toggle_daily_notify(404)
    assert state_after_first_toggle is False
    assert manager.get_user(404).daily_notify is False

    state_after_second_toggle = manager.toggle_daily_notify(404)
    assert state_after_second_toggle is True
    assert manager.get_user(404).daily_notify is True


def test_get_all_users_and_active_users(manager: UserManager) -> None:
    manager.register_or_update_user(1, username="u1")
    manager.register_or_update_user(2, username="u2")
    manager.toggle_daily_notify(2)

    all_users = manager.get_all_users()
    active_users = manager.get_all_active_users()

    assert {u.chat_id for u in all_users} == {1, 2}
    assert {u.chat_id for u in active_users} == {1}


def test_delete_user(manager: UserManager) -> None:
    manager.register_or_update_user(505, username="eve")
    assert manager.get_user(505) is not None

    manager.delete_user(505)
    assert manager.get_user(505) is None
