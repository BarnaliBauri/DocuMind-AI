
from pydantic import BaseModel, EmailStr, Field


# ------------------------------------------
# USER REGISTRATION REQUEST
# ------------------------------------------

class UserRegister(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


# ------------------------------------------
# USER LOGIN REQUEST
# ------------------------------------------

class UserLogin(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


# ------------------------------------------
# USER RESPONSE
# ------------------------------------------

class UserResponse(BaseModel):

    id: str
    full_name: str
    email: EmailStr
    created_at: str


# ------------------------------------------
# AUTHENTICATION TOKEN RESPONSE
# ------------------------------------------

class TokenResponse(BaseModel):

    access_token: str
    token_type: str = "bearer"
    user: UserResponse