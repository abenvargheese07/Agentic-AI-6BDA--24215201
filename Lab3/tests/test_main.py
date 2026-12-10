"""Pytest suite for the Student Performance Analysis FastAPI service."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient

# Allow running `pytest` from either Lab3/ or Lab3/tests/ without extra config.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import main  # noqa: E402
from main import DEFAULT_DATA_PATH, _load_dataset, app  # noqa: E402


def test_root_welcome_lists_endpoints() -> None:
    """GET / should return a welcome message listing main API endpoints."""
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "Student Performance Analysis API" in data["message"]
        for key in (
            "GET /students",
            "GET /students/{student_id}",
            "GET /analysis/summary",
            "GET /analysis/missing-values",
            "POST /analysis/outliers",
            "POST /analysis/performance",
        ):
            assert key in data["endpoints"]


def test_list_students_valid_and_filters() -> None:
    """GET /students should return 100 students and support limit and min_score."""
    with TestClient(app) as client:
        all_resp = client.get("/students")
        assert all_resp.status_code == 200
        all_data = all_resp.json()
        assert all_data["total_matched"] == 100
        assert all_data["returned"] == 100

        limited_resp = client.get("/students", params={"limit": 5})
        assert limited_resp.status_code == 200
        limited_data = limited_resp.json()
        assert limited_data["total_matched"] == 100
        assert limited_data["returned"] == 5
        assert len(limited_data["students"]) == 5

        filtered_resp = client.get("/students", params={"min_score": 82, "limit": 10})
        assert filtered_resp.status_code == 200
        filtered_data = filtered_resp.json()
        assert filtered_data["returned"] <= 10
        assert filtered_data["total_matched"] >= filtered_data["returned"]
        for student in filtered_data["students"]:
            assert student["average_score"] >= 82


def test_list_students_invalid_query_params() -> None:
    """GET /students should reject invalid limit or min_score values with 422."""
    with TestClient(app) as client:
        assert client.get("/students", params={"limit": 0}).status_code == 422
        assert client.get("/students", params={"limit": -3}).status_code == 422
        assert client.get("/students", params={"min_score": -1}).status_code == 422
        assert client.get("/students", params={"min_score": 101}).status_code == 422


def test_get_student_valid_and_404() -> None:
    """GET /students/{student_id} should return a matching student or 404."""
    with TestClient(app) as client:
        ok_resp = client.get("/students/S001")
        assert ok_resp.status_code == 200
        assert ok_resp.json()["student_id"] == "S001"

        case_resp = client.get("/students/s001")
        assert case_resp.status_code == 200
        assert case_resp.json()["student_id"] == "S001"

        missing_resp = client.get("/students/S999")
        assert missing_resp.status_code == 404
        assert "not found" in missing_resp.json()["detail"].lower()


def test_analysis_summary_valid() -> None:
    """GET /analysis/summary should return mean, median, std, min, and max for numeric columns."""
    with TestClient(app) as client:
        resp = client.get("/analysis/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_rows"] == 100
        for col in (
            "attendance_percent",
            "study_hours_per_week",
            "math_score",
            "science_score",
            "english_score",
        ):
            stats = data["numeric_summary"][col]
            assert set(stats.keys()) == {"count", "mean", "median", "std", "min", "max"}
            assert stats["min"] <= stats["median"] <= stats["max"]
            assert stats["std"] > 0


def test_analysis_missing_values_valid() -> None:
    """GET /analysis/missing-values should report 5% missing counts in seeded columns."""
    with TestClient(app) as client:
        resp = client.get("/analysis/missing-values")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_rows"] == 100
        assert data["total_missing_values"] == 20
        assert data["columns"]["attendance_percent"] == {
            "missing_count": 5,
            "missing_percent": 5.0,
        }
        assert data["columns"]["student_id"] == {
            "missing_count": 0,
            "missing_percent": 0.0,
        }


def test_analysis_outliers_valid_iqr_and_zscore() -> None:
    """POST /analysis/outliers should detect planted outliers using both IQR and Z-score."""
    with TestClient(app) as client:
        iqr_resp = client.post(
            "/analysis/outliers",
            json={"column": "attendance_percent", "method": "iqr"},
        )
        assert iqr_resp.status_code == 200
        iqr_data = iqr_resp.json()
        assert iqr_data["method"] == "iqr"
        assert {"q1", "q3", "iqr", "lower_bound", "upper_bound"} <= set(iqr_data["thresholds"])
        iqr_ids = {item["student_id"] for item in iqr_data["outliers"]}
        assert {"S015", "S042"} <= iqr_ids

        z_resp = client.post(
            "/analysis/outliers",
            json={"column": "study_hours_per_week", "method": "ZSCORE"},
        )
        assert z_resp.status_code == 200
        z_data = z_resp.json()
        assert z_data["method"] == "zscore"
        assert {"mean", "std", "z_threshold", "lower_bound", "upper_bound"} <= set(
            z_data["thresholds"]
        )
        z_ids = {item["student_id"] for item in z_data["outliers"]}
        assert {"S027", "S073"} <= z_ids
        assert all(item["z_score"] is not None for item in z_data["outliers"])


def test_analysis_outliers_invalid_inputs() -> None:
    """POST /analysis/outliers should return clear 400/422 errors for bad columns or methods."""
    with TestClient(app) as client:
        unknown_col = client.post(
            "/analysis/outliers",
            json={"column": "non_existent_col", "method": "iqr"},
        )
        assert unknown_col.status_code == 400
        assert "Unknown column" in unknown_col.json()["detail"]
        assert "math_score" in unknown_col.json()["detail"]

        text_col = client.post(
            "/analysis/outliers",
            json={"column": "name", "method": "iqr"},
        )
        assert text_col.status_code == 400
        assert "not numeric" in text_col.json()["detail"]

        bad_method = client.post(
            "/analysis/outliers",
            json={"column": "math_score", "method": "invalid_method"},
        )
        assert bad_method.status_code == 422

        empty_col = client.post(
            "/analysis/outliers",
            json={"column": "   ", "method": "iqr"},
        )
        assert empty_col.status_code == 422


def test_analysis_performance_categories_and_validation() -> None:
    """POST /analysis/performance should classify valid inputs and reject out-of-range fields."""
    with TestClient(app) as client:
        excellent = client.post(
            "/analysis/performance",
            json={
                "attendance_percent": 94,
                "study_hours_per_week": 20,
                "math_score": 90,
                "science_score": 88,
                "english_score": 92,
            },
        )
        assert excellent.status_code == 200
        assert excellent.json()["category"] == "Excellent"
        assert excellent.json()["average_score"] == 90.0

        good = client.post(
            "/analysis/performance",
            json={
                "attendance_percent": 80,
                "study_hours_per_week": 12,
                "math_score": 75,
                "science_score": 74,
                "english_score": 76,
            },
        )
        assert good.status_code == 200
        assert good.json()["category"] == "Good"

        average = client.post(
            "/analysis/performance",
            json={
                "attendance_percent": 65,
                "study_hours_per_week": 8,
                "math_score": 55,
                "science_score": 58,
                "english_score": 52,
            },
        )
        assert average.status_code == 200
        assert average.json()["category"] == "Average"

        at_risk = client.post(
            "/analysis/performance",
            json={
                "attendance_percent": 40,
                "study_hours_per_week": 3,
                "math_score": 60,
                "science_score": 62,
                "english_score": 58,
            },
        )
        assert at_risk.status_code == 200
        assert at_risk.json()["category"] == "At Risk"

        # Invalid ranges must trigger 422 Pydantic validation errors.
        for bad_payload in (
            {
                "attendance_percent": 105,
                "study_hours_per_week": 10,
                "math_score": 70,
                "science_score": 70,
                "english_score": 70,
            },
            {
                "attendance_percent": 80,
                "study_hours_per_week": -1,
                "math_score": 70,
                "science_score": 70,
                "english_score": 70,
            },
            {
                "attendance_percent": 80,
                "study_hours_per_week": 10,
                "math_score": 110,
                "science_score": 70,
                "english_score": 70,
            },
        ):
            assert client.post("/analysis/performance", json=bad_payload).status_code == 422


def test_missing_csv_handled_gracefully_without_crashing(tmp_path: Path) -> None:
    """Missing CSV at startup should yield a clear 503 error instead of crashing the app."""
    missing_csv = tmp_path / "missing_students.csv"
    with TestClient(app) as client:
        _load_dataset(app, missing_csv)
        try:
            resp = client.get("/students")
            assert resp.status_code == 503
            assert "not found" in resp.json()["detail"].lower()
            # Root welcome endpoint should still remain reachable.
            assert client.get("/").status_code == 200
        finally:
            _load_dataset(app, DEFAULT_DATA_PATH)


def test_source_csv_is_never_modified() -> None:
    """Running analysis endpoints should leave data/students.csv untouched."""
    before = DEFAULT_DATA_PATH.read_bytes()
    with TestClient(app) as client:
        client.get("/students")
        client.get("/analysis/summary")
        client.get("/analysis/missing-values")
        client.post("/analysis/outliers", json={"column": "math_score", "method": "iqr"})
    after = DEFAULT_DATA_PATH.read_bytes()
    assert before == after
