from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Category, Product

CATALOG = {
    "Kitchen": [
        ("Coffee Mug", "Ceramic mug for coffee", "12.50", 10),
        ("Tea Pot", "Porcelain tea pot", "22.49", 2),
        ("Water Jug", "One litre water jug", "9.00", 0),
        ("Cutting Board", "Bamboo cutting board", "18.00", 8),
        ("Wooden Spoon", "Beech wooden spoon", "4.25", 25),
    ],
    "Books": [
        ("Python Basics", "Learn Python step by step", "29.99", 12),
        ("SQL Handbook", "A guide to relational databases", "34.50", 7),
        ("Garden Tales", "Short stories about gardens", "11.00", 15),
        ("Cooking Notes", "Simple home recipes", "19.95", 9),
        ("Web Design", "Layout and color for the web", "27.00", 6),
    ],
    "Stationery": [
        ("Notebook", "A5 ruled notebook", "3.75", 40),
        ("Gel Pen", "Black gel pen", "1.50", 100),
        ("Desk Planner", "Weekly desk planner", "8.99", 20),
        ("Sticky Notes", "Pack of 100 sticky notes", "2.25", 60),
        ("Pencil Set", "Set of 12 pencils", "5.40", 30),
    ],
    "Garden": [
        ("Garden Trowel", "Steel hand trowel", "9.75", 14),
        ("Flower Pot", "Terracotta flower pot", "6.50", 22),
        ("Watering Can", "Two litre watering can", "14.20", 11),
        ("Garden Gloves", "Cotton garden gloves", "7.80", 18),
        ("Seed Pack", "Mixed wildflower seeds", "3.10", 50),
    ],
}


def seed(db: Session) -> None:
    for name in CATALOG:
        db.execute(insert(Category).values(name=name).on_conflict_do_nothing(index_elements=["name"]))
    ids = dict(db.execute(select(Category.name, Category.id)).all())
    for category, products in CATALOG.items():
        for name, description, price, stock in products:
            db.execute(
                insert(Product)
                .values(name=name, description=description, category_id=ids[category],
                        price=Decimal(price), stock=stock)
                .on_conflict_do_nothing(index_elements=["name"])
            )
    db.commit()


if __name__ == "__main__":
    from app.db import SessionLocal

    with SessionLocal() as session:
        seed(session)
