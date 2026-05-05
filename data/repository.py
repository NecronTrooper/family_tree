import sqlite3


class Repository:
    def __init__(self, db_path: str):
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS person (
                person_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                surname     TEXT,
                when_born   TEXT,
                when_died   TEXT,
                photo       TEXT,
                where_born  TEXT,
                where_died  TEXT,
                notes       TEXT
            );
            CREATE TABLE IF NOT EXISTS relationship (
                relationship_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id         INTEGER NOT NULL REFERENCES person(person_id),
                related_person_id INTEGER NOT NULL REFERENCES person(person_id),
                relationship_type TEXT NOT NULL
            );
        """)
        self._conn.commit()

    def get_all_persons(self) -> list[dict]:
        cur = self._conn.execute("SELECT * FROM person")
        return [dict(row) for row in cur.fetchall()]

    def get_all_relationships(self) -> list[dict]:
        cur = self._conn.execute("SELECT * FROM relationship")
        return [dict(row) for row in cur.fetchall()]

    def add_person(self, data: dict, force_id: int | None = None) -> int:
        if force_id is not None:
            # INSERT OR REPLACE to restore deleted person with original ID
            self._conn.execute(
                "INSERT OR REPLACE INTO person (person_id, name, surname, when_born, when_died, photo, where_born, where_died, notes) "
                "VALUES (:person_id, :name, :surname, :when_born, :when_died, :photo, :where_born, :where_died, :notes)",
                {
                    "person_id": force_id,
                    "name": data.get("name"),
                    "surname": data.get("surname"),
                    "when_born": data.get("when_born"),
                    "when_died": data.get("when_died"),
                    "photo": data.get("photo"),
                    "where_born": data.get("where_born"),
                    "where_died": data.get("where_died"),
                    "notes": data.get("notes"),
                },
            )
            self._conn.commit()
            return force_id
        else:
            cur = self._conn.execute(
                "INSERT INTO person (name, surname, when_born, when_died, photo, where_born, where_died, notes) "
                "VALUES (:name, :surname, :when_born, :when_died, :photo, :where_born, :where_died, :notes)",
                {
                    "name": data.get("name"),
                    "surname": data.get("surname"),
                    "when_born": data.get("when_born"),
                    "when_died": data.get("when_died"),
                    "photo": data.get("photo"),
                    "where_born": data.get("where_born"),
                    "where_died": data.get("where_died"),
                    "notes": data.get("notes"),
                },
            )
            self._conn.commit()
            return cur.lastrowid

    def update_person(self, person_id: int, data: dict) -> None:
        self._conn.execute(
            "UPDATE person SET name=:name, surname=:surname, when_born=:when_born, "
            "when_died=:when_died, photo=:photo, where_born=:where_born, "
            "where_died=:where_died, notes=:notes WHERE person_id=:person_id",
            {
                "person_id": person_id,
                "name": data.get("name"),
                "surname": data.get("surname"),
                "when_born": data.get("when_born"),
                "when_died": data.get("when_died"),
                "photo": data.get("photo"),
                "where_born": data.get("where_born"),
                "where_died": data.get("where_died"),
                "notes": data.get("notes"),
            },
        )
        self._conn.commit()

    def delete_person(self, person_id: int) -> None:
        self._conn.execute("DELETE FROM person WHERE person_id=?", (person_id,))
        self._conn.commit()

    def get_relationships_for_person(self, person_id: int) -> list[dict]:
        """Return all relationships for a person."""
        cur = self._conn.execute(
            "SELECT * FROM relationship WHERE person_id=? OR related_person_id=?",
            (person_id, person_id),
        )
        return [dict(row) for row in cur.fetchall()]

    def add_relationship(self, data: dict, force_id: int | None = None) -> int:
        if force_id is not None:
            # INSERT OR REPLACE to restore deleted relationship with original ID
            self._conn.execute(
                "INSERT OR REPLACE INTO relationship (relationship_id, person_id, related_person_id, relationship_type) "
                "VALUES (:relationship_id, :person_id, :related_person_id, :relationship_type)",
                {
                    "relationship_id": force_id,
                    "person_id": data["person_id"],
                    "related_person_id": data["related_person_id"],
                    "relationship_type": data["relationship_type"],
                },
            )
            self._conn.commit()
            return force_id
        else:
            cur = self._conn.execute(
                "INSERT INTO relationship (person_id, related_person_id, relationship_type) "
                "VALUES (:person_id, :related_person_id, :relationship_type)",
                {
                    "person_id": data["person_id"],
                    "related_person_id": data["related_person_id"],
                    "relationship_type": data["relationship_type"],
                },
            )
            self._conn.commit()
            return cur.lastrowid

    def delete_relationship(self, relationship_id: int) -> None:
        self._conn.execute(
            "DELETE FROM relationship WHERE relationship_id=?", (relationship_id,)
        )
        self._conn.commit()

    def delete_relationships_for_person(self, person_id: int) -> None:
        self._conn.execute(
            "DELETE FROM relationship WHERE person_id=? OR related_person_id=?",
            (person_id, person_id),
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.commit()
        self._conn.close()


if __name__ == "__main__":
    repo = Repository(":memory:")

    id1 = repo.add_person({"name": "Аскар", "surname": "Жаксыбеков"})
    id2 = repo.add_person({"name": "Дина", "surname": "Жаксыбекова"})
    rel_id = repo.add_relationship({"person_id": id1, "related_person_id": id2, "relationship_type": "parent"})

    print("Persons:", repo.get_all_persons())
    print("Relationships:", repo.get_all_relationships())
    repo.close()
