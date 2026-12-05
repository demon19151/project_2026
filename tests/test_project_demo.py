"""Функциональные проверки расчётов и диагностики входных данных."""

import json
from pathlib import Path

import pytest

from src.project_demo import analyze_scores


def test_computes_student_and_course_statistics(tmp_path: Path) -> None:
    source = tmp_path / "grades.csv"
    source.write_text(
        "student,course,score\nАня,Математика,80\nАня,Физика,40\nБорис,Математика,90\n",
        encoding="utf-8",
    )
    output = tmp_path / "reports"

    report = analyze_scores(source, output)

    assert report["total_results"] == 3
    assert report["students"]["Аня"] == {
        "average": 60.0,
        "results": 2,
        "at_risk": False,
    }
    assert report["courses"]["Математика"]["average"] == 85.0
    assert json.loads((output / "report.json").read_text(encoding="utf-8")) == report
    assert "Отчёт об успеваемости" in (output / "report.md").read_text(encoding="utf-8")


def test_flags_student_below_threshold(tmp_path: Path) -> None:
    source = tmp_path / "grades.csv"
    source.write_text("student,course,score\nИра,История,59\n", encoding="utf-8")

    report = analyze_scores(source, tmp_path / "out", risk_threshold=60)

    assert report["at_risk_count"] == 1
    assert report["students"]["Ира"]["at_risk"] is True


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("student,course\nАня,Математика\n", "Не хватает обязательных столбцов"),
        ("student,course,score\nАня,Математика,101\n", "от 0 до 100"),
        ("student,course,score\nАня,Математика,abc\n", "некорректный балл"),
        ("student,course,score\n", "нет результатов для анализа"),
    ],
)
def test_rejects_invalid_csv(tmp_path: Path, contents: str, message: str) -> None:
    source = tmp_path / "invalid.csv"
    source.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        analyze_scores(source, tmp_path / "out")


def test_rejects_invalid_risk_threshold(tmp_path: Path) -> None:
    source = tmp_path / "grades.csv"
    source.write_text("student,course,score\nАня,Математика,80\n", encoding="utf-8")

    with pytest.raises(ValueError, match="от 0 до 100"):
        analyze_scores(source, tmp_path / "out", risk_threshold=120)
