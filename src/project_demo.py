"""Анализ успеваемости студентов по CSV и создание проверяемых отчётов."""

import argparse
import csv
import json
from pathlib import Path

REQUIRED_COLUMNS = {"student", "course", "score"}


def analyze_scores(source: Path, output: Path, risk_threshold: float = 60.0) -> dict:
    """Проверить CSV, вычислить статистику и записать JSON/Markdown отчёты."""
    if not 0 <= risk_threshold <= 100:
        raise ValueError("Порог риска должен быть числом от 0 до 100")

    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        if not REQUIRED_COLUMNS.issubset(columns):
            missing = ", ".join(sorted(REQUIRED_COLUMNS - columns))
            raise ValueError(f"Не хватает обязательных столбцов: {missing}")

        scores_by_student: dict[str, list[float]] = {}
        course_scores: dict[str, list[float]] = {}
        for line, row in enumerate(reader, start=2):
            student = (row.get("student") or "").strip()
            course = (row.get("course") or "").strip()
            raw_score = (row.get("score") or "").strip()
            if not student or not course:
                raise ValueError(f"Строка {line}: имя студента и предмет обязательны")
            try:
                score = float(raw_score)
            except ValueError as error:
                raise ValueError(
                    f"Строка {line}: некорректный балл {raw_score!r}"
                ) from error
            if not 0 <= score <= 100:
                raise ValueError(f"Строка {line}: балл должен быть от 0 до 100")
            scores_by_student.setdefault(student, []).append(score)
            course_scores.setdefault(course, []).append(score)

    if not scores_by_student:
        raise ValueError("В CSV нет результатов для анализа")

    students = {
        name: {
            "average": round(sum(scores) / len(scores), 2),
            "results": len(scores),
            "at_risk": sum(scores) / len(scores) < risk_threshold,
        }
        for name, scores in sorted(scores_by_student.items())
    }
    courses = {
        name: {
            "average": round(sum(scores) / len(scores), 2),
            "results": len(scores),
        }
        for name, scores in sorted(course_scores.items())
    }
    report = {
        "project": "student-performance-analyzer",
        "source": source.name,
        "risk_threshold": risk_threshold,
        "total_results": sum(map(len, scores_by_student.values())),
        "student_count": len(students),
        "at_risk_count": sum(student["at_risk"] for student in students.values()),
        "students": students,
        "courses": courses,
    }

    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# Отчёт об успеваемости",
        "",
        f"Источник данных: `{source.name}`",
        f"Порог группы риска: {risk_threshold:g} баллов",
        f"Результатов: {report['total_results']}",
        f"Студентов: {report['student_count']}",
        f"В группе риска: {report['at_risk_count']}",
        "",
        "## По студентам",
        "",
        "| Студент | Средний балл | Работ | Статус |",
        "|---|---:|---:|---|",
    ]
    for name, student in students.items():
        status = "Требуется внимание" if student["at_risk"] else "В норме"
        lines.append(
            f"| {name} | {student['average']:.2f} | {student['results']} | {status} |"
        )
    lines.extend(
        [
            "",
            "## По предметам",
            "",
            "| Предмет | Средний балл | Работ |",
            "|---|---:|---:|",
        ]
    )
    for name, course in courses.items():
        lines.append(f"| {name} | {course['average']:.2f} | {course['results']} |")
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Анализ успеваемости из CSV")
    parser.add_argument("--input", type=Path, required=True, help="Входной CSV-файл")
    parser.add_argument("--output", type=Path, required=True, help="Папка для отчётов")
    parser.add_argument("--risk-threshold", type=float, default=60.0)
    args = parser.parse_args()
    report = analyze_scores(args.input, args.output, args.risk_threshold)
    print(
        f"Обработано результатов: {report['total_results']}; "
        f"студентов в группе риска: {report['at_risk_count']}"
    )


if __name__ == "__main__":
    main()
