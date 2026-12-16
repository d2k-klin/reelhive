import {useState} from 'react';
import {useLocation, useNavigate} from 'react-router-dom';
import {useMutation, useQuery} from '@tanstack/react-query';
import {ArrowRight, Plus, Trash2} from 'lucide-react';
import {ApiError, request, type Run} from '../api/client';
import type {components} from '../api/schema';
import {ErrorNote, Field} from '../components/common';
import './recap.css';

type Plan = components['schemas']['Recap'];
type Sources = components['schemas']['RecapRequest'];
const currentYear = new Date().getUTCFullYear();
const lines = (text:string) => text.split('\n').map(line=>line.trim()).filter(Boolean);

function message(error:unknown) {
  if (error instanceof ApiError && Array.isArray(error.detail)) {
    return error.detail.map(issue=>[issue.loc.slice(1).join(' '),issue.msg].join(' ')).join('. ');
  }
  return error;
}

export function RecapPage() {
  const navigate = useNavigate();
  const copy = useLocation().state?.recap as Plan | undefined;
  const [plan,setPlan] = useState<Plan | undefined>(copy);
  const [project,setProject] = useState(copy?.project || '');
  const [year,setYear] = useState(String(copy?.year || currentYear));
  const [repos,setRepos] = useState('');
  const [notes,setNotes] = useState('');
  const [portfolio,setPortfolio] = useState(true);
  const [milestones,setMilestones] = useState(true);
  const health = useQuery({queryKey:['health'],queryFn:()=>request<{credit_disabled:boolean}>('/health')});
  const analyze = useMutation({
    mutationFn:(sources:Sources)=>request<Plan>('/recaps/analyze','POST',sources),
    onSuccess:data=>{setPlan(data); window.scrollTo(0,0);},
  });
  const render = useMutation({
    mutationFn:(value:Plan)=>request<Run>('/recaps','POST',value),
    onSuccess:run=>navigate('/runs/'+run.id),
  });
  function update(index:number, change:Partial<Plan['moments'][number]>) {
    if (plan) setPlan({...plan,moments:plan.moments.map((item,i)=>i===index?{...item,...change}:item)});
  }
  return <div className="recap">
    <div className="page-heading"><div>
      <div className="eyebrow">{plan?'02 / REVIEW':'01 / SOURCES'}</div>
      <h1>Year in Review</h1>
      <p>{plan?'Check every name, number and headline before it goes on screen.':'Celebrate the projects, publications and people that made your year.'}</p>
    </div></div>
    <div className="recap-layout">
      {!plan ? <form onSubmit={event=>{
        event.preventDefault();
        analyze.mutate({year:Number(year),project:project.trim()||null,repos:lines(repos),
          highlights:lines(notes).map(note=>note.replace(/^[-*•]\s+/,'')),portfolio,milestones});
      }}>
        <fieldset disabled={analyze.isPending}>
          <div className="row">
            <Field label="Year"><input type="number" min={1971} max={currentYear} required value={year} onChange={e=>setYear(e.target.value)}/></Field>
            <Field label="Project or team"><input maxLength={40} placeholder="Optional" value={project} onChange={e=>setProject(e.target.value)}/></Field>
          </div>
          <Field label="Git projects" hint="Up to 10 local Git folders or public GitHub URLs, one per line. You can also use highlights alone.">
            <textarea rows={3} value={repos} onChange={e=>setRepos(e.target.value)} placeholder={'~/projects/website\nhttps://github.com/owner/project'}/>
          </Field>
          <Field label="Personal highlights" hint="One win per line, up to 8. Each gets its own scene of up to 80 characters.">
            <textarea rows={4} value={notes} onChange={e=>setNotes(e.target.value)} placeholder={'Welcomed our first 100 customers\nRan a workshop for new contributors'}/>
          </Field>
          <label className="check"><input type="checkbox" checked={portfolio} onChange={e=>setPortfolio(e.target.checked)}/>Find apps, tools, games and publications in local sites</label>
          <label className="check"><input type="checkbox" checked={milestones} onChange={e=>setMilestones(e.target.checked)}/>Suggest milestones from Git history</label>
          <small>Local analysis uses committed files. Public URLs send requests to GitHub for commit history only. Suggested milestones may include commit subjects.</small>
          <ErrorNote error={message(analyze.error)}/>
          <button disabled={!repos.trim()&&!notes.trim()}>{analyze.isPending?'Analyzing…':'Review highlights'} <ArrowRight size={17}/></button>
        </fieldset>
      </form> : <form onSubmit={event=>{event.preventDefault();render.mutate(plan);}}>
        <fieldset disabled={render.isPending}>
          <Field label="Opening title"><input required maxLength={40} value={plan.project} onChange={e=>setPlan({...plan,project:e.target.value})}/></Field>
          {plan.moments.map((moment,i)=><div className="recap-item" key={i}>
            <div className="eyebrow">{String(i+1).padStart(2,'0')} {moment.kicker && ' / '+moment.kicker}</div>
            <button type="button" className="icon" aria-label={'Remove moment '+(i+1)} disabled={plan.moments.length===1}
              onClick={()=>setPlan({...plan,moments:plan.moments.filter((_,index)=>index!==i)})}><Trash2 size={16}/></button>
            <input aria-label={'Headline '+(i+1)} required maxLength={40} value={moment.headline} onChange={e=>update(i,{headline:e.target.value})}/>
            <textarea aria-label={'Supporting text '+(i+1)} rows={2} required maxLength={80} value={moment.subline} onChange={e=>update(i,{subline:e.target.value})}/>
            {moment.monthly && <small>{moment.kicker==='Our growing archive'?'Cumulative publications':'Monthly commits'}, Jan–Dec<br/>{moment.monthly.join(' · ')}</small>}
          </div>)}
          <button type="button" className="secondary" disabled={plan.moments.length>=26}
            onClick={()=>setPlan({...plan,moments:[...plan.moments,{headline:'Another win',subline:''}]})}><Plus size={16}/>Add a highlight</button>
          <p>We’ll close with a thank-you and a toast to {plan.year+1}.</p>
          <Field label="Video format"><select value={plan.format} onChange={e=>setPlan({...plan,format:e.target.value as Plan['format']})}>
            <option value="9:16">Portrait · 9:16</option><option value="16:9">Landscape · 16:9</option><option value="1:1">Square · 1:1</option>
          </select></Field>
          <label className="check"><input type="checkbox" disabled={health.data?.credit_disabled} checked={!!plan.mr_d&&!health.data?.credit_disabled}
            onChange={e=>setPlan({...plan,mr_d:e.target.checked})}/>Include the Mr.D end credit{health.data?.credit_disabled?' (disabled in settings)':''}</label>
          <ErrorNote error={message(render.error)}/>
          <div className="toolbar"><button type="button" className="secondary" onClick={()=>{setPlan(undefined);render.reset();window.scrollTo(0,0);}}>Back to sources</button>
            <button>{render.isPending?'Starting…':'Create year in review'} <ArrowRight size={17}/></button></div>
        </fieldset>
      </form>}
      <aside>
        <div className="recap-cover"><span>YEAR IN REVIEW</span><strong>{plan?.year||year||currentYear}</strong><b>{plan?.project||project||'Our year together'}</b></div>
        <h2>{plan?plan.moments.length+(plan.moments.length===1?' highlight':' highlights'):'From your year to a video'}</h2>
        <p>{plan?'Edit or remove any highlight. The render uses your reviewed list, even if your repositories change.':'Review suggested stats, milestones and your own wins. ReelHive turns them into animated cards with an uplifting soundtrack.'}</p>
        <small>Music only · No AI key needed</small>
      </aside>
    </div>
  </div>;
}
