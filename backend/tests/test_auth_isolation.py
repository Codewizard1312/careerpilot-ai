import uuid

import pytest

from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_unauthenticated_access_rejected(client):
    res = await client.get("/api/v1/profile")
    assert res.status_code == 401
    res2 = await client.get("/api/v1/conversations")
    assert res2.status_code == 401


@pytest.mark.asyncio
async def test_jwt_profile_onboarding_and_user_isolation(client):
    uid_a = str(uuid.uuid4())
    uid_b = str(uuid.uuid4())
    hdr_a = {"Authorization": f"Bearer {make_jwt(uid_a, 'alice@example.com', 'Alice')}"}
    hdr_b = {"Authorization": f"Bearer {make_jwt(uid_b, 'bob@example.com', 'Bob')}"}

    # Alice completes onboarding
    pref_res = await client.patch(
        "/api/v1/preferences",
        headers=hdr_a,
        json={
            "education": "B.Tech CSE",
            "graduation_year": 2027,
            "experience_level": "student",
            "preferred_roles": ["AI Engineering Intern"],
            "preferred_locations": ["Bengaluru", "Remote"],
            "work_modes": ["remote"],
            "min_expected_salary": 25000,
            "skills": ["Python", "FastAPI", "LLM"],
            "onboarding_completed": True,
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["onboarding_completed"] is True
    assert set(pref_res.json()["skills"]) == {"Python", "FastAPI", "LLM"}

    # Bob cannot see Alice's skills or conversations
    bob_pref = await client.get("/api/v1/preferences", headers=hdr_b)
    assert bob_pref.status_code == 200
    assert bob_pref.json()["skills"] == []
    assert bob_pref.json()["onboarding_completed"] is False

    # Alice creates a conversation; Bob gets 404 on Alice's conversation
    chat_a = await client.post(
        "/api/v1/chat",
        headers=hdr_a,
        json={"message": "Find remote AI internships"},
    )
    assert chat_a.status_code == 200
    conv_id = chat_a.json()["conversation_id"]

    bob_get = await client.get(f"/api/v1/conversations/{conv_id}", headers=hdr_b)
    assert bob_get.status_code == 404

    # Export and delete Alice's account
    exp = await client.get("/api/v1/account/export", headers=hdr_a)
    assert exp.status_code == 200
    assert exp.json()["profile"]["email"] == "alice@example.com"
    assert len(exp.json()["conversations"]) >= 1

    # Non-admin denied /admin/evaluations
    adm_denied = await client.get("/api/v1/admin/evaluations", headers=hdr_a)
    assert adm_denied.status_code == 403

    # Admin allowed
    admin_hdr = {"Authorization": f"Bearer {make_jwt(str(uuid.uuid4()), 'admin@careerpilot.test', 'Admin')}"}
    adm_ok = await client.get("/api/v1/admin/evaluations", headers=admin_hdr)
    assert adm_ok.status_code == 200

    # Delete account
    del_res = await client.delete("/api/v1/account", headers=hdr_a)
    assert del_res.status_code == 200
