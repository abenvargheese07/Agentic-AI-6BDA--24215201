# Lab 3 — Student Performance Analysis FastAPI Service

**Student Name:** Aben Vargheese  
**Registration Number:** `24215201`  
**Course:** B.Sc. Data Science & AI — University Lab  

---

## 1. Problem Statement and Objectives

### Problem Statement
Exploratory student performance datasets frequently contain missing records, inconsistent numeric ranges, and extreme outliers (such as disengaged attendance or abnormal weekly study hours) that distort downstream academic metrics. Exposing dataset exploration, statistical auditing, outlier detection, and rule-based performance classification through a local REST API provides a reproducible, self-documented interface for inspecting data quality without modifying the raw source dataset.

### Objectives
1. Build a local, zero-cost FastAPI service (`main.py`) that loads student academic records once at startup without mutating the source CSV file.
2. Validate all query parameters, path lookups, and JSON request bodies using Pydantic models with clear error messages (`400`, `404`, `422`, `503`).
3. Implement four data-science custom actions covering descriptive statistics, missing-value auditing, outlier detection (`iqr` and `zscore`), and student performance categorization.
4. Provide complete OpenAPI documentation (`/docs`, `/redoc`, `/openapi.json`) and automated `pytest` tests using FastAPI's `TestClient`.

---

## 2. Dataset Description

The dataset in [`data/students.csv`](./data/students.csv) is **synthetic**, generated reproducibly (`100` student records, `S001`–`S100`). To give the data-quality endpoints meaningful anomalies to detect, the CSV deliberately includes:
- **~5% missing values** in four numeric columns (`5` missing entries out of `100` each in `attendance_percent`, `study_hours_per_week`, `math_score`, and `science_score`, totaling `20` missing cells).
- **Realistic planted outliers**: very low attendance (`S015` at `12.0%`, `S042` at `18.5%`), very high weekly study hours (`S027` at `54.0`, `S073` at `60.0`), and low subject scores (`S061` Math `8.0`, `S088` Science `10.0`, `S094` English `12.0`).

| Column | Type | Constraints / Values | Description |
| --- | --- | --- | --- |
| `student_id` | string | `S001`–`S100` | Unique student identifier |
| `name` | string | Non-empty text | Synthetic student full name |
| `gender` | string | `Female`, `Male`, `Non-binary` | Student gender category |
| `attendance_percent` | float (`nullable`) | `0–100` (`5` missing) | Attendance percentage for the term |
| `study_hours_per_week` | float (`nullable`) | `>= 0` (`5` missing) | Self-reported weekly study hours |
| `math_score` | float (`nullable`) | `0–100` (`5` missing) | Mathematics score |
| `science_score` | float (`nullable`) | `0–100` (`5` missing) | Science score |
| `english_score` | float | `0–100` (`0` missing) | English score |
| `final_grade` | string | `A`, `B`, `C`, `D` | Overall letter grade derived from available subject scores |

---

## 3. Installation and Execution Instructions

```bash
# 1. Navigate to the Lab3 project folder
cd "/Users/abenvargheese/Documents/Code_Development/Agentic AI/Lab3"

# 2. Create and activate a Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the automated pytest suite
pytest -v

# 5. Export the OpenAPI schema to openapi.json (optional standalone step)
python export_openapi.py

# 6. Start the FastAPI server with live reload
uvicorn main:app --reload
```

The server listens locally at `http://127.0.0.1:8000` with no API keys or external services required.

---

## 4. Endpoints and Custom Actions

| Method & Path | Tag | Custom Action | Purpose |
| --- | --- | --- | --- |
| `GET /` | `General` | — | Returns a welcome message, `/docs` link, and endpoint directory |
| `GET /students` | `Students` | — | Lists students with optional `limit` (`1–500`) and `min_score` (`0–100`) query filters |
| `GET /students/{student_id}` | `Students` | — | Fetches one student by case-insensitive `student_id`, or returns `404` |
| `GET /analysis/summary` | `Analysis` | **Custom Action 1** | Computes `count`, `mean`, `median`, `std`, `min`, and `max` for all numeric columns |
| `GET /analysis/missing-values` | `Analysis` | **Custom Action 2** | Reports missing-value count and percentage for every column |
| `POST /analysis/outliers` | `Analysis` | **Custom Action 3** | Detects outliers in a numeric column via `iqr` (`1.5 * IQR`) or `zscore` (`\|z\| > 3.0`) |
| `POST /analysis/performance` | `Analysis` | **Custom Action 4** | Computes subject average and classifies `Excellent` / `Good` / `Average` / `At Risk` |

