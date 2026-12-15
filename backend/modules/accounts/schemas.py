from pydantic import BaseModel, Field

class SetupRequest(BaseModel):
    organization_name: str = Field(min_length=1,max_length=150)
    full_name: str = Field(min_length=1,max_length=100)
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=12,max_length=256)
    setup_key: str = Field(min_length=1,max_length=256)

class RecoveryRequest(BaseModel):
    code: str = Field(min_length=32,max_length=128)
    password: str = Field(min_length=12,max_length=256)
