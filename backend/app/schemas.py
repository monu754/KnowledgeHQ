from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator, field_validator

Role = Literal['admin','manager','employee']
Visibility = Literal['organization','management','private']

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

    @field_validator('name','organization_name','question',check_fields=False,mode='before')
    @classmethod
    def strip_text(cls,value):
        return value.strip() if isinstance(value,str) else value

class Register(Strict):
    email: EmailStr
    name: str = Field(min_length=1,max_length=120)
    password: str = Field(min_length=12,max_length=128)
    organization_name: str | None = Field(default=None,min_length=1,max_length=160)
    invitation_token: str | None = Field(default=None,min_length=20,max_length=128)

    @model_validator(mode='after')
    def one_registration_route(self):
        if bool(self.organization_name) == bool(self.invitation_token):
            raise ValueError('Supply an organization name or an invitation token, not both')
        return self

class Login(Strict):
    email: EmailStr
    password: str = Field(min_length=1,max_length=128)

class Invite(Strict):
    email: EmailStr
    role: Role = 'employee'

class UserUpdate(Strict):
    role: Role | None = None
    active: bool | None = None

class OrgUpdate(Strict):
    name: str = Field(min_length=1,max_length=160)

class Ask(Strict):
    question: str = Field(min_length=1,max_length=2000)
    conversation_id: str | None = Field(default=None,max_length=36)

class Feedback(Strict):
    helpful: bool