---

## 5. Sample Inputs and Real Responses

All responses below were captured directly from the live FastAPI `app` instance against `data/students.csv`.

### `GET /`
```json
{
  "message": "Welcome to the Student Performance Analysis API.",
  "docs_url": "/docs",
  "endpoints": {
    "GET /students": "List students with optional limit and min_score filters",
    "GET /students/{student_id}": "Fetch a single student by student_id",
    "GET /analysis/summary": "Descriptive statistics for numeric columns",
    "GET /analysis/missing-values": "Missing value counts and percentages per column",
    "POST /analysis/outliers": "Detect numeric outliers using IQR or Z-score",
    "POST /analysis/performance": "Compute average score and performance category"
  }
}
```

### `GET /students?min_score=85&limit=2`
```json
{
  "total_matched": 7,
  "returned": 2,
  "students": [
    {
      "student_id": "S028",
      "name": "Manav Bose",
      "gender": "Male",
      "attendance_percent": 76.4,
      "study_hours_per_week": 16.8,
      "math_score": 84.0,
      "science_score": 94.0,
      "english_score": 98.0,
      "final_grade": "A",
      "average_score": 92.0
    },
    {
      "student_id": "S050",
      "name": "Abhinav Kapoor",
      "gender": "Male",
      "attendance_percent": 74.3,
      "study_hours_per_week": 11.1,
      "math_score": 93.5,
      "science_score": 98.0,
      "english_score": 68.0,
      "final_grade": "A",
      "average_score": 86.5
    }
  ]
}
```

### `GET /students/S001` and `404` (`GET /students/S999`)
`GET /students/S001` (`200 OK`):
```json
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
  "average_score": 76.13
}
```
`GET /students/S999` (`404 Not Found`):
```json
{
  "detail": "Student with ID 'S999' was not found."
}
```

### `GET /analysis/summary`
```json
{
  "total_rows": 100,
  "numeric_summary": {
    "attendance_percent": {
      "count": 95,
      "mean": 82.29,
      "median": 82.9,
      "std": 12.09,
      "min": 12.0,
      "max": 99.0
    },
    "study_hours_per_week": {
      "count": 95,
      "mean": 16.33,
      "median": 16.1,
      "std": 6.95,
      "min": 6.2,
      "max": 60.0
    },
    "math_score": {
      "count": 95,
      "mean": 75.25,
      "median": 75.4,
      "std": 11.35,
      "min": 8.0,
      "max": 94.5
    },
    "science_score": {
      "count": 95,
      "mean": 74.65,
      "median": 76.8,
      "std": 12.0,
      "min": 10.0,
      "max": 98.0
    },
    "english_score": {
      "count": 100,
      "mean": 76.99,
      "median": 77.5,
      "std": 10.44,
      "min": 12.0,
      "max": 98.0
    }
  }
}
```

### `GET /analysis/missing-values`
```json
{
  "total_rows": 100,
  "total_missing_values": 20,
  "columns": {
    "student_id": { "missing_count": 0, "missing_percent": 0.0 },
    "name": { "missing_count": 0, "missing_percent": 0.0 },
    "gender": { "missing_count": 0, "missing_percent": 0.0 },
    "attendance_percent": { "missing_count": 5, "missing_percent": 5.0 },
    "study_hours_per_week": { "missing_count": 5, "missing_percent": 5.0 },
    "math_score": { "missing_count": 5, "missing_percent": 5.0 },
    "science_score": { "missing_count": 5, "missing_percent": 5.0 },
    "english_score": { "missing_count": 0, "missing_percent": 0.0 },
    "final_grade": { "missing_count": 0, "missing_percent": 0.0 }
  }
}
```

