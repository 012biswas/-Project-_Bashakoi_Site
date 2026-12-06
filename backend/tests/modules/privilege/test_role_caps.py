from app.modules.privilege.schemas import ROLE_CAPS, Cap


def test_listing_create_is_host_and_admin_only() -> None:
    assert Cap.LISTING_CREATE not in ROLE_CAPS["tenant"]
    assert Cap.LISTING_CREATE in ROLE_CAPS["host"]
    assert Cap.LISTING_CREATE in ROLE_CAPS["admin"]


def test_listing_browse_for_signed_in_roles() -> None:
    for role in ("tenant", "host", "admin"):
        assert Cap.LISTING_BROWSE in ROLE_CAPS[role]
