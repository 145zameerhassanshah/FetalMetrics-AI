"""Staff request validation."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class StaffCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    full_name:str=Field(min_length=2,max_length=100)
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=8,max_length=256)
    role:Literal['clinician','researcher']
    @field_validator('full_name')
    @classmethod
    def name(cls,v):
        if len(v.strip())<2:raise ValueError('Enter a name.')
        return v.strip()
    @field_validator('email')
    @classmethod
    def email_format(cls,v):
        v=v.strip().lower();parts=v.split('@')
        if len(parts)!=2 or not parts[0] or '.' not in parts[1] or any(c.isspace() for c in v):raise ValueError('Enter a valid email.')
        return v

class StaffStatus(BaseModel):
    model_config=ConfigDict(extra='forbid')
    active:bool
