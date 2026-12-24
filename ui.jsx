import Assistant from './assistant'
import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {Activity,ArrowUpRight,Box,Cpu,Radio,TriangleAlert,RefreshCw,ChevronRight,X,Building2,ScanSearch,Download,ShieldCheck,History,Layers,CheckCircle2} from 'lucide-react'
const el=document.querySelector('#root')
async function api(path,method='GET',payload){
 const r=await fetch('/api/'+path,{method,body:payload?JSON.stringify(payload):undefined,headers:{'X-Dwell':el.dataset.key,'Content-Type':'application/json'}})
 if(!r.ok)throw Error('Request failed ('+r.status+'). Refresh and check the current deployment.')
 return r.json()
}
const tm=t=>new Date(t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})
const test=r=>r.evidence.alert==='DwellPipelineTest'
const label=r=>test(r)?'Monitoring pipeline test':r.evidence.alert||r.evidence.reason
function Chart({rows}){
 if(!rows?.length)return <p>Waiting for Prometheus samples…</p>
 const max=Math.max(64,...rows.map(x=>+x[1]))*1.1
 const xy=rows.map(([t,v],i)=>[i*700/Math.max(1,rows.length-1),145-140*v/max])
 return <><div className="plot"><aside>{[1,.75,.5,.25,0].map(n=><span key={n}>{Math.round(max*n)}</span>)}</aside>
 <svg viewBox="0 0 700 150" preserveAspectRatio="none"><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#3665ff" stopOpacity=".24"/><stop offset="1" stopColor="#3665ff" stopOpacity=".01"/></linearGradient></defs>
 {[5,40,75,110,145].map(y=><path key={y} stroke="#dfe5ee" strokeDasharray="4 4" d={'M0 '+y+'H700'}/>)}
 <polygon points={'0,145 '+xy.join(' ')+' 700,145'} fill="url(#fill)"/><polyline points={xy.join(' ')} fill="none" stroke="#365de8" strokeWidth="2.4" vectorEffect="non-scaling-stroke"/></svg></div>
 <div className="axis">{[0,.25,.5,.75,1].map(f=><span key={f}>{tm(rows[Math.round((rows.length-1)*f)][0])}</span>)}</div></>
}
function App(){
 const [s,set]=useState(null),[tab,T]=useState('Overview'),[mins,M]=useState(15),[sel,S]=useState(''),[busy,B]=useState(''),[msg,N]=useState(''),[err,E]=useState(''),[filter,F]=useState('All'),[choice,C]=useState(''),[confirm,K]=useState('')
 async function refresh(){try{set({...await api('state?minutes='+mins),at:Date.now()});E('')}catch(e){E(e.message)}}
 useEffect(()=>{refresh();const i=setInterval(refresh,10000);return()=>clearInterval(i)},[mins])
 useEffect(()=>{const key=e=>{if(e.key==='Escape')close()};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[])
 function close(){S('');C('');K('')}
 async function act(path){B('Working…');N('');try{const r=await api(path,'POST');await refresh();if(r.id){S(r.id);C('');K('')}else N('No matching pod failure detected. Prometheus monitoring remains active.')}catch(e){N(e.message)}finally{B('')}}
 if(!s)return <main>{err||'Connecting to the Dwell cluster…'}</main>
 const records=s.reports,r=records.find(a=>a.id===sel),e=r?.evidence,ready=s.ready>0&&s.http===200&&!err
 const memory=s.series?.at(-1)?.[1],active=s.alerts?.filter(a=>a.state==='firing'&&a.labels.severity!=='test'),pending=records.filter(x=>x.status==='pending')
 const cards=[[Box,'Ready replicas',s.ready==null?'—':s.ready+' / '+s.desired,'Deployment · dwell'],[Cpu,'Memory used',memory?Math.round(memory)+' MiB':'—','Limit '+(s.config?.[1]||'—')],[TriangleAlert,'Firing alerts',active?.length??'—','Excludes synthetic tests'],[History,'Mean resolution',s.metrics.mttr_seconds?Math.floor(s.metrics.mttr_seconds/60)+'m '+Math.round(s.metrics.mttr_seconds%60)+'s':'—',records.filter(x=>x.status==='resolved').length+' resolved · includes approval']]
 return <><header><div><strong><Activity/>Dwell <i>Ops</i></strong><nav>{['Overview','Ask AI','Investigations','Workload'].map(t=><button key={t} className={t===tab?'on':''} onClick={()=>T(t)}>{t}</button>)}</nav><a className="app" target="_blank" href="http://127.0.0.1:3000"><Building2/>Apartment dashboard <ArrowUpRight/></a></div></header>
 <main><div className="row hero"><div><small>{tab==='Ask AI'?'DWELL OPS　 /　 READ ONLY':'LOCAL KUBERNETES　 /　 DWELL-LAB'}</small><h1>{tab==='Overview'?'Apartment dashboard':tab} {tab==='Overview'&&<em className={ready?'ok':'warn'}>● {ready?'Healthy':'Check service'}</em>}</h1></div>
 <div className="row" style={{display:tab==='Ask AI'?'none':'flex'}}><span className="sub">{new Date(s.at).toLocaleTimeString()}</span><button aria-label="Refresh" onClick={refresh}><RefreshCw/></button><button className="primary" disabled={!!busy} onClick={()=>act('investigate')}><ScanSearch/>{busy||'Investigate now'}</button></div></div>
 {(err||s.errors.length>0)&&<p className="notice">Data unavailable · {err||s.errors.join(', ')}</p>}
 {msg&&<p className="notice">{msg}</p>}
 {active?.map((a,i)=><p className="notice" key={i}>{a.labels.alertname} · firing since {tm(Date.parse(a.activeAt)/1000)}</p>)}
 {pending.map(x=><button key={x.id} onClick={()=>S(x.id)}>Review approval · {label(x)}</button>)}
 {tab==='Overview'&&<><section className="cards">{cards.map(([Ic,n,v,c])=><article key={n}><div className="row title">{n}<Ic/></div><b>{v}</b><span className="sub">{c}</span></article>)}</section>
 <section className="grid"><article><div className="row"><h2>Memory usage <span className="sub">MiB</span></h2><select aria-label="Time range" value={mins} onChange={x=>M(+x.target.value)}>{[15,60,180].map(m=><option key={m} value={m}>Last {m} min</option>)}</select></div><Chart rows={s.series}/></article>
 <article><h2><Radio/> Investigation agent</h2>
 <dl>{[['Prometheus',s.alerts?'Connected':'Unavailable'],['Last agent poll',s.lag!=null?Math.round(s.lag)+'s ago':'Unknown'],['Model configured','Qwen 2.5 · 1.5B'],['Recovery','Human approval']].map(([n,v])=><div className="row" key={n}><dt>{n}</dt><dd>{v}</dd></div>)}</dl>
 <div className="links"><a target="_blank" href="http://127.0.0.1:3001/d/dwell-ops/dwell-e280a2-incident-monitoring">Grafana <ArrowUpRight/></a><a target="_blank" href="http://127.0.0.1:9090/alerts">Prometheus <ArrowUpRight/></a></div></article></section></>}
 {tab==='Ask AI'?<Assistant api={api}/>:tab==='Workload'?<article><h2><Layers/> Dwell · {s.config?.join(' / ')} · HTTP {s.http||'unavailable'}</h2>{s.pods?.map(p=><div key={p.name}><h3>{p.name}</h3>{p.containers.map(c=><div key={c.name}><p>{p.phase} · {c.ready?'Ready':'Not ready'} · {c.restartCount} restarts</p><pre>{JSON.stringify(c.state,null,2)}</pre></div>)}</div>)}</article>:
 <article className="list"><div className="row"><h2>{tab==='Overview'?'Recent investigations':'Investigation history'}</h2>{tab==='Overview'?<button className="text" onClick={()=>T('Investigations')}>View all <ChevronRight/></button>:<select value={filter} onChange={x=>F(x.target.value)}>{['All','Incidents','Tests'].map(n=><option key={n}>{n}</option>)}</select>}</div>
 {records.filter(x=>tab==='Overview'||filter==='All'||test(x)===(filter==='Tests')).slice(0,tab==='Overview'?4:100).map(x=><button className="record" key={x.id} onClick={()=>S(x.id)}><span className="mark">{test(x)?<Radio/>:<ShieldCheck/>}</span><span><strong>{label(x)}</strong><small>{x.evidence.current?.[0]} · {new Date(x.detected*1000).toLocaleString()}</small></span><span className="sub">{x.investigation_seconds.toFixed(2)}s</span><em className={test(x)?'blue':x.status==='resolved'?'ok':'warn'}>{test(x)?'Synthetic':x.status}</em><ChevronRight/></button>)}
 {!records.length&&<p>No investigations recorded.</p>}</article>}
 </main>
 {r&&<div className="shade" onClick={close}><article role="dialog" aria-label="Incident detail" onClick={x=>x.stopPropagation()}><div className="row"><small>INVESTIGATION / {r.id.slice(0,8)}</small><button aria-label="Close" onClick={close}><X/></button></div><h1>{label(r)}</h1><p>{r.diagnosis}</p>
 <h3>AI analysis at detection</h3>{!test(r)&&e.reason==='OOMKilled'&&/synthetic|DwellPipelineTest/i.test(r.narrative)?<p className="notice">The original model summary confused this real OOM termination with a synthetic test. Use the Kubernetes evidence below. The original text remains in the downloaded report.</p>:<p>{r.narrative}</p>}<h3>Deployment evidence</h3><p>{e.pod} · {e.current?.join(' / ')} {e.exit_code?'· Exit '+e.exit_code:''}</p>
 {r.verification&&<p className="ok">Recovery · {r.action} · {r.verification}</p>}
 {['logs','events'].map(k=><details key={k}><summary>{k==='logs'?'Pod logs':'Kubernetes events'}</summary><pre>{e[k]}</pre></details>)}
 {r.status==='pending'&&<><h3>Approve a recovery</h3><p>Choose a change for the local Dwell deployment. The agent rechecks live evidence before applying it.</p>{[...r.actions,'reject'].map(a=><button key={a} onClick={()=>{C(a);K('')}}>{a==='memory'?'Restore 512 MiB':a==='rollback'?'Roll back to 1.0.8':'Reject'}</button>)}{choice&&<p>Type kind-{choice} to confirm <input value={confirm} onChange={x=>K(x.target.value)}/><button className="primary" disabled={!!busy||confirm!=='kind-'+choice} onClick={()=>act('decision/'+r.id+'/'+choice+'?confirm='+confirm)}>{busy||'Confirm'}</button></p>}</>}
 {r.status==='review'&&!test(r)&&<button onClick={()=>{close();act('investigate')}}>Recheck for eligible recovery</button>}
 <a download={r.id+'.json'} href={'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(r,null,2))}><Download/> Download report</a></article></div>}</>
}
createRoot(el).render(<App/>)
