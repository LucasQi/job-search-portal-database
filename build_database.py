import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "job_portal.db"


def main():
    # Build alongside the destination so a failed script cannot replace a working demo.
    with TemporaryDirectory(dir=ROOT) as directory:
        staged = Path(directory) / DB_PATH.name
        with closing(sqlite3.connect(staged)) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            scripts = [ROOT / "job_portal_ddl.sql", ROOT / "job_portal_data.sql"]
            extra = ROOT / "extra_data.sql"
            if extra.exists():
                scripts.append(extra)
            for path in scripts:
                connection.executescript(path.read_text(encoding="utf-8"))
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("The seed data contains a broken foreign key.")
            connection.commit()
        staged.replace(DB_PATH)
    print(f"Database created successfully: {DB_PATH}")


if __name__ == "__main__":
    main()
