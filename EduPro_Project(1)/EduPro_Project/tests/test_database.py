"""tests/test_database.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from utils.database import (
    initialize_schema, run_full_pipeline_and_persist, query,
)
from config import RAW_EXCEL_PATH

TEST_DB_PATH = Path(__file__).resolve().parent / "test_edupro.db"


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    run_full_pipeline_and_persist(RAW_EXCEL_PATH, TEST_DB_PATH)
    yield
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def test_schema_initializes_without_error():
    tmp_path = Path(__file__).resolve().parent / "test_schema_only.db"
    if tmp_path.exists():
        tmp_path.unlink()
    initialize_schema(tmp_path)
    assert tmp_path.exists()
    tmp_path.unlink()


def test_transactions_persisted():
    result = query("SELECT COUNT(*) as n FROM transactions", db_path=TEST_DB_PATH)
    assert result["n"].iloc[0] == 10000


def test_instructor_metrics_persisted():
    result = query("SELECT COUNT(*) as n FROM instructor_metrics", db_path=TEST_DB_PATH)
    assert result["n"].iloc[0] == 60


def test_data_quality_logs_written():
    result = query("SELECT COUNT(*) as n FROM data_quality_logs", db_path=TEST_DB_PATH)
    assert result["n"].iloc[0] > 0


def test_parameterized_query_works():
    result = query("SELECT * FROM teachers WHERE TeacherID = ?", params=("TC00001",), db_path=TEST_DB_PATH)
    assert len(result) == 1
