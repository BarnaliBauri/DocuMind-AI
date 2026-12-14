
from fastapi import APIRouter, HTTPException, status, Depends

from app.core.dependencies import get_current_user

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)

from app.services.auth_service import (
    register_user,
    authenticate_user,
    create_access_token
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# ------------------------------------------
# REGISTER
# ------------------------------------------

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(request: UserRegister):

    try:
        user = register_user(
            full_name=request.full_name,
            email=str(request.email),
            password=request.password
        )

        return user

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ------------------------------------------
# LOGIN
# ------------------------------------------

@router.post(
    "/login",
    response_model=TokenResponse
)
def login(request: UserLogin):

    user = authenticate_user(
        email=str(request.email),
        password=request.password
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    token = create_access_token(user["id"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }


# ------------------------------------------
# CURRENT AUTHENTICATED USER
# ------------------------------------------

@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    current_user: dict = Depends(get_current_user)
):

    return current_user