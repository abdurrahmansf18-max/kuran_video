from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from scripts.validate_quran import validate

client = TestClient(app)


def test_root_and_health():
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["version"] == "1.0.0"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "ok"}


def test_surahs_list_ordered_and_complete():
    res = client.get("/api/surahs")
    assert res.status_code == 200
    surahs = res.json()
    assert len(surahs) == 114
    assert [s["id"] for s in surahs] == list(range(1, 115))


def test_surah_detail_and_not_found():
    res = client.get("/api/surahs/1")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 1
    assert len(data["ayahs"]) == 7

    missing = client.get("/api/surahs/999")
    assert missing.status_code == 404


def test_ayah_detail_and_audio_redirect():
    surah = client.get("/api/surahs/1").json()
    first_ayah_id = surah["ayahs"][0]["id"]

    res = client.get(f"/api/ayahs/{first_ayah_id}")
    assert res.status_code == 200
    assert res.json()["surah_id"] == 1

    audio_res = client.get(f"/api/ayahs/{first_ayah_id}/audio", follow_redirects=False)
    assert audio_res.status_code in (200, 307)

    download_res = client.get(f"/api/download/ayah/{first_ayah_id}", follow_redirects=False)
    assert download_res.status_code in (200, 307)


def test_search_routes_and_whitespace_guard():
    res_no_slash = client.get("/api/search", params={"q": "Fatiha"})
    assert res_no_slash.status_code == 200
    assert res_no_slash.json()["total"] >= 1

    res_blank = client.get("/api/search", params={"q": "   "})
    assert res_blank.status_code == 200
    assert res_blank.json()["total"] == 0


def test_extraction_validation_and_path_traversal_blocked():
    empty_url = client.post("/api/extraction/from-url", json={"url": "   "})
    assert empty_url.status_code == 400

    empty_custom = client.post(
        "/api/extraction/custom",
        data={"surah": "1", "start": "1", "end": "1"},
    )
    assert empty_custom.status_code == 400

    traversal_download = client.get("/api/extraction/download/..%2Fmain.py")
    assert traversal_download.status_code in (400, 404)

    traversal_delete = client.delete("/api/extraction/..%2Fmain.py")
    assert traversal_delete.status_code in (400, 404)

    traversal_custom = client.post(
        "/api/extraction/custom",
        data={"surah": "1", "start": "1", "end": "1", "filename": "../../app/main.py"},
    )
    assert traversal_custom.status_code == 400


def test_quran_database_integrity():
    db = SessionLocal()
    try:
        report = validate(db)
    finally:
        db.close()

    assert report["summary"]["fail"] == 0
    assert report["summary"]["overall"] == "PASS"
