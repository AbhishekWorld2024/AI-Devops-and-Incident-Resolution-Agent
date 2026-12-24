import React,{useState,useEffect} from 'react'
import {Radio,ScanSearch} from 'lucide-react'
export default function Assistant({api}){
 const [remote,R]=useState({}),[target,T]=useState('kind'),[q,Q]=useState('Is Dwell healthy? Compare the latest two memory limits.'),[answers,A]=useState([]),[busy,B]=useState(false)
 useEffect(()=>{const check=()=>api('sandbox').then(R).catch(()=>R({message:'Sandbox status unavailable'}));check();const t=setInterval(check,10000);return()=>clearInterval(t)},[])
 async function ask(evt){
  evt.preventDefault()
  if(busy||q.trim().length<3)return
  B(true)
  const question=q.trim()
  try{
   const data=await api('ask','POST',{question,target})
   A(prev=>[{question,target,...data},...prev].slice(0,8))
   Q('')
  }catch(err){A(prev=>[{question,target,answer:'Investigation unavailable. Check the selected cluster and MCP worker.'},...prev])}
  finally{B(false)}
 }
 return <section className="grid copilot">
 <article><h2><ScanSearch/> Ask about Dwell</h2>
 <p className="sub">Each question starts a new read-only check. Answers use current cluster data and local runbooks.</p>
 <form onSubmit={ask}><select aria-label="Cluster" value={target} onChange={e=>T(e.target.value)} disabled={busy}><option value="kind">Local Kubernetes</option><option value="openshift" disabled={!remote.connected}>OpenShift Sandbox</option></select>
 <textarea aria-label="Question" value={q} maxLength={800} minLength={3} required onChange={e=>Q(e.target.value)} placeholder="Ask about pod health, restarts or a deployment change…" />
 <div className="row"><button type="button" className="text" onClick={()=>Q('How does the earlier OOMKilled incident compare with current pod health?')}>Compare with the OOM incident</button><button disabled={busy||!q.trim()||(target==='openshift'&&!remote.connected)} className="primary">{busy?'Checking evidence…':'Ask agent'}</button></div></form>
 {answers.map((a,i)=><section className="answer" key={i}><small>{a.target} · {a.question}</small>{a.evidence&&<p className={a.evidence.issue?'notice':'ok'}>{a.evidence.ready}/{a.evidence.desired} available · {a.evidence.limit} memory limit · {a.evidence.issue||'No pod failure observed'}</p>}<p>{a.answer}</p>
 {a.evidence&&<details><summary>Cluster evidence</summary><pre>{JSON.stringify(a.evidence,null,2)}</pre></details>}
 {a.sources?.map(s=><details key={s.file}><summary>Reference · {s.file}</summary><p>{s.excerpt}</p></details>)}</section>)}</article>
 <article><h2><Radio/> OpenShift Sandbox</h2><p>{remote.connected?remote.project:remote.message||'Checking connection…'}</p>
 {remote.connected&&<><p>{remote.ready}/{remote.desired} available · {remote.issue||'No pod failure observed'}</p>{remote.url&&<a href={remote.url} target="_blank" rel="noreferrer">Open Dwell route</a>}</>}
 <p className="sub">The Mac checks the Sandbox every 15 seconds while the console runs. Two consecutive failures trigger investigation. Recovery is disabled on this target.</p>
 {remote.reports?.map(r=><details key={r.time}><summary>{new Date(r.time*1000).toLocaleString()} · {r.evidence.issue}</summary><p>{r.answer}</p><pre>{JSON.stringify(r.evidence,null,2)}</pre></details>)}
 </article></section>
}
