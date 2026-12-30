from app.auth import login


def test_unknown_user_cannot_log_in():
    assert login({}, "nobody", "anything") is False
