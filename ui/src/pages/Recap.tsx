import {useState} from 'react';
import {useLocation, useNavigate} from 'react-router-dom';
import {useMutation, useQuery} from '@tanstack/react-query';
import {ArrowRight, ArrowUp, ArrowDown, Plus, Trash2, X} from 'lucide-react';
import {ApiError, apiUrl, request, type Run} from '../api/client';
import type {components} from '../api/schema';
import {ErrorNote, Field} from '../components/common';
import './recap.css';

type Plan = components['schemas']['Recap'];
type Sources = components['schemas']['RecapRequest'];
type Track = {file:string; title:string; artist?:string};
const featured = [
  'feel-good.mp3','happy-moments.mp3','bright-eyes.mp3','catchy-swing.mp3',
  'another-august.mp3','lifewave-2k.mp3','first-light-particles.mp3','vaporware-piano.mp3','piano-acoustic-bass.mp3',
];
const imageUrl = (key:string)=>apiUrl('/recaps/media/'+key);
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
  const [directorChoice,setDirectorChoice] = useState<boolean>();
  const [direction,setDirection] = useState('');
  const directorModel = useQuery({
    queryKey:['recap-director'],queryFn:()=>request<string|null>('/recaps/director'),
    enabled:!plan,retry:false,gcTime:0,refetchOnWindowFocus:false,
  });
  const director = directorChoice ?? !!directorModel.data;
  const [capture,setCapture] = useState(true);
  const [siteUrl,setSiteUrl] = useState('');
  const [productUrls,setProductUrls] = useState('');
  const [activity,setActivity] = useState(true);
  const [githubStats,setGithubStats] = useState(false);
  const hasLocal = lines(repos).some(line=>!line.startsWith('https://'));
  const [mediaDir,setMediaDir] = useState('');
  const music = useQuery({queryKey:['music'],queryFn:()=>request<Track[]>('/music')});
  const [portfolio,setPortfolio] = useState(true);
  const [milestones,setMilestones] = useState(true);
  const health = useQuery({queryKey:['health'],queryFn:()=>request<{credit_disabled:boolean}>('/health')});
  const analyze = useMutation({
    mutationFn:(sources:Sources)=>request<Plan>('/recaps/analyze','POST',sources),
    onSuccess:data=>{setPlan({...data,narrator:true}); window.scrollTo(0,0);},
  });
  const render = useMutation({
    mutationFn:(value:Plan)=>request<Run>('/recaps','POST',value),
    onSuccess:run=>navigate('/runs/'+run.id),
  });
  function update(index:number, change:Partial<Plan['moments'][number]>) {
    if (plan) setPlan({...plan,moments:plan.moments.map((item,i)=>i===index?{...item,...change}:item)});
  }
  function move(i:number,by:number) {
    if (!plan) return;
    const moments=[...plan.moments];
    moments.splice(i+by,0,...moments.splice(i,1));
    setPlan({...plan,moments});
  }
  const upload = useMutation({
    mutationFn:({file}:{file:File; index:number})=>{
      const data = new FormData();
      data.append('file',file);
      return request<{key:string}>('/recaps/media','POST',data);
    },
    onSuccess:({key},{index})=>{
      if(plan) update(index,{images:[...new Set([...(plan.moments[index].images??[]),key])]});
    },
  });
  const showcase = plan?.template!=='classic';
  const art = [...new Set(plan?.moments.flatMap(m=>m.images?.length?m.images:m.icon?[m.icon]:[])??[])];
  const picked = plan?.cover_images?.filter(key=>art.includes(key))??[];
  const cover = picked.length ? picked : art.length>6 ? Array.from({length:6},(_,i)=>art[Math.round(i*(art.length-1)/5)]) : art;
  const tracks = music.data??[];
  const favorites = featured.flatMap(name=>tracks.filter(t=>t.file===name));
  const options = (items:Track[])=>items.map(t=><option key={t.file} value={t.file}>{t.title}{t.artist?' · '+t.artist:''}</option>);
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
          highlights:lines(notes).map(note=>note.replace(/^[-*•]\s+/,'')),portfolio,milestones,
          creative_director:director,direction:director?direction.trim():"",
          capture:portfolio&&capture&&!!repos.trim(),site_url:portfolio&&capture&&lines(repos).length===1&&siteUrl.trim()||null,
          product_urls:portfolio&&capture&&repos.trim()?lines(productUrls):[],
          activity,github_stats:activity&&githubStats&&hasLocal,media_dir:portfolio&&mediaDir.trim()||null});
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
          <label className="check"><input type="checkbox" checked={portfolio} onChange={e=>setPortfolio(e.target.checked)}/>Find apps, tools, games and publications</label>
          {portfolio&&repos.trim()&&<>
            <label className="check"><input type="checkbox" checked={capture} onChange={e=>setCapture(e.target.checked)}/>Capture missing screenshots with Playwright</label>
            {capture&&lines(repos).length===1&&<Field label="Public project website" hint="Optional. ReelHive looks for existing screenshots first, then visits linked public pages and GitHub projects as a guest. Add a site to resolve relative links.">
              <input type="url" pattern="https://.*" placeholder="https://example.com" maxLength={512} value={siteUrl} onChange={e=>setSiteUrl(e.target.value)}/>
            </Field>}
            {capture&&<details className="analysis-notes"><summary>Direct demo links (optional)</summary>
              <Field label="Product links" hint="One Name=https://… per line. Use a catalog name or repository name. Existing screenshots still take priority.">
                <textarea rows={3} value={productUrls} onChange={e=>setProductUrls(e.target.value)} placeholder="Atlas=https://play.example.com/"/>
              </Field>
            </details>}
            {capture&&lines(repos).length>1&&<small>ReelHive visits public project pages and linked GitHub repositories as a guest when screenshots are missing.</small>}
          </>}
          {portfolio&&hasLocal&&<Field label="Extra screenshot folder" hint="Optional. We’ll match files by name, such as Atlas-desktop.png, with products from your local site.">
            <input maxLength={512} value={mediaDir} onChange={e=>setMediaDir(e.target.value)} placeholder="~/projects/screenshots"/>
          </Field>}
          <label className="check"><input type="checkbox" checked={milestones} onChange={e=>setMilestones(e.target.checked)}/>Suggest milestones from Git history</label>
          {repos.trim()&&<>
            <label className="check"><input type="checkbox" checked={activity} onChange={e=>setActivity(e.target.checked)}/>Include tags, releases and pipeline activity</label>
            {activity&&hasLocal&&<label className="check"><input type="checkbox" checked={githubStats} onChange={e=>setGithubStats(e.target.checked)}/>Read releases and Actions from local projects’ GitHub origins using signed-in gh</label>}
            <small>Local Git provides tags and changes to CI files. GitHub provides published releases and workflow runs. Public repository URLs use GitHub’s API. Check commit subjects before sharing.</small>
          </>}
          <div className="recap-director">
            <label className="check"><input type="checkbox" checked={director} disabled={directorModel.isPending} onChange={e=>setDirectorChoice(e.target.checked)}/>Use AI creative director</label>
            {director ? <>
              <small><strong>{directorModel.data || 'Script model from Settings'}</strong> will receive your project name, year, focus, card text (including milestones and personal highlights) and image numbers. Images stay local. If direction fails, you’ll get the local template.</small>
              <Field label="Creative focus" hint="Optional. The director chooses the story order, cover images and short voice lines. Source numbers stay unchanged.">
                <textarea rows={2} maxLength={240} placeholder="Thank our contributors and build toward the community launch." value={direction} onChange={e=>setDirection(e.target.value)}/>
              </Field>
            </> : <small>{directorModel.isPending?'Checking model settings…':directorModel.isError?'Couldn’t load model settings. Using the local template.':'Using the local template. No recap text will be sent to a model.'}</small>}
          </div>
          {analyze.isPending&&<small role="status">{director?'Collecting highlights and directing your story…':portfolio&&capture&&repos.trim()?'Reading project history and collecting previews…':'Reading highlights…'}</small>}
          <ErrorNote error={message(analyze.error)}/>
          <button disabled={directorModel.isPending||(!repos.trim()&&!notes.trim())}>{analyze.isPending?'Analyzing…':'Review highlights'} <ArrowRight size={17}/></button>
        </fieldset>
      </form> : <form onSubmit={event=>{event.preventDefault();render.mutate(plan);}}>
        <fieldset disabled={render.isPending||upload.isPending}>
          {plan.director_status&&<div role="status" className="recap-director">
            <strong>{plan.director_status}</strong>
            <small>Review the wording before rendering. Your edits are final.</small>
            {!!picked.length&&<button type="button" className="secondary" onClick={()=>setPlan({...plan,cover_images:[]})}>Use automatic cover selection</button>}
          </div>}
          {!!plan.analysis_notes?.length&&<details className="analysis-notes"><summary>Source checks ({plan.analysis_notes.length})</summary>
            <small>Review only. Live previews show the current website. Unavailable sources are excluded from totals.</small>
            <ul>{plan.analysis_notes.map((note,i)=><li key={i}>{note}</li>)}</ul>
          </details>}
          <div className="row">
          <Field label="Template"><select value={plan.template} onChange={e=>setPlan({...plan,template:e.target.value as Plan['template']})}>
            <option value="showcase">Showcase · Images &amp; type</option><option value="classic">Classic · Color posters</option>
          </select></Field>
          <Field label="Video format"><select value={plan.format} onChange={e=>setPlan({...plan,format:e.target.value as Plan['format']})}>
            <option value="9:16">Portrait · 9:16</option><option value="16:9">Landscape · 16:9</option><option value="1:1">Square · 1:1</option>
          </select></Field>
          </div>
          <Field label="Background music"><select value={plan.music??''} onChange={e=>setPlan({...plan,music:e.target.value||null})}>
            <option value="">No music</option>
            {plan.music&&!tracks.some(t=>t.file===plan.music)&&<option value={plan.music}>{plan.music}</option>}
            <optgroup label="Year in Review picks">{options(favorites)}</optgroup>
            <optgroup label="More from the library">{options(tracks.filter(t=>!featured.includes(t.file)))}</optgroup>
          </select></Field>
          <ErrorNote error={music.error}/>
          {plan.music&&<audio key={plan.music} aria-label="Preview music" controls preload="metadata" onLoadedMetadata={e=>{e.currentTarget.volume=.35;}} src={apiUrl('/music/'+encodeURIComponent(plan.music))}/>}
          <label className="check"><input type="checkbox" checked={plan.narrator} onChange={e=>setPlan({...plan,narrator:e.target.checked})}/>Motivational narrator</label>
          {plan.narrator&&<Field label="Narrator voice" hint="Only filled notes are spoken. Clear a line to leave a pause. The first use may download local voice files.">
            <select value={plan.voice} onChange={e=>setPlan({...plan,voice:e.target.value as Plan['voice']})}>
              <option value="af_heart">Heart · Warm US</option><option value="am_michael">Michael · Steady US</option>
              <option value="bf_emma">Emma · Clear UK</option><option value="bm_fable">Fable · Storyteller UK</option>
              <option value="af_bella">Bella · Lively US</option><option value="am_fenrir">Fenrir · Deep US</option>
              <option value="af_nicole">Nicole · Soft US</option><option value="am_puck">Puck · Playful US</option>
              <option value="bf_isabella">Isabella · Poised UK</option><option value="bm_george">George · Classic UK</option>
            </select>
          </Field>}
          <div className="eyebrow">OPENING</div>
          <Field label="Opening title"><input required maxLength={40} value={plan.project} onChange={e=>setPlan({...plan,project:e.target.value})}/></Field>
          {plan.narrator&&<Field label="Opening narrator note"><textarea rows={2} maxLength={120} value={plan.opening_note} onChange={e=>setPlan({...plan,opening_note:e.target.value})}/></Field>}
          {plan.moments.map((moment,i)=><div className="recap-item" key={i}>
            <div className="eyebrow">{String(i+1).padStart(2,'0')} {moment.kicker && ' / '+moment.kicker}</div>
            <div className="toolbar">
            <button type="button" className="icon" aria-label={'Move moment '+(i+1)+' up'} disabled={i===0} onClick={()=>move(i,-1)}><ArrowUp size={16}/></button>
            <button type="button" className="icon" aria-label={'Move moment '+(i+1)+' down'} disabled={i===plan.moments.length-1} onClick={()=>move(i,1)}><ArrowDown size={16}/></button>
            <button type="button" className="icon" aria-label={'Remove moment '+(i+1)} disabled={plan.moments.length===1}
              onClick={()=>setPlan({...plan,moments:plan.moments.filter((_,index)=>index!==i)})}><Trash2 size={16}/></button></div>
            {showcase&&!moment.monthly&&<div className="recap-art">
              {moment.icon&&<button type="button" aria-label={'Remove icon from moment '+(i+1)} onClick={()=>update(i,{icon:null})}><img src={imageUrl(moment.icon)} alt=""/><X size={15}/></button>}
              {moment.images?.map((key,j)=><button type="button" key={j} aria-label={'Remove image '+(j+1)+' from moment '+(i+1)}
                onClick={()=>update(i,{images:moment.images?.filter((_,k)=>k!==j)})}><img src={imageUrl(key)} alt=""/><X size={15}/></button>)}
              {(moment.images?.length??0)<9&&<label className="add-still"><Plus size={15}/>Add image<input type="file" aria-label={'Add image to moment '+(i+1)} accept="image/png,image/webp,image/jpeg"
                onChange={e=>{const file=e.target.files?.[0]; if(file) upload.mutate({file,index:i}); e.target.value='';}}/></label>}
              {upload.variables?.index===i&&<ErrorNote error={message(upload.error)}/>}
            </div>}
            <input aria-label={'Headline '+(i+1)} required maxLength={40} value={moment.headline} onChange={e=>update(i,{headline:e.target.value})}/>
            <textarea aria-label={'Supporting text '+(i+1)} rows={2} required maxLength={80} value={moment.subline} onChange={e=>update(i,{subline:e.target.value})}/>
            {plan.narrator&&<Field label={'Narrator note '+(i+1)}><textarea rows={2} maxLength={120} value={moment.note} placeholder="Leave blank for a pause" onChange={e=>update(i,{note:e.target.value})}/></Field>}
            {moment.monthly && <small>{moment.kicker==='Our growing archive'?'Cumulative publications':'Monthly commits'}, Jan–Dec<br/>{moment.monthly.join(' · ')}</small>}
          </div>)}
          <button type="button" className="secondary" disabled={plan.moments.length>=26}
            onClick={()=>setPlan({...plan,moments:[...plan.moments,{headline:'Another win',subline:'',note:''}]})}><Plus size={16}/>Add a highlight</button>
          <div className="eyebrow">CLOSING</div>
          <Field label="Thank-you message"><textarea required rows={2} maxLength={80} value={plan.thanks} onChange={e=>setPlan({...plan,thanks:e.target.value})}/></Field>
          <Field label={'Toast to '+(plan.year+1)}><textarea required minLength={3} rows={2} maxLength={80} value={plan.toast} onChange={e=>setPlan({...plan,toast:e.target.value})}/></Field>
          {plan.narrator&&<Field label="Closing narrator note"><textarea rows={2} maxLength={120} value={plan.closing_note} onChange={e=>setPlan({...plan,closing_note:e.target.value})}/></Field>}
          <label className="check"><input type="checkbox" disabled={health.data?.credit_disabled} checked={!!plan.mr_d&&!health.data?.credit_disabled}
            onChange={e=>setPlan({...plan,mr_d:e.target.checked})}/>Include the Mr.D end credit{health.data?.credit_disabled?' (disabled in settings)':''}</label>
          <ErrorNote error={message(render.error)}/>
          <div className="toolbar"><button type="button" className="secondary" onClick={()=>{setPlan(undefined);render.reset();window.scrollTo(0,0);}}>Back to sources</button>
            <button>{render.isPending?'Starting…':'Create year in review'} <ArrowRight size={17}/></button></div>
        </fieldset>
      </form>}
      <aside>
        <div className={'recap-cover'+(showcase?' showcase-cover':'')} style={{aspectRatio:(plan?.format??'16:9').replace(':','/')}}>
          {showcase&&art.length>0&&<div className="cover-art">{cover.map(key=><img key={key} alt="" src={imageUrl(key)}/>)}</div>}<span>YEAR IN REVIEW</span><strong>{plan?.year||year||currentYear}</strong><b>{plan?.project||project||'Our year together'}</b></div>
        <h2>{plan?plan.moments.length+(plan.moments.length===1?' highlight':' highlights'):'From your year to a video'}</h2>
        <p>{plan?'Move highlights, edit the words and check every image before rendering. Your reviewed list stays with the run.':'Start with the Showcase template. Bring your icons, screenshots and story covers together with animated charts and a few words of encouragement.'}</p>
        <small>{plan&&showcase?art.length+' unique images · ':''}{plan&&!plan.music&&!plan.narrator?'Silent export · ':''}{plan?'Renders locally':director?'AI draft · Local rendering':'No AI key needed'}</small>
      </aside>
    </div>
  </div>;
}
