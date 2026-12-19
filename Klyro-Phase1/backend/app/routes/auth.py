from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from app.services.auth_service import AuthService

router=APIRouter(prefix="/api/v1/auth",tags=["Authentication"])
bearer=HTTPBearer(auto_error=False)
class RegisterBody(BaseModel):
    name:str=Field(min_length=2,max_length=100)
    email:EmailStr
    password:str=Field(min_length=10,max_length=128)
class LoginBody(BaseModel):
    email:EmailStr
    password:str=Field(min_length=1,max_length=128)
class ProjectBody(BaseModel):
    name:str=Field(min_length=2,max_length=100)
class JoinBody(BaseModel):
    invite_code:str=Field(min_length=5,max_length=100)
def service(request:Request)->AuthService:return request.app.state.auth_service
def current_user(request:Request,credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
    if not credentials: 
        from fastapi import HTTPException
        raise HTTPException(401,"Authentication required.")
    return service(request).decode(credentials.credentials)
@router.post("/register",status_code=201)
def register(body:RegisterBody,request:Request):return service(request).register(body.name,body.email,body.password)
@router.post("/login")
def login(body:LoginBody,request:Request):return service(request).login(body.email,body.password)
@router.get("/me")
def me(user=Depends(current_user)):return user
@router.get("/projects")
def list_projects(request:Request,user=Depends(current_user)):return {"items":service(request).projects(user)}
@router.post("/projects",status_code=201)
def create_project(body:ProjectBody,request:Request,user=Depends(current_user)):return service(request).create_project(user,body.name)
@router.post("/projects/join")
def join_project(body:JoinBody,request:Request,user=Depends(current_user)):return service(request).join_project(user,body.invite_code)
