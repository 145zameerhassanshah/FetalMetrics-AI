from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

class UserResponse(BaseModel):
    id: str
    organization_id: str
    organization_name: str
    full_name: str
    email: str
    role: str
    permissions: list[str] = Field(default_factory=list)
    professional_title: str | None = None
    phone: str | None = None
    profile_photo: str | None = None
