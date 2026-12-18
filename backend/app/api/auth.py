
from fastapi import APIRouter, HTTPException, status, Depends

from app.core.dependencies import get_current_user

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    ProfileUpdate,
    PasswordChange
)

from app.services.auth_service import (
    register_user,
    authenticate_user,
    create_access_token,
    update_profile,
    change_user_password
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


# ------------------------------------------
# UPDATE PROFILE
# ------------------------------------------

@router.patch(
    "/me",
    response_model=UserResponse
)
def update_me(
    request: ProfileUpdate,
    current_user: dict = Depends(get_current_user)
):

    try:
        user = update_profile(
            user_id=current_user["id"],
            full_name=request.full_name
        )

        return user

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


# ------------------------------------------
# CHANGE PASSWORD
# ------------------------------------------

@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK
)
def change_password(
    request: PasswordChange,
    current_user: dict = Depends(get_current_user)
):

    try:
        change_user_password(
            user_id=current_user["id"],
            current_password=request.current_password,
            new_password=request.new_password
        )

        return {
            "message": "Password updated successfully."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )