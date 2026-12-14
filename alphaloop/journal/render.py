from rich.table import Table
from rich.text import Text

from alphaloop.journal.store import JournalEntry


def entries_table(entries: list[JournalEntry]) -> Table:
    table = Table("Run ID", "Strategy", "Verdict", "Grade")
    for entry in entries:
        table.add_row(entry.run_dir.name, Text(entry.spec.name), entry.verdict, entry.grade)
    return table
