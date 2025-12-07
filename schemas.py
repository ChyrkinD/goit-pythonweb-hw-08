from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, EmailStr


class ContactBase(BaseModel):
    first_name: str = Field(min_length=3, max_length=40)
    last_name: str = Field(min_length=3, max_length=40)
    email: EmailStr
    phone_number: str = Field(min_length=10, max_length=15)
    birthday: date
    additional_date: Optional[str] = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(ContactBase):
    pass

class ContactResponse(BaseModel):
    id: int

    class Config:
        from_attributes = True