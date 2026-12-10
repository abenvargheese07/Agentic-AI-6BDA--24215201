"""FastAPI service for local student performance analysis (University Lab)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Path as FastAPIPath, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

# Path to the source CSV file; loaded once at startup and never modified.
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = BASE_DIR / "data" / "students.csv"

SUBJECT_COLUMNS = ("math_score", "science_score", "english_score")
NUMERIC_COLUMNS = (
    "attendance_percent",
    "study_hours_per_week",
    "math_score",
    "science_score",
    "english_score",
)
EXPECTED_COLUMNS = (
    "student_id",
    "name",
    "gender",
    "attendance_percent",
    "study_hours_per_week",
    "math_score",
    "science_score",
    "english_score",
    "final_grade",
)


# ---------------------------------------------------------------------------
# Pydantic Request & Response Models (Validation + Swagger UI Examples)
# ---------------------------------------------------------------------------


class WelcomeResponse(BaseModel):
    """Root welcome payload listing the available API endpoints."""

    message: str
    docs_url: str
    endpoints: dict[str, str]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Welcome to the Student Performance Analysis API.",
                "docs_url": "/docs",
                "endpoints": {
                    "GET /students": "List students with optional limit and min_score filters",
                    "GET /students/{student_id}": "Fetch a single student by student_id",
                    "GET /analysis/summary": "Descriptive statistics for numeric columns",
                    "GET /analysis/missing-values": "Missing value counts and percentages per column",
                    "POST /analysis/outliers": "Detect numeric outliers using IQR or Z-score",
                    "POST /analysis/performance": "Compute average score and performance category",
                },
            }
        }
    )


class StudentRecord(BaseModel):
    """Represents one student row, converting CSV missing values to JSON null."""

    student_id: str
    name: str
    gender: str
    attendance_percent: float | None = Field(default=None, ge=0, le=100)
    study_hours_per_week: float | None = Field(default=None, ge=0)
    math_score: float | None = Field(default=None, ge=0, le=100)
    science_score: float | None = Field(default=None, ge=0, le=100)
    english_score: float | None = Field(default=None, ge=0, le=100)
    final_grade: str
    average_score: float | None = Field(default=None, ge=0, le=100)


class StudentsListResponse(BaseModel):
    """Paginated/filtered list of student records."""

    total_matched: int
    returned: int
    students: list[StudentRecord]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_matched": 1,
                "returned": 1,
                "students": [
                    {
                        "student_id": "S001",
                        "name": "Aarohi Nair",
                        "gender": "Female",
                        "attendance_percent": 86.3,
                        "study_hours_per_week": 11.3,
                        "math_score": 83.1,
                        "science_score": 83.9,
                        "english_score": 61.4,
                        "final_grade": "B",
                        "average_score": 76.13,
                    }
                ],
            }
        }
    )


class ColumnSummary(BaseModel):
    """Descriptive statistics for a single numeric column."""

    count: int
    mean: float | None
    median: float | None
    std: float | None
    min: float | None
    max: float | None


class SummaryResponse(BaseModel):
    """Descriptive statistics across all numeric columns in the dataset."""

    total_rows: int
    numeric_summary: dict[str, ColumnSummary]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_rows": 100,
                "numeric_summary": {
                    "math_score": {
                        "count": 95,
                        "mean": 74.8,
                        "median": 75.5,
                        "std": 11.9,
                        "min": 8.0,
                        "max": 98.0,
                    }
                },
            }
        }
    )


class ColumnMissingInfo(BaseModel):
    """Missing value count and percentage for one column."""

    missing_count: int
    missing_percent: float


class MissingValuesResponse(BaseModel):
    """Missing-value breakdown for every column in the dataset."""

    total_rows: int
    total_missing_values: int
    columns: dict[str, ColumnMissingInfo]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_rows": 100,
                "total_missing_values": 20,
                "columns": {
                    "student_id": {"missing_count": 0, "missing_percent": 0.0},
                    "attendance_percent": {"missing_count": 5, "missing_percent": 5.0},
                },
            }
        }
    )


class OutlierRequest(BaseModel):
    """Input payload specifying which numeric column and outlier method to run."""

    column: str = Field(..., min_length=1, description="Numeric column name to inspect.")
    method: Literal["iqr", "zscore"] = Field(
        default="iqr",
        description="Outlier detection rule: 'iqr' (1.5*IQR fence) or 'zscore' (|z| > 3.0).",
    )

    model_config = ConfigDict(
        json_schema_extra={"example": {"column": "attendance_percent", "method": "iqr"}}
    )

    @field_validator("column", mode="before")
    @classmethod
    def clean_column_name(cls, value: object) -> str:
        """Trim extra whitespace and ensure column name is non-empty."""
        if not isinstance(value, str):
            raise ValueError("column must be a string.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("column must not be empty.")
        return cleaned

    @field_validator("method", mode="before")
    @classmethod
    def normalize_method(cls, value: object) -> str:
        """Allow case-insensitive method input ('IQR' -> 'iqr') before Literal check."""
        if isinstance(value, str):
            return value.strip().lower()
        return value


class OutlierItem(BaseModel):
    """Single flagged outlier student record."""

    student_id: str
    name: str
    value: float
    z_score: float | None = None


class OutlierResponse(BaseModel):
    """Detected outliers together with the exact thresholds applied."""

    column: str
    method: Literal["iqr", "zscore"]
    outlier_count: int
    thresholds: dict[str, float]
    outliers: list[OutlierItem]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "column": "attendance_percent",
                "method": "iqr",
                "outlier_count": 2,
                "thresholds": {
                    "q1": 78.5,
                    "q3": 89.2,
                    "iqr": 10.7,
                    "lower_bound": 62.45,
                    "upper_bound": 105.25,
                },
                "outliers": [
                    {"student_id": "S015", "name": "Priya Verma", "value": 12.0, "z_score": None}
                ],
            }
        }
    )


class PerformanceRequest(BaseModel):
    """Student metrics validated before computing average score and risk category."""

    attendance_percent: float = Field(..., ge=0, le=100, description="Attendance percentage (0–100).")
    study_hours_per_week: float = Field(..., ge=0, description="Weekly study hours (>= 0).")
    math_score: float = Field(..., ge=0, le=100, description="Math score (0–100).")
    science_score: float = Field(..., ge=0, le=100, description="Science score (0–100).")
    english_score: float = Field(..., ge=0, le=100, description="English score (0–100).")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "attendance_percent": 88.0,
                "study_hours_per_week": 16.0,
                "math_score": 84.0,
                "science_score": 80.0,
                "english_score": 79.0,
            }
        }
    )


class PerformanceResponse(BaseModel):
    """Calculated average, performance tier, and short viva-friendly explanation."""

    average_score: float
    category: Literal["Excellent", "Good", "Average", "At Risk"]
    explanation: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "average_score": 81.0,
                "category": "Good",
                "explanation": "Average score is 81.0% with 88.0% attendance and 16.0 study hrs/week, showing solid academic standing.",
            }
        }
    )


# ---------------------------------------------------------------------------
# Dataset Loading & Helper Functions
# ---------------------------------------------------------------------------


def _load_dataset(app_instance: FastAPI, data_path: Path | None = None) -> None:
    """Load the CSV dataset once into app.state without crashing if the file is missing."""
    target_path = data_path or getattr(app_instance.state, "data_path", DEFAULT_DATA_PATH)
    app_instance.state.data_path = target_path

    if not target_path.is_file():
        app_instance.state.students_df = None
        app_instance.state.data_error = (
            f"Student dataset not found at '{target_path}'. Ensure data/students.csv exists."
        )
        return

    try:
        df = pd.read_csv(target_path)
    except Exception as exc:
        app_instance.state.students_df = None
        app_instance.state.data_error = f"Failed to read student dataset: {exc}"
        return

    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        app_instance.state.students_df = None
        app_instance.state.data_error = (
            f"Dataset is missing required columns: {', '.join(missing_cols)}"
        )
        return

    app_instance.state.students_df = df
    app_instance.state.data_error = None


def get_students_df(request: Request) -> pd.DataFrame:
    """Retrieve the cached DataFrame from app.state or raise a clear 503 error if missing."""
    if not hasattr(request.app.state, "students_df"):
        _load_dataset(request.app)

    df = request.app.state.students_df
    if df is None:
        detail = getattr(request.app.state, "data_error", None) or "Student dataset is unavailable."
        raise HTTPException(status_code=503, detail=detail)
    return df


def _clean_float(value: object, decimals: int = 2) -> float | None:
    """Convert NaN/NA values to None so FastAPI never fails JSON serialization."""
    if value is None or pd.isna(value):
        return None
    return round(float(value), decimals)


def _compute_average_score(row: pd.Series) -> float | None:
    """Compute the mean of available subject scores, ignoring missing subjects."""
    scores = [float(row[col]) for col in SUBJECT_COLUMNS if pd.notna(row[col])]
    if not scores:
        return None
    return round(sum(scores) / len(scores), 2)


def _row_to_student(row: pd.Series) -> StudentRecord:
    """Map one DataFrame row into a validated StudentRecord."""
    return StudentRecord(
        student_id=str(row["student_id"]),
        name=str(row["name"]),
        gender=str(row["gender"]),
        attendance_percent=_clean_float(row["attendance_percent"]),
        study_hours_per_week=_clean_float(row["study_hours_per_week"]),
        math_score=_clean_float(row["math_score"]),
        science_score=_clean_float(row["science_score"]),
        english_score=_clean_float(row["english_score"]),
        final_grade=str(row["final_grade"]),
        average_score=_compute_average_score(row),
    )


# ---------------------------------------------------------------------------
# FastAPI App Initialization with Lifespan Startup Hook
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    """Load data/students.csv once when the API server starts up."""
    _load_dataset(app_instance)
    yield


OPENAPI_TAGS = [
    {"name": "General", "description": "Service welcome message and endpoint directory."},
    {"name": "Students", "description": "Browse and filter student records loaded from CSV."},
    {"name": "Analysis", "description": "Statistical summaries, missing-data audit, outliers, and performance scoring."},
]

app = FastAPI(
    title="Student Performance Analysis API",
    description=(
        "Local FastAPI service for exploring synthetic student academic records, "
        "auditing missing values, detecting outliers (IQR / Z-score), and categorizing performance."
    ),
    version="1.0.0",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------


@app.get(
    "/",
    tags=["General"],
    summary="Service welcome and endpoint index",
    response_model=WelcomeResponse,
)
def read_root() -> WelcomeResponse:
    """Return a welcome message and a directory of main API endpoints."""
    return WelcomeResponse(
        message="Welcome to the Student Performance Analysis API.",
        docs_url="/docs",
        endpoints={
            "GET /students": "List students with optional limit and min_score filters",
            "GET /students/{student_id}": "Fetch a single student by student_id",
            "GET /analysis/summary": "Descriptive statistics for numeric columns",
            "GET /analysis/missing-values": "Missing value counts and percentages per column",
            "POST /analysis/outliers": "Detect numeric outliers using IQR or Z-score",
            "POST /analysis/performance": "Compute average score and performance category",
        },
    )


@app.get(
    "/students",
    tags=["Students"],
    summary="List students with optional filtering",
    response_model=StudentsListResponse,
)
def list_students(
    request: Request,
    limit: int | None = Query(
        default=None,
        ge=1,
        le=500,
        description="Maximum number of student records to return (1–500).",
    ),
    min_score: float | None = Query(
        default=None,
        ge=0,
        le=100,
        description="Minimum average subject score across math, science, and english (0–100).",
    ),
) -> StudentsListResponse:
    """Return all students, optionally filtered by minimum average score and capped by limit."""
    df = get_students_df(request)

    # Convert rows once and apply min_score filter cleanly on non-missing subject averages.
    students = [_row_to_student(row) for _, row in df.iterrows()]
    if min_score is not None:
        students = [
            s for s in students if s.average_score is not None and s.average_score >= min_score
        ]

    total_matched = len(students)
    if limit is not None:
        students = students[:limit]

    return StudentsListResponse(
        total_matched=total_matched,
        returned=len(students),
        students=students,
    )


@app.get(
    "/students/{student_id}",
    tags=["Students"],
    summary="Get one student by ID",
    response_model=StudentRecord,
    responses={
        404: {
            "description": "Student not found",
            "content": {
                "application/json": {"example": {"detail": "Student with ID 'S999' was not found."}}
            },
        }
    },
)
def get_student(
    request: Request,
    student_id: str = FastAPIPath(
        ...,
        description="Student ID to look up (case-insensitive, e.g., S001).",
        openapi_examples={
            "valid_student": {"summary": "Valid student (S001)", "value": "S001"},
            "missing_student": {"summary": "Unknown student (404 test)", "value": "S999"},
        },
    ),
) -> StudentRecord:
    """Look up a single student by student_id (case-insensitive) or raise 404."""
    df = get_students_df(request)
    target_id = student_id.strip().upper()

    matches = df[df["student_id"].astype(str).str.upper() == target_id]
    if matches.empty:
        raise HTTPException(
            status_code=404,
            detail=f"Student with ID '{student_id}' was not found.",
        )
    return _row_to_student(matches.iloc[0])


@app.get(
    "/analysis/summary",
    tags=["Analysis"],
    summary="Descriptive statistics for numeric columns",
    response_model=SummaryResponse,
)
def analysis_summary(request: Request) -> SummaryResponse:
    """Compute count, mean, median, std, min, and max for every numeric column."""
    df = get_students_df(request)
    summary: dict[str, ColumnSummary] = {}

    for col in NUMERIC_COLUMNS:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        summary[col] = ColumnSummary(
            count=int(len(series)),
            mean=_clean_float(series.mean()) if len(series) > 0 else None,
            median=_clean_float(series.median()) if len(series) > 0 else None,
            std=_clean_float(series.std(ddof=1)) if len(series) > 1 else None,
            min=_clean_float(series.min()) if len(series) > 0 else None,
            max=_clean_float(series.max()) if len(series) > 0 else None,
        )

    return SummaryResponse(total_rows=int(len(df)), numeric_summary=summary)


@app.get(
    "/analysis/missing-values",
    tags=["Analysis"],
    summary="Missing value counts and percentages per column",
    response_model=MissingValuesResponse,
)
def analysis_missing_values(request: Request) -> MissingValuesResponse:
    """Report how many values are missing (count and %) in every column of the dataset."""
    df = get_students_df(request)
    total_rows = int(len(df))
    columns_info: dict[str, ColumnMissingInfo] = {}
    total_missing = 0

    for col in df.columns:
        missing_count = int(df[col].isna().sum())
        total_missing += missing_count
        missing_pct = round((missing_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
        columns_info[col] = ColumnMissingInfo(
            missing_count=missing_count,
            missing_percent=missing_pct,
        )

    return MissingValuesResponse(
        total_rows=total_rows,
        total_missing_values=total_missing,
        columns=columns_info,
    )


@app.post(
    "/analysis/outliers",
    tags=["Analysis"],
    summary="Detect outliers using IQR or Z-score",
    response_model=OutlierResponse,
    responses={
        400: {
            "description": "Unknown or non-numeric column name",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Unknown column 'age'. Available numeric columns: attendance_percent, study_hours_per_week, math_score, science_score, english_score."
                    }
                }
            },
        }
    },
)
def detect_outliers(payload: OutlierRequest, request: Request) -> OutlierResponse:
    """Detect outliers in a numeric column using either IQR fences or 3-sigma Z-score."""
    df = get_students_df(request)
    col = payload.column

    # Give clear, helpful errors for unknown or non-numeric columns.
    if col not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unknown column '{col}'. Available numeric columns: "
                f"{', '.join(NUMERIC_COLUMNS)}."
            ),
        )
    if col not in NUMERIC_COLUMNS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Column '{col}' is not numeric and cannot be analyzed for outliers. "
                f"Choose one of: {', '.join(NUMERIC_COLUMNS)}."
            ),
        )

    valid_rows = df[df[col].notna()].copy()
    series = pd.to_numeric(valid_rows[col], errors="coerce")
    valid_rows = valid_rows[series.notna()]
    series = series[series.notna()]

    if series.empty:
        return OutlierResponse(
            column=col,
            method=payload.method,
            outlier_count=0,
            thresholds={},
            outliers=[],
        )

    outliers: list[OutlierItem] = []

    if payload.method == "iqr":
        # Interquartile Range rule: values outside [Q1 - 1.5*IQR, Q3 + 1.5*IQR] are outliers.
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        thresholds = {
            "q1": round(q1, 2),
            "q3": round(q3, 2),
            "iqr": round(iqr, 2),
            "lower_bound": round(lower, 2),
            "upper_bound": round(upper, 2),
        }
        flagged = valid_rows[(series < lower) | (series > upper)]
        for _, row in flagged.iterrows():
            outliers.append(
                OutlierItem(
                    student_id=str(row["student_id"]),
                    name=str(row["name"]),
                    value=round(float(row[col]), 2),
                )
            )
    else:
        # Z-score rule (3-sigma): values with |z| > 3.0 are flagged as outliers.
        mean = float(series.mean())
        std = float(series.std(ddof=0))
        z_threshold = 3.0
        lower = mean - z_threshold * std
        upper = mean + z_threshold * std
        thresholds = {
            "mean": round(mean, 2),
            "std": round(std, 2),
            "z_threshold": z_threshold,
            "lower_bound": round(lower, 2),
            "upper_bound": round(upper, 2),
        }
        if std > 0:
            z_scores = (series - mean) / std
            flagged = valid_rows[z_scores.abs() > z_threshold]
            for idx, row in flagged.iterrows():
                outliers.append(
                    OutlierItem(
                        student_id=str(row["student_id"]),
                        name=str(row["name"]),
                        value=round(float(row[col]), 2),
                        z_score=round(float(z_scores.loc[idx]), 2),
                    )
                )

    return OutlierResponse(
        column=col,
        method=payload.method,
        outlier_count=len(outliers),
        thresholds=thresholds,
        outliers=outliers,
    )


@app.post(
    "/analysis/performance",
    tags=["Analysis"],
    summary="Evaluate student average and performance category",
    response_model=PerformanceResponse,
)
def evaluate_performance(payload: PerformanceRequest) -> PerformanceResponse:
    """Compute subject average and classify performance into Excellent, Good, Average, or At Risk."""
    avg_score = round(
        float(np.mean([payload.math_score, payload.science_score, payload.english_score])),
        2,
    )

    # Combine academic average with attendance so very low attendance flags risk early.
    if avg_score >= 85 and payload.attendance_percent >= 75:
        category: Literal["Excellent", "Good", "Average", "At Risk"] = "Excellent"
        note = "strong subject mastery and consistent attendance"
    elif avg_score >= 70 and payload.attendance_percent >= 65:
        category = "Good"
        note = "solid academic standing and reliable attendance"
    elif avg_score >= 50 and payload.attendance_percent >= 50:
        category = "Average"
        note = "passing marks with room to raise scores or attendance"
    else:
        category = "At Risk"
        if payload.attendance_percent < 50 and avg_score >= 50:
            note = "critically low attendance despite passing subject marks"
        elif avg_score < 50 and payload.attendance_percent >= 50:
            note = "low subject average below the 50% threshold"
        else:
            note = "both low subject average and low attendance"

    explanation = (
        f"Average score is {avg_score:.2f}% across Math, Science, and English "
        f"with {payload.attendance_percent:.1f}% attendance and "
        f"{payload.study_hours_per_week:.1f} study hours/week ({note})."
    )
    return PerformanceResponse(
        average_score=avg_score,
        category=category,
        explanation=explanation,
    )
