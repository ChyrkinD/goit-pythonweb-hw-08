import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import date, timedelta
from typing import List, cast

from db import engine, Base, get_db
from models import Contact
from schemas import ContactCreate, ContactUpdate, ContactResponse

Base.metadata.create_all(bind=engine)

app = FastAPI()


@app.post(
    "/contacts/",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["CRUD"],
)
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):
    db_contact = db.query(Contact).filter(Contact.email == contact.email).first()
    if db_contact:
        raise HTTPException(status_code=400, detail="Email already registered")

    db_contact = Contact(**contact.model_dump())
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


@app.get("/contacts/", response_model=List[ContactResponse], tags=["CRUD", "Search"])
def read_contacts(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    contacts = db.query(Contact).offset(skip).limit(limit).all()
    return contacts


@app.get("/contacts/{contact_id}", response_model=ContactResponse, tags=["CRUD"])
def read_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@app.put("/contacts/{contact_id}", response_model=ContactResponse, tags=["CRUD"])
def update_contact(
    contact_id: int, contact: ContactUpdate, db: Session = Depends(get_db)
):
    db_contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    for key, value in contact.model_dump(exclude_unset=True).items():
        setattr(db_contact, key, value)

    db.commit()
    db.refresh(db_contact)
    return db_contact


@app.delete(
    "/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["CRUD"]
)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    db_contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    db.delete(db_contact)
    db.commit()
    return None


@app.get("/contacts/search/", response_model=List[ContactResponse], tags=["Search"])
def search_contacts(
    query: str = Query(
        ..., min_length=3, description="Пошук за іменем, прізвищем чи email"
    ),
    db: Session = Depends(get_db),
):
    contacts = (
        db.query(Contact)
        .filter(
            (Contact.first_name.ilike(f"%{query}%"))
            | (Contact.last_name.ilike(f"%{query}%"))
            | (Contact.email.ilike(f"%{query}%"))
        )
        .all()
    )

    if not contacts:
        raise HTTPException(
            status_code=404, detail="No contacts found matching the query"
        )

    return contacts


@app.get("/contacts/birthdays/", response_model=List[ContactResponse], tags=["Search"])
def get_upcoming_birthdays(db: Session = Depends(get_db)):

    today = date.today()
    in_7_days = today + timedelta(days=7)

    def check_birthday(contact_date: date) -> bool:
        if contact_date is None:
            return False

        birthday_this_year = contact_date.replace(year=today.year)

        if birthday_this_year < today:
            birthday_this_year = birthday_this_year.replace(year=today.year + 1)

        return today <= birthday_this_year <= in_7_days

    all_contacts = db.query(Contact).all()
    upcoming_birthdays = [
        contact
        for contact in all_contacts
        if check_birthday(cast(date, contact.birthday))
    ]

    return upcoming_birthdays


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)