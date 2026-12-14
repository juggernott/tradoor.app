"""Publish complete runs atomically without overwriting earlier results."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from alphaloop.core.loop import RunOutcome
from alphaloop.core.spec import StrategySpec
from alphaloop.validate.scorecard import render_scorecard


@dataclass(frozen=True)
class JournalEntry:
    run_dir: Path
    spec: StrategySpec
    verdict: str
    grade: str


class JournalStore:
    def __init__(self, root: Path = Path("journal")) -> None:
        self.root = root

    def record(
        self, spec: StrategySpec, outcome: RunOutcome, day: str, idea_text: str | None = None
    ) -> JournalEntry:
        if spec != outcome.result.spec:
            raise ValueError("run and journal specifications differ")
        run_id = f"{date.fromisoformat(day).isoformat()}-{uuid4().hex}"
        dest = self.root / run_id
        self.root.mkdir(parents=True, exist_ok=True)
        report = outcome.report
        with TemporaryDirectory(dir=self.root, prefix=".pending-") as tmp:
            stage = Path(tmp) / run_id
            stage.mkdir()
            (stage / "spec.yaml").write_text(spec.to_yaml(), encoding="utf-8")
            (stage / "grade").write_text(report.grade)
            (stage / "verdict").write_text(report.verdict)
            if idea_text:
                (stage / "idea.txt").write_text(idea_text, encoding="utf-8")
            render_scorecard(outcome.result, report, stage)
            stage.rename(dest)
        return JournalEntry(dest, spec, report.verdict, report.grade)

    def list_entries(self, verdict: str | None = None) -> list[JournalEntry]:
        entries = []
        for path in sorted(self.root.glob("*/spec.yaml"), reverse=True):
            run = path.parent
            if run.is_symlink() or run.name.startswith("."):
                continue
            label = (run / "verdict").read_text().strip()
            if verdict is None or verdict == label:
                grade = (run / "grade").read_text().strip()
                entries.append(JournalEntry(run, StrategySpec.load(path), label, grade))
        return entries

    def killed_hypotheses(self) -> list[str]:
        return [entry.spec.hypothesis for entry in self.list_entries(verdict="KILL")]
