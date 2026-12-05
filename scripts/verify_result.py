"""Проверка, что Project CI передал полноценный отчёт между jobs."""

import json
import sys
from pathlib import Path


def verify(directory: Path) -> None:
    report_file = directory / "report.json"
    markdown_file = directory / "report.md"
    if not report_file.is_file() or not markdown_file.is_file():
        raise ValueError("В артефакте должны быть report.json и report.md")
    report = json.loads(report_file.read_text(encoding="utf-8"))
    required = {
        "project",
        "total_results",
        "student_count",
        "at_risk_count",
        "students",
        "courses",
    }
    missing = required - report.keys()
    if missing:
        raise ValueError(
            f"В JSON-отчёте отсутствуют поля: {', '.join(sorted(missing))}"
        )
    if report["project"] != "student-performance-analyzer":
        raise ValueError("Отчёт создан не анализатором успеваемости")
    if report["total_results"] <= 0 or report["student_count"] <= 0:
        raise ValueError("Отчёт не содержит результатов обучения")
    if report["at_risk_count"] != sum(
        student["at_risk"] for student in report["students"].values()
    ):
        raise ValueError("Число студентов в группе риска не совпадает с деталями")
    print("Отчёт успешно передан между jobs и прошёл содержательную проверку")
    print(
        f"Студентов: {report['student_count']}; результатов: {report['total_results']}"
    )
    print(f"В группе риска: {report['at_risk_count']}")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]))
    except (IndexError, ValueError, OSError, json.JSONDecodeError) as error:
        print(f"Ошибка проверки артефакта: {error}", file=sys.stderr)
        raise SystemExit(1) from error
