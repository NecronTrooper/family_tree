"""
Undo/redo command classes using the Command pattern.
"""

from abc import ABC, abstractmethod


class BaseCommand(ABC):
    """Base class for all undoable commands."""
    description: str

    @abstractmethod
    def undo(self, repository) -> None:
        """Reverse the action using the repository."""
        pass


class AddPersonCommand(BaseCommand):
    """Undo: remove the added person."""

    def __init__(self, person_id: int):
        self.person_id = person_id
        self.description = "Add person"

    def undo(self, repository) -> None:
        repository.delete_person(self.person_id)


class EditPersonCommand(BaseCommand):
    """Undo: restore person to old data."""

    def __init__(self, person_id: int, old_data: dict):
        self.person_id = person_id
        self.old_data = old_data
        self.description = f"Edit {old_data.get('name', 'person')}"

    def undo(self, repository) -> None:
        repository.update_person(self.person_id, self.old_data)


class DeletePersonCommand(BaseCommand):
    """Undo: restore person and all related relationships."""

    def __init__(self, old_data: dict, old_rels: list[dict]):
        self.old_data = old_data
        self.old_rels = old_rels
        self.description = f"Delete {old_data.get('name', 'person')}"

    def undo(self, repository) -> None:
        person_id = self.old_data.get("person_id")
        repository.add_person(self.old_data, force_id=person_id)
        for rel in self.old_rels:
            rel_id = rel.get("relationship_id")
            repository.add_relationship(rel, force_id=rel_id)


class AddRelationshipCommand(BaseCommand):
    """Undo: remove the added relationship."""

    def __init__(self, relationship_id: int, rel_type: str):
        self.relationship_id = relationship_id
        self.rel_type = rel_type
        self.description = f"Add {rel_type}"

    def undo(self, repository) -> None:
        repository.delete_relationship(self.relationship_id)


class DeleteRelationshipCommand(BaseCommand):
    """Undo: restore the relationship."""

    def __init__(self, old_data: dict):
        self.old_data = old_data
        rel_type = old_data.get("relationship_type", "relationship")
        self.description = f"Delete {rel_type}"

    def undo(self, repository) -> None:
        rel_id = self.old_data.get("relationship_id")
        repository.add_relationship(self.old_data, force_id=rel_id)
