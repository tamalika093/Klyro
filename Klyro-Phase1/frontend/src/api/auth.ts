import { request } from "./client";
export interface User { id:string; email:string; name:string }
export interface Project { id:string; name:string; slug:string; invite_code:string|null; role:string }
export interface AuthResult { access_token:string; token_type:string; user:User }
export const register = (body:{name:string;email:string;password:string}) => request<AuthResult>("/api/v1/auth/register",{method:"POST",body:JSON.stringify(body)});
export const login = (body:{email:string;password:string}) => request<AuthResult>("/api/v1/auth/login",{method:"POST",body:JSON.stringify(body)});
export const listProjects = () => request<{items:Project[]}>("/api/v1/auth/projects");
export const createProject = (name:string) => request<Project>("/api/v1/auth/projects",{method:"POST",body:JSON.stringify({name})});
export const joinProject = (invite_code:string) => request<Project>("/api/v1/auth/projects/join",{method:"POST",body:JSON.stringify({invite_code})});
