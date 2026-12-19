import React, {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, Check, Download, Info, Play, RotateCcw, X} from 'lucide-react'
import './style.css'

const steps=['Return rates','Association rules','Visit groups','Decision tree']
const number=n=>n.toLocaleString('en-US')
const pct=(x,n=2)=>(x*100).toFixed(n)+'%'
const offline=Boolean(window.RETURN30)
const tips=[
  'Start with the first and last bars. Each visit counts once, so one patient can appear more than once. Choose 1–3 days to compare only short stays, then return to All stays. This is an OLAP slice.',
  'Apriori counts combinations level by level. FP-Growth stores common sequences in a tree. Both found the same seven rules. Lift compares the matching group with the whole sample. A rule alone cannot tell us why a patient returned.',
  'K-means used five measurements without seeing the answer. The average number of prior stays is highest in Group 5. Only after forming the groups did we count early returns.',
  'Compare the two thresholds. At 0.35 the tree catches 10 returns. Choosing 0.15 catches 47, with 213 false alarms. The clearest result is a group pattern. The tree is too weak for individual decisions.'
]

function Options({name,values,value,change}){
  return <div className="choices" role="group" aria-label={name}>
    {values.map(x=><button key={x} aria-pressed={value===x} onClick={()=>change(x)}>{x}</button>)}
  </div>
}
function Aside({label,metric,children}){
  return <aside><h3>{label}</h3><b className="big">{metric}</b>{children}</aside>
}
function Rates({data:d}){
  const [period,pick]=useState('All stays')
  const rows=d.slices[period]
  const total=rows.reduce((s,x)=>s+x.n,0)
  const first=rows[0],last=rows[2]
  const ratio=last.early/last.n/(first.early/first.n)
  return <>
    <h1>How do prior stays relate to readmission?</h1>
    <p className="lede">Patients returned in under 30 days after <strong>{number(d.early)} of {number(d.n)} visits ({pct(d.early/d.n)})</strong>.</p>
    <div className="figure">
      <div className="plot">
        <div className="control"><h2>Length of stay</h2><Options name="Length of stay" values={['All stays','1–3 days','4–6 days','7–14 days']} value={period} change={pick}/></div>
        <div className="columns bars"><span>Prior stays</span><span>Early return rate</span><span>Early / total</span></div>
        {rows.map((r,i)=><div className="row bars" key={r.band}>
          <b>{r.band}</b><div className="bar"><i style={{width:(r.early/r.n/.35*100)+'%'}} className={i===2?'accent':''}/><strong>{pct(r.early/r.n)}</strong></div><span>{r.early} / {number(r.n)}</span>
        </div>)}
        <p className="caption">Prior stays count admissions in the previous year. The filter includes {number(total)} visits.</p>
      </div>
      <Aside label="Three or more prior stays" metric={ratio.toFixed(1)+'×'}>
        <p>The early return rate was {ratio.toFixed(1)} times the rate for visits with no prior stays.</p>
        <small>{last.early} of {number(last.n)} visits in this group led to an early return.</small>
      </Aside>
    </div>
  </>
}
function Rules({data:d}){
  const m=d.mining, rules=m.rules
  const [which,pick]=useState(0), r=rules[which]
  return <>
    <h1>Which conditions occur with early returns?</h1>
    <p className="lede">Apriori and FP-Growth agreed on <strong>{number(m.patterns)} frequent itemsets</strong> and <strong>{rules.length} rules</strong>.</p>
    <div className="figure">
      <div className="plot">
        <div className="control"><h2>Rule ranked by lift</h2><Options name="Rule number" values={rules.map((_,i)=>i+1)} value={which+1} change={n=>pick(n-1)}/></div>
        <div className="condition">{r.items.join('  +  ')}</div>
        <div className="compare"><span>Matching visits</span><div className="bar"><i className="accent" style={{width:r.confidence/.35*100+'%'}}/><strong>{pct(r.confidence)}</strong></div></div>
        <div className="compare"><span>All visits</span><div className="bar"><i style={{width:d.early/d.n/.35*100+'%'}}/><strong>{pct(d.early/d.n)}</strong></div></div>
        <p className="caption">Support = {r.early} / {number(d.n)} ({pct(r.support)}). Confidence = {r.early} / {r.matches} ({pct(r.confidence)}).</p>
      </div>
      <Aside label="Lift relative to all visits" metric={r.lift.toFixed(3)+'×'}>
        <p>{r.early} of {r.matches} matching visits led to a return in under 30 days.</p>
        <small>This rule describes an association. It cannot establish a cause.</small>
      </Aside>
    </div>
  </>
}
function Groups({data:d}){
  const a=d.km.groups, best=a.reduce((x,y)=>x.early/x.n>y.early/y.n?x:y)
  return <>
    <h1>Which group returned most often?</h1>
    <p className="lede">K-means formed five groups using visit details. We counted early returns <strong>after grouping</strong>.</p>
    <div className="figure">
      <div className="plot">
        <div className="columns groups"><span>Group</span><span>Visits</span><span>Avg. prior stays</span><span>Early return rate</span></div>
        {a.map((r,i)=><div key={i} className={'row groups '+(r===best?'best':'')}>
          <b>{i+1}</b><span>{number(r.n)}</span><span>{r.prior.toFixed(2)}</span>
          <div className="bar"><i className={r===best?'accent':''} style={{width:r.early/r.n/.35*100+'%'}}/><strong>{pct(r.early/r.n,1)}</strong></div>
        </div>)}
        <p className="caption">Inputs include length of stay, lab tests, other procedures, medications and prior stays.</p>
      </div>
      <Aside label={'Group '+(a.indexOf(best)+1)+' had the highest rate'} metric={pct(best.early/best.n,1)}>
        <p>{best.early} of {best.n} visits led to an early return. The group averaged {best.prior.toFixed(2)} prior stays.</p>
        <small>The silhouette score of {d.km.silhouette.toFixed(3)} suggests the groups overlap.</small>
      </Aside>
    </div>
  </>
}
function Tree({data:d}){
  const [value,setValue]=useState(.35), t=d.tree
  const {tp,tn,fp,fn}=t.choices.find(x=>x.cutoff===value)
  return <>
    <h1>Can a decision tree spot early returns?</h1>
    <p className="lede">The tree trained on <strong>{number(t.train)} visits</strong> and faced <strong>{number(t.test)} test visits</strong>. No patient appeared in both sets.</p>
    <div className="figure">
      <div className="plot">
        <div className="control"><h2>Score threshold</h2><Options name="Score threshold" values={t.choices.map(x=>x.cutoff)} value={value} change={setValue}/></div>
        <table><thead><tr><th>Actual outcome</th><th>Predicted early</th><th>Predicted other</th></tr></thead>
        <tbody><tr><th>Early return</th><td className="good">{tp}<em>Caught</em></td><td>{fn}<em>Missed</em></td></tr>
        <tr><th>Other</th><td className="bad">{fp}<em>False alarms</em></td><td>{number(tn)}<em>Correct</em></td></tr></tbody></table>
        <p className="caption">Accuracy {pct((tp+tn)/t.test)}. Always predicting “other” gives {pct(1-t.positive/t.test)}. ROC-AUC {t.auc.toFixed(3)}.</p>
      </div>
      <Aside label="Early returns detected" metric={tp+' of '+t.positive}>
        <p>Recall was {pct(tp/t.positive,1)}. The tree missed {fn} early returns and raised {fp} false alarms.</p>
        <small>{value===.35?'A lower threshold flags more visits. Try 0.15 to see what changes.':'The lower threshold catches more returns but also creates more false alarms.'}</small>
      </Aside>
    </div>
  </>
}
const panels=[Rates,Rules,Groups,Tree]
function About({data:d,close}){
  const dialog=useRef()
  useEffect(()=>{dialog.current.showModal()},[])
  return <dialog ref={dialog} onClose={close} onClick={e=>{if(e.target===dialog.current)dialog.current.close()}}>
    <div className="details">
      <button className="close" aria-label="Close study details" onClick={()=>dialog.current.close()}><X size={21}/></button>
      <h2>Study details</h2>
      <p>Rahul Mahaseth<br/>Knowledge Discovery, AAT (24AM5PEKDD)</p>
      <h3>Data and preparation</h3>
      <p>We selected {number(d.n)} visits by {number(d.patients)} patients from 101,766 visits across 130 US hospitals (1999–2008). The sample keeps {d.audit.fields} fields. We labelled {number(d.audit.unknown)} missing specialties as unknown and found {d.audit.duplicates} duplicate visits.</p>
      <h3>How the study works</h3>
      <p>SQLite groups visits by prior admissions. Both rule miners use at least 1% support, 15% confidence and 1.3× lift. K-means uses five standardised inputs. The decision tree adds the diagnosis count and splits by patient.</p>
      <p>This historical sample supports coursework only. The model is unsuitable for clinical decisions.</p>
      <a href={d.source} target="_blank" rel="noreferrer">Clore et al., UCI Diabetes dataset (CC BY 4.0) <ArrowUpRight size={16}/></a>
      <a download="Return30-results.json" href={offline?'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(d,null,2)):'/api/aat'}><Download size={16}/> Download results as JSON</a>
    </div>
  </dialog>
}
function App(){
  const [data,setData]=useState(window.RETURN30),[step,go]=useState(0)
  const [busy,setBusy]=useState(false),[status,notify]=useState(''),[modal,show]=useState(false),[notes,setNotes]=useState(false)
  async function load(recompute=false){
    setBusy(true); notify('')
    try{
      const res=await fetch(recompute?'/api/aat/run':'/api/aat',{method:recompute?'POST':'GET',cache:'no-store'})
      if(!res.ok)throw new Error('Study failed')
      setData(await res.json())
      if(recompute){go(0);notify('Done')}
    }catch{notify('Reopen START.command, then reload this page.')}
    finally{setBusy(false)}
  }
  useEffect(()=>{if(!offline)load()},[])
  const move=n=>{go(n);notify('');window.scrollTo(0,0)}
  useEffect(()=>{
    function change(e){
      if(modal||busy||e.altKey||e.metaKey||e.ctrlKey||e.shiftKey)return
      if(e.key==='ArrowRight'&&step<3)move(step+1)
      if(e.key==='ArrowLeft'&&step>0)move(step-1)
    }
    window.addEventListener('keydown',change)
    return ()=>window.removeEventListener('keydown',change)
  },[step,modal,busy])
  const Panel=panels[step]
  if(!data)return <div className="loading">{status||'Opening Return30…'}</div>
  return <>
    <header><div className="wrap top">
      <div className="word">Return<span>30</span></div>
      <span className="sub">Diabetes readmission study</span>
      <button className="light" onClick={()=>show(true)}><Info size={17}/> Study details</button>
      {offline?<span className="offline">Saved results</span>:<button className="run" disabled={busy} onClick={()=>load(true)}>{busy?'Running…':status==='Done'?<><Check size={17}/> Done</>:<><Play size={15} fill="currentColor"/> Run study</>}</button>}
    </div></header>
    <main className="wrap">
      <nav aria-label="Study sections">{steps.map((s,i)=><button key={s} onClick={()=>move(i)} aria-current={i===step?'step':undefined}><span>0{i+1}</span>{s}</button>)}</nav>
      <section key={step+status} aria-live="polite"><Panel data={data}/></section>
      <div className="navfoot">
        <button className="note" aria-expanded={notes} onClick={()=>setNotes(!notes)}><BookOpen size={17}/>{notes?'Hide notes':'Presenter notes'}</button>
        {step>0&&<button className="back" onClick={()=>move(step-1)}><ArrowLeft size={18}/>Back</button>}
        <button className="next" onClick={()=>move((step+1)%4)}>{step===3?<>Start again <RotateCcw size={17}/></>:<>{steps[step+1]} <ArrowRight size={18}/></>}</button>
      </div>
      {notes&&<p className="tips">{tips[step]}</p>}
      <footer><span>UCI Diabetes Study, 1999–2008</span><span>5,000 visits across 4,854 patients</span></footer>
      <div role="status">{status&&status!=='Done'&&status}</div>
    </main>
    {modal&&<About data={data} close={()=>show(false)}/>}
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
