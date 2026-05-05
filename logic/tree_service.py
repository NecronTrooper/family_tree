from data.repository import Repository
from logic.undo_stack import UndoStack
from logic.commands import (
    AddPersonCommand, EditPersonCommand, DeletePersonCommand,
    AddRelationshipCommand, DeleteRelationshipCommand
)


class TreeService:
    def __init__(self, repository: Repository):
        self._repo = repository
        self.persons: dict[int, dict] = {}
        self.relationships: list[dict] = []
        self.undo_stack = UndoStack()

    def load(self) -> None:
        self.persons = {p["person_id"]: p for p in self._repo.get_all_persons()}
        self.relationships = self._repo.get_all_relationships()

    def add_person(self, data: dict) -> int:
        new_id = self._repo.add_person(data)
        self.persons[new_id] = {**data, "person_id": new_id}
        self.undo_stack.push(AddPersonCommand(person_id=new_id))
        return new_id

    def update_person(self, person_id: int, data: dict) -> None:
        old_data = dict(self.persons[person_id])  # snapshot before mutation
        self._repo.update_person(person_id, data)
        self.persons[person_id] = {**data, "person_id": person_id}
        self.undo_stack.push(EditPersonCommand(person_id=person_id, old_data=old_data))

    def delete_person(self, person_id: int) -> None:
        old_data = dict(self.persons[person_id])
        old_rels = self._repo.get_relationships_for_person(person_id)
        self._repo.delete_person(person_id)
        self._repo.delete_relationships_for_person(person_id)
        del self.persons[person_id]
        self.relationships = [
            r for r in self.relationships
            if r["person_id"] != person_id and r["related_person_id"] != person_id
        ]
        self.undo_stack.push(DeletePersonCommand(old_data=old_data, old_rels=old_rels))

    def add_relationship(self, data: dict) -> int:
        new_id = self._repo.add_relationship(data)
        rel_data = {**data, "relationship_id": new_id}
        self.relationships.append(rel_data)
        rel_type = data.get("relationship_type", "related")
        self.undo_stack.push(AddRelationshipCommand(relationship_id=new_id, rel_type=rel_type))
        return new_id

    def delete_relationship(self, relationship_id: int) -> None:
        # Find the relationship to capture its data
        rel_data = None
        for r in self.relationships:
            if r["relationship_id"] == relationship_id:
                rel_data = dict(r)
                break

        if rel_data:
            self._repo.delete_relationship(relationship_id)
            self.relationships = [
                r for r in self.relationships if r["relationship_id"] != relationship_id
            ]
            self.undo_stack.push(DeleteRelationshipCommand(old_data=rel_data))

    def get_persons(self) -> dict[int, dict]:
        return self.persons

    def get_relationships(self) -> list[dict]:
        return self.relationships

    def get_relationships_for_person(self, person_id: int) -> list[dict]:
        """Return all relationships where this person is person_id or related_person_id."""
        return [
            r for r in self.relationships
            if r["person_id"] == person_id or r["related_person_id"] == person_id
        ]

    def undo(self) -> str | None:
        """Execute the top command's undo, reload from DB, return description."""
        if not self.undo_stack.can_undo():
            return None
        cmd = self.undo_stack.undo()
        cmd.undo(self._repo)
        self.load()  # reload in-memory cache from DB
        return cmd.description
