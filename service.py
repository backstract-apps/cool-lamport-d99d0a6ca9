from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def get_file_uploads(
    request: Request,
    db: Session,
):

    query = db.query(models.FileUploads)

    file_uploads_all = query.all()
    file_uploads_all = (
        [new_data.to_dict() for new_data in file_uploads_all]
        if file_uploads_all
        else file_uploads_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"file_uploads_all": file_uploads_all},
    }
    return res


async def get_file_uploads_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FileUploads)
    query = query.filter(and_(models.FileUploads.id == id))

    file_uploads_one = query.first()

    file_uploads_one = (
        (
            file_uploads_one.to_dict()
            if hasattr(file_uploads_one, "to_dict")
            else vars(file_uploads_one)
        )
        if file_uploads_one
        else file_uploads_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"file_uploads_one": file_uploads_one},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """F95QX-__f3mCklIJdfk6vDCO_m_2rFK3P9VhrC-Ns0k=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_conversion_jobs(
    request: Request,
    db: Session,
):

    query = db.query(models.ConversionJobs)

    conversion_jobs_all = query.all()
    conversion_jobs_all = (
        [new_data.to_dict() for new_data in conversion_jobs_all]
        if conversion_jobs_all
        else conversion_jobs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversion_jobs_all": conversion_jobs_all},
    }
    return res


async def get_conversion_jobs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ConversionJobs)
    query = query.filter(and_(models.ConversionJobs.id == id))

    conversion_jobs_one = query.first()

    conversion_jobs_one = (
        (
            conversion_jobs_one.to_dict()
            if hasattr(conversion_jobs_one, "to_dict")
            else vars(conversion_jobs_one)
        )
        if conversion_jobs_one
        else conversion_jobs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversion_jobs_one": conversion_jobs_one},
    }
    return res


async def post_conversion_jobs(
    request: Request,
    db: Session,
    raw_data: schemas.PostConversionJobs,
):
    file_upload_id: Union[int, float] = raw_data.file_upload_id
    status: str = raw_data.status
    output_filename: str = raw_data.output_filename
    output_storage_path: str = raw_data.output_storage_path
    started_at_dt: str = convert_to_datetime(raw_data.started_at_dt)
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    error_message: str = raw_data.error_message
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "created_at_dt": created_at_dt,
        "error_message": error_message,
        "started_at_dt": started_at_dt,
        "file_upload_id": file_upload_id,
        "completed_at_dt": completed_at_dt,
        "output_filename": output_filename,
        "output_storage_path": output_storage_path,
    }
    new_conversion_jobs = models.ConversionJobs(**record_to_be_added)
    db.add(new_conversion_jobs)
    db.commit()
    db.refresh(new_conversion_jobs)
    conversion_jobs_inserted_record = new_conversion_jobs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversion_jobs_inserted_record": conversion_jobs_inserted_record},
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "last_login_dt": last_login_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "last_login_dt": last_login_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def post_file_uploads(
    request: Request,
    db: Session,
    raw_data: schemas.PostFileUploads,
):
    user_id: Union[int, float] = raw_data.user_id
    original_filename: str = raw_data.original_filename
    file_size_kb: Union[int, float] = raw_data.file_size_kb
    storage_path: str = raw_data.storage_path
    uploaded_at_dt: str = convert_to_datetime(raw_data.uploaded_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "file_size_kb": file_size_kb,
        "storage_path": storage_path,
        "uploaded_at_dt": uploaded_at_dt,
        "original_filename": original_filename,
    }
    new_file_uploads = models.FileUploads(**record_to_be_added)
    db.add(new_file_uploads)
    db.commit()
    db.refresh(new_file_uploads)
    file_uploads_inserted_record = new_file_uploads.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"file_uploads_inserted_record": file_uploads_inserted_record},
    }
    return res


async def put_file_uploads_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFileUploadsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    original_filename: str = raw_data.original_filename
    file_size_kb: Union[int, float] = raw_data.file_size_kb
    storage_path: str = raw_data.storage_path
    uploaded_at_dt: str = convert_to_datetime(raw_data.uploaded_at_dt)

    query = db.query(models.FileUploads)
    query = query.filter(and_(models.FileUploads.id == id))
    file_uploads_edited_record = query.first()

    if file_uploads_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "file_size_kb": file_size_kb,
            "storage_path": storage_path,
            "uploaded_at_dt": uploaded_at_dt,
            "original_filename": original_filename,
        }.items():
            setattr(file_uploads_edited_record, key, value)

        db.commit()

        db.refresh(file_uploads_edited_record)

        file_uploads_edited_record = (
            file_uploads_edited_record.to_dict()
            if hasattr(file_uploads_edited_record, "to_dict")
            else vars(file_uploads_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"file_uploads_edited_record": file_uploads_edited_record},
    }
    return res


async def delete_file_uploads_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FileUploads)
    query = query.filter(and_(models.FileUploads.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        file_uploads_deleted = record_to_delete.to_dict()
    else:
        file_uploads_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"file_uploads_deleted": file_uploads_deleted},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def put_conversion_jobs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutConversionJobsId,
):
    id: str = raw_data.id
    file_upload_id: Union[int, float] = raw_data.file_upload_id
    status: str = raw_data.status
    output_filename: str = raw_data.output_filename
    output_storage_path: str = raw_data.output_storage_path
    started_at_dt: str = convert_to_datetime(raw_data.started_at_dt)
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    error_message: str = raw_data.error_message
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ConversionJobs)
    query = query.filter(and_(models.ConversionJobs.id == id))
    conversion_jobs_edited_record = query.first()

    if conversion_jobs_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "created_at_dt": created_at_dt,
            "error_message": error_message,
            "started_at_dt": started_at_dt,
            "file_upload_id": file_upload_id,
            "completed_at_dt": completed_at_dt,
            "output_filename": output_filename,
            "output_storage_path": output_storage_path,
        }.items():
            setattr(conversion_jobs_edited_record, key, value)

        db.commit()

        db.refresh(conversion_jobs_edited_record)

        conversion_jobs_edited_record = (
            conversion_jobs_edited_record.to_dict()
            if hasattr(conversion_jobs_edited_record, "to_dict")
            else vars(conversion_jobs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversion_jobs_edited_record": conversion_jobs_edited_record},
    }
    return res


async def delete_conversion_jobs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ConversionJobs)
    query = query.filter(and_(models.ConversionJobs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        conversion_jobs_deleted = record_to_delete.to_dict()
    else:
        conversion_jobs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversion_jobs_deleted": conversion_jobs_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """F95QX-__f3mCklIJdfk6vDCO_m_2rFK3P9VhrC-Ns0k="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """F95QX-__f3mCklIJdfk6vDCO_m_2rFK3P9VhrC-Ns0k="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaWdudXBmcmVlQG1heXNvbi5kZXYiLCAidXNlcl9pZCI6ICIxNGE4YmJlZDAzY2U0NzE1OGRhN2YyNjZmNzlmOGRlOSIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICIxNGE4YmJlZDAzY2U0NzE1OGRhN2YyNjZmNzlmOGRlOSIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4NDYwOTYyNSwgImV4cGlyeV90aW1lIjogMTc4NDYwOTYyNX2FClObZYxi0q8vZLvkCVMPUJtaFV2PERc62rxE6lqceNoNLZlPaFR4Qyegk0DCdWtVzyaMycWzOpApd_RNwjIG",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_544a9d7cf0584610a095514f20f7c170",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
