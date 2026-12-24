"""Write a new data file with the sample books and no loans. It replaces the present file."""
from .loans import Library
from .store import path, save

BOOKS = {"b-1": "Dune", "b-2": "Emma", "b-3": "Ulysses", "b-4": "Beloved", "b-5": "Middlemarch"}


def main() -> None:
    save(Library(dict(BOOKS)))
    print(f"{len(BOOKS)} books in {path()}")


if __name__ == "__main__":
    main()
