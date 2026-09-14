import pytest
from fastapi import HTTPException

from app.dependencies import (
    admin_required,
    candidate_required,
    employer_required,
)
from app.models import User, UserRole


@pytest.mark.parametrize(
    ("role_dependency", "role"),
    [
        (candidate_required, UserRole.CANDIDATE.value),
        (employer_required, UserRole.EMPLOYER.value),
        (admin_required, UserRole.ADMIN.value),
    ],
)
def test_matching_role_is_allowed(role_dependency, role):
    user = User(
        email="user@example.com",
        hashed_password="hashed-password",
        role=role,
    )

    assert role_dependency(user) is user


def test_wrong_role_is_forbidden():
    candidate = User(
        email="candidate@example.com",
        hashed_password="hashed-password",
        role=UserRole.CANDIDATE.value,
    )

    with pytest.raises(HTTPException) as error:
        employer_required(candidate)

    assert error.value.status_code == 403
    assert error.value.detail == "Bạn không có quyền thực hiện thao tác này"