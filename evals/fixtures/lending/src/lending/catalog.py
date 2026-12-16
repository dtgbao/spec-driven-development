from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    isbn: str
    title: str
    author: str


class Catalog:
    """The books of one branch, keyed by ISBN."""

    def __init__(self) -> None:
        self._books: dict[str, Book] = {}

    def add(self, book: Book) -> None:
        self._books[book.isbn] = book

    def find(self, isbn: str) -> Book | None:
        return self._books.get(isbn)

    def all(self) -> list[Book]:
        return sorted(self._books.values(), key=lambda b: b.isbn)