### `POST /analysis/outliers`
Request (`IQR` on `attendance_percent`):
```json
{
  "column": "attendance_percent",
  "method": "iqr"
}
```
Response (`200 OK`):
```json
{
  "column": "attendance_percent",
  "method": "iqr",
  "outlier_count": 2,
  "thresholds": {
    "q1": 79.1,
    "q3": 87.65,
    "iqr": 8.55,
    "lower_bound": 66.27,
    "upper_bound": 100.48
  },
  "outliers": [
    { "student_id": "S015", "name": "Priya Das", "value": 12.0, "z_score": null },
    { "student_id": "S042", "name": "Siddharth Agarwal", "value": 18.5, "z_score": null }
  ]
}
```
Request (`Z-score` on `study_hours_per_week`):
```json
{
  "column": "study_hours_per_week",
  "method": "zscore"
}
```
Response (`200 OK`):
```json
{
  "column": "study_hours_per_week",
  "method": "zscore",
  "outlier_count": 2,
  "thresholds": {
    "mean": 16.33,
    "std": 6.91,
    "z_threshold": 3.0,
    "lower_bound": -4.4,
    "upper_bound": 37.06
  },
  "outliers": [
    { "student_id": "S027", "name": "Bhavna Gupta", "value": 54.0, "z_score": 5.45 },
    { "student_id": "S073", "name": "Sneha Pandey", "value": 60.0, "z_score": 6.32 }
  ]
}
```
Error example (`POST /analysis/outliers` with `{"column": "age", "method": "iqr"}` → `400 Bad Request`):
```json
{
  "detail": "Unknown column 'age'. Available numeric columns: attendance_percent, study_hours_per_week, math_score, science_score, english_score."
}
```

### `POST /analysis/performance`
Request:
```json
{
  "attendance_percent": 88.0,
  "study_hours_per_week": 16.0,
  "math_score": 84.0,
  "science_score": 80.0,
  "english_score": 79.0
}
```
Response (`200 OK`):
```json
{
  "average_score": 81.0,
  "category": "Good",
  "explanation": "Average score is 81.00% across Math, Science, and English with 88.0% attendance and 16.0 study hours/week (solid academic standing and reliable attendance)."
}
```

---

## 6. Using `/docs`, `/redoc`, and `/openapi.json`

- **Swagger UI (`http://127.0.0.1:8000/docs`):** Interactive API explorer grouped by `General`, `Students`, and `Analysis`. Expand any route, click **Try it out**, enter parameters (or choose from the pre-filled `openapi_examples` dropdown on `/students/{student_id}`), and click **Execute** to send live requests and view status codes, JSON responses, and generated `curl` commands.
- **ReDoc (`http://127.0.0.1:8000/redoc`):** Three-panel documentation view showing endpoint descriptions, Pydantic field validation bounds (`ge`/`le`), request schemas, and sample payloads for clean reading or viva review.
- **OpenAPI JSON (`http://127.0.0.1:8000/openapi.json`):** Machine-readable OpenAPI 3.1.0 specification generated automatically by FastAPI; can also be exported offline anytime with `python export_openapi.py` to [`openapi.json`](./openapi.json).

---

## 7. Results and learning outcomes

> **[TODO — Complete with your own observations after running the API and tests]**
>
> - **Observed Results:** `[Add your summary of endpoint outputs, detected outliers, and pytest execution results here.]`
> - **Key Learning Outcomes:** `[Add what you learned about FastAPI validation, OpenAPI schemas, data quality analysis, and TestClient testing here.]`

---

## 8. Screenshots

Captured Swagger UI (`/docs`) response schemas and examples saved inside [`screenshots/`](./screenshots/):

- [`screenshots/1.png`](./screenshots/1.png) — `GET /` (`200 OK` welcome response)
- [`screenshots/2.png`](./screenshots/2.png) — `GET /students` (`200 OK` response schema/example)
- [`screenshots/3.png`](./screenshots/3.png) — `GET /students` (`422` validation error example)
- [`screenshots/4.png`](./screenshots/4.png) — `GET /students/{student_id}` (`200 OK` response schema)
- [`screenshots/5.png`](./screenshots/5.png) — `GET /students/{student_id}` (`404` student not found example)
- [`screenshots/6.png`](./screenshots/6.png) — `GET /students/{student_id}` (`422` validation error example)
- [`screenshots/7.png`](./screenshots/7.png) — `GET /analysis/summary` (`200 OK` summary statistics example)
- [`screenshots/8.png`](./screenshots/8.png) — `GET /analysis/missing-values` (`200 OK` missing-values example)
- [`screenshots/9.png`](./screenshots/9.png) — `POST /analysis/outliers` (`200 OK` outlier detection example)
- [`screenshots/10.png`](./screenshots/10.png) — `POST /analysis/outliers` (`400` unknown column & `422` validation error examples)
- [`screenshots/11.png`](./screenshots/11.png) — `POST /analysis/performance` (`200 OK` & `422` validation error examples)
