import { useEffect, useState } from "react";
import type { CSSProperties, FormEvent, ReactNode } from "react";
import { createProject, joinProject, listProjects, login, Project, register } from "../api/auth";

export default function AuthGate({ children }: { children: ReactNode }) {
  const [token,setToken]=useState(localStorage.getItem("klyro_token")||"");
  const [projects,setProjects]=useState<Project[]>([]);
  const [project,setProject]=useState(localStorage.getItem("klyro_project")||"");
  const [mode,setMode]=useState<"login"|"register">("login");
  const [name,setName]=useState(""); const [email,setEmail]=useState(""); const [password,setPassword]=useState("");
  const [projectName,setProjectName]=useState(""); const [invite,setInvite]=useState("");
  const [error,setError]=useState(""); const [busy,setBusy]=useState(false);
  async function refresh(){ const result=await listProjects(); setProjects(result.items); if(project && !result.items.some(p=>p.slug===project)) setProject(""); }
  useEffect(()=>{ if(token) refresh().catch(e=>{
    setError(e instanceof Error?e.message:"Could not load workspaces.");
    if((e as {status?:number}).status===401){
      localStorage.removeItem("klyro_token"); localStorage.removeItem("klyro_project");
      setToken(""); setProject("");
    }
  }); },[token]);
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setError("");try{
    const result=mode==="register"?await register({name,email,password}):await login({email,password});
    localStorage.setItem("klyro_token",result.access_token);setToken(result.access_token);
  }catch(e){setError(e instanceof Error?e.message:"Request failed");}finally{setBusy(false);}}
  async function makeProject(e:FormEvent){e.preventDefault();setBusy(true);setError("");try{const p=await createProject(projectName);localStorage.setItem("klyro_project",p.slug);setProject(p.slug);setProjects(await listProjects().then(r=>r.items));}catch(e){setError(e instanceof Error?e.message:"Could not create project");}finally{setBusy(false);}}
  async function join(e:FormEvent){e.preventDefault();setBusy(true);setError("");try{const p=await joinProject(invite);localStorage.setItem("klyro_project",p.slug);setProject(p.slug);setProjects(await listProjects().then(r=>r.items));}catch(e){setError(e instanceof Error?e.message:"Could not join project");}finally{setBusy(false);}}
  const panel:CSSProperties={width:"min(460px,calc(100vw - 32px))",margin:"9vh auto",padding:28,background:"var(--ink-1)",border:"1px solid var(--line)",borderRadius:6};
  const field:CSSProperties={display:"block",width:"100%",padding:"11px 12px",margin:"8px 0 14px",background:"var(--ink-0)",border:"1px solid var(--line-strong)",borderRadius:4};
  if(!token)return <main style={panel}><h1 style={{fontSize:28,marginBottom:8}}>Klyro</h1><p className="muted" style={{marginBottom:22}}>Shared engineering memory for coding agents.</p><h2 style={{fontSize:18}}>{mode==="login"?"Welcome back":"Create your account"}</h2><form onSubmit={submit}>{mode==="register"&&<><label>Your name<input style={field} value={name} onChange={e=>setName(e.target.value)} required minLength={2}/></label></>}<label>Email<input style={field} type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Password<input style={field} type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={mode==="register"?10:1}/></label><button className="btn btn-primary" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in":"Create account"}</button></form><p style={{marginTop:18}} className="small">{mode==="login"?"New to Klyro?":"Already registered?"} <button className="link-btn" onClick={()=>setMode(mode==="login"?"register":"login")}>{mode==="login"?"Create account":"Sign in"}</button></p>{error&&<p className="tone-fail" style={{marginTop:12}}>{error}</p>}</main>;
  if(!project)return <main style={panel}><h1 style={{fontSize:26,marginBottom:8}}>Choose a workspace</h1><p className="muted" style={{marginBottom:18}}>Create a project or join one with an invitation code.</p>{projects.map(p=><button key={p.id} className="btn btn-secondary" style={{display:"block",width:"100%",marginBottom:8,textAlign:"left"}} onClick={()=>{localStorage.setItem("klyro_project",p.slug);setProject(p.slug)}}>{p.name} · {p.role}</button>)}<form onSubmit={makeProject} style={{marginTop:20}}><h3>Create project</h3><input style={field} placeholder="Project name" value={projectName} onChange={e=>setProjectName(e.target.value)} required minLength={2}/><button className="btn btn-primary" disabled={busy}>Create workspace</button></form><form onSubmit={join} style={{marginTop:20}}><h3>Join with invite code</h3><input style={field} placeholder="Invitation code" value={invite} onChange={e=>setInvite(e.target.value)} required/><button className="btn btn-secondary" disabled={busy}>Join project</button></form><button className="link-btn" style={{marginTop:18}} onClick={()=>{localStorage.removeItem("klyro_token");localStorage.removeItem("klyro_project");setToken("");}}>Sign out</button>{error&&<p className="tone-fail">{error}</p>}</main>;
  const active=projects.find(p=>p.slug===project);
  return <><div style={{display:"flex",alignItems:"center",gap:10,padding:"8px 18px",borderBottom:"1px solid var(--line)",background:"var(--ink-1)"}}>
    <strong>Klyro</strong><span className="muted small">Workspace</span>
    <select aria-label="Switch workspace" value={project} onChange={e=>{localStorage.setItem("klyro_project",e.target.value);setProject(e.target.value);}} style={{background:"var(--ink-0)",border:"1px solid var(--line-strong)",padding:"6px 8px",color:"var(--text)"}}>
      {projects.map(p=><option key={p.id} value={p.slug}>{p.name}</option>)}
    </select>
    {active?.invite_code&&<span className="small">Invite code: <code>{active.invite_code}</code></span>}
    {active?.role==="owner"&&<span className="muted small">Owner</span>}
    <button className="link-btn small" style={{marginLeft:"auto"}} onClick={()=>{localStorage.removeItem("klyro_token");localStorage.removeItem("klyro_project");setToken("");setProject("");}}>Sign out</button>
  </div>{children}</>;
}
