import pytest

from prospectsift.web.auth import LocalAuthStore


def test_owner_password_and_session_flow(tmp_path):
    store = LocalAuthStore(tmp_path / "auth.db")
    owner, organization = store.create_owner(
        "Acme Workspace", "Ada Owner", "ada@example.com", "secure-password"
    )

    assert organization.name == "Acme Workspace"
    assert owner.role == "owner"
    assert store.authenticate("ada@example.com", "wrong-password") is None
    assert store.authenticate("ADA@example.com", "secure-password") == owner

    token = store.create_session(owner.id)
    assert store.user_for_session(token) == owner
    store.delete_session(token)
    assert store.user_for_session(token) is None

    store.change_password(owner.id, "secure-password", "new-secure-password")
    assert store.authenticate(owner.email, "secure-password") is None
    assert store.authenticate(owner.email, "new-secure-password") is not None


def test_owner_can_create_members_and_update_workspace(tmp_path):
    store = LocalAuthStore(tmp_path / "auth.db")
    owner, organization = store.create_owner(
        "Acme", "Ada", "ada@example.com", "secure-password"
    )
    member = store.create_member(
        organization.id, "Grace", "grace@example.com", "another-password"
    )

    updated = store.update_organization(organization.id, "Acme Research")
    users = store.list_users(organization.id)

    assert updated.slug == "acme-research"
    assert [user.email for user in users] == [owner.email, member.email]
    with pytest.raises(ValueError, match="already exists"):
        store.create_member(organization.id, "Duplicate", owner.email, "third-password")

    updated_user = store.update_user(owner.id, owner.name, owner.email, "https://example.com/a.png")
    assert updated_user.avatar_url == "https://example.com/a.png"
    with pytest.raises(ValueError, match="HTTPS or local HTTP"):
        store.update_user(owner.id, owner.name, owner.email, "javascript:alert(1)")
    with pytest.raises(ValueError, match="HTTPS or local HTTP"):
        store.update_user(owner.id, owner.name, owner.email, "http://tracking.example/a.png")


@pytest.mark.parametrize("password", ["short", "x" * 129])
def test_password_length_is_validated(tmp_path, password):
    store = LocalAuthStore(tmp_path / "auth.db")

    with pytest.raises(ValueError, match="between 10 and 128"):
        store.create_owner("Acme", "Ada", "ada@example.com", password)
