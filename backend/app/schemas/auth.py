from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.enums import Role


class _PasswordMixin(BaseModel):
    password: str = Field(min_length=8, max_length=72, examples=["Str0ngPass!"])
    confirmPassword: Optional[str] = Field(default=None, description="Optional; if sent it must equal password")

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, v: str) -> str:
        if not (any(c.isupper() for c in v) and any(c.islower() for c in v) and any(c.isdecimal() for c in v) and any(not c.isalnum() and not c.isspace() for c in v)):
            raise ValueError("Include uppercase, lowercase, a number and a special character")
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v

    @model_validator(mode="after")
    def _confirm(self):
        if self.confirmPassword is not None and self.confirmPassword != self.password:
            raise ValueError("Passwords do not match")
        return self


class CandidateRegister(_PasswordMixin):
    fullName: str = Field(min_length=2, max_length=100)
    email: EmailStr


class RecruiterRegister(_PasswordMixin):
    recruiterName: str = Field(min_length=2, max_length=100)
    companyName: str = Field(min_length=2, max_length=150)
    email: EmailStr


class LoginRequest(BaseModel):
    otp: str = Field(default="",max_length=64)
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    id: str
    email: str
    role: Role
    fullName: str
    companyName: Optional[str] = None


class TokenResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    expiresIn: int
    user: UserOut


class SwaggerToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
