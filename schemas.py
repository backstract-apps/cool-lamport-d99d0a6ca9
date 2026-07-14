from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class ConversionJobs(BaseModel):
    file_upload_id: int
    status: str
    output_filename: Optional[str]=None
    output_storage_path: Optional[str]=None
    started_at_dt: Optional[Any]=None
    completed_at_dt: Optional[Any]=None
    error_message: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadConversionJobs(BaseModel):
    file_upload_id: int
    status: str
    output_filename: Optional[str]=None
    output_storage_path: Optional[str]=None
    started_at_dt: Optional[Any]=None
    completed_at_dt: Optional[Any]=None
    error_message: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class FileUploads(BaseModel):
    user_id: int
    original_filename: str
    file_size_kb: int
    storage_path: str
    uploaded_at_dt: Optional[Any]=None


class ReadFileUploads(BaseModel):
    user_id: int
    original_filename: str
    file_size_kb: int
    storage_path: str
    uploaded_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: int
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: int
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostConversionJobs(BaseModel):
    file_upload_id: int = Field(...)
    status: str = Field(..., max_length=50)
    output_filename: Optional[str]=None
    output_storage_path: Optional[str]=None
    started_at_dt: Optional[str]=None
    completed_at_dt: Optional[str]=None
    error_message: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: int = Field(...)
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostFileUploads(BaseModel):
    user_id: int = Field(...)
    original_filename: str = Field(..., max_length=255)
    file_size_kb: int = Field(...)
    storage_path: str = Field(..., max_length=100)
    uploaded_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFileUploadsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    original_filename: str = Field(..., max_length=255)
    file_size_kb: Union[int, float] = Field(...)
    storage_path: str = Field(..., max_length=100)
    uploaded_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutConversionJobsId(BaseModel):
    id: str = Field(..., max_length=100)
    file_upload_id: Union[int, float] = Field(...)
    status: str = Field(..., max_length=50)
    output_filename: Optional[str]=None
    output_storage_path: Optional[str]=None
    started_at_dt: Optional[str]=None
    completed_at_dt: Optional[str]=None
    error_message: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetFileUploadsIdQueryParams(BaseModel):
    """Query parameter validation for get_file_uploads_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetConversionJobsIdQueryParams(BaseModel):
    """Query parameter validation for get_conversion_jobs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFileUploadsIdQueryParams(BaseModel):
    """Query parameter validation for delete_file_uploads_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteConversionJobsIdQueryParams(BaseModel):
    """Query parameter validation for delete_conversion_jobs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
