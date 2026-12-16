import {useEffect, useRef, useState} from 'react';
import {ArrowLeft, ArrowRight, Copy, Plus, Redo2, Trash2, Undo2} from 'lucide-react';
import {fileUrl, type Spec} from '../api/client';
import './storyboard.css';

type Scene = Spec['scenes'][number];
type Edit = {spec: Spec; selected: number};

export function useStoryboard(saved?: Spec | null) {
  const [spec, setSpec] = useState<Spec | null>(null);
  const [selected, select] = useState(0);
  const [past, setPast] = useState<Edit[]>([]);
  const [future, setFuture] = useState<Edit[]>([]);
  useEffect(() => {
    if (!saved) return;
    setSpec(saved);
    select(i => Math.min(i, saved.scenes.length - 1));
    setPast([]);
    setFuture([]);
  }, [saved]);

  function restore(edit: Edit) {
    setSpec(edit.spec);
    select(edit.selected);
  }
  function change(next: Spec, position = selected) {
    if (!spec) return;
    setPast([...past.slice(-99), {spec, selected}]);
    setFuture([]);
    restore({spec: next, selected: position});
  }
  const undo = spec && past.length ? () => {
    setFuture([...future, {spec, selected}]);
    setPast(past.slice(0, -1));
    restore(past[past.length - 1]);
  } : undefined;
  const redo = spec && future.length ? () => {
    setPast([...past, {spec, selected}]);
    setFuture(future.slice(0, -1));
    restore(future[future.length - 1]);
  } : undefined;
  const structural = !!spec && (spec.scenes.length !== saved?.scenes.length ||
    spec.scenes.some((scene, i) => scene.index !== i + 1));
  return {spec, selected, select, change, undo, redo, structural};
}

// Draft indices identify the original assets until save. Only renumber the preview.
export function sequence(spec: Spec, coldOpen: boolean) {
  const intro_at = coldOpen && ['hook', 'problem'].includes(spec.scenes[0].template) ? 1 : 0;
  let time = intro_at ? 0 : spec.intro?.duration || 0;
  const scenes = spec.scenes.map((scene, i) => {
    const start = time;
    const duration = Math.max(.5, scene.duration_override ?? (scene.duration || 4));
    time += duration;
    if (i + 1 === intro_at) time += spec.intro?.duration || 0;
    return {...scene, start, duration, index: i + 1};
  });
  return {...spec, scenes, intro_at, duration: time + (spec.credit?.duration || 0)};
}

export function previewSpec(id: string, cut: Spec, selected: number | null) {
  const single = selected !== null;
  const previous = single && !(cut.intro && cut.intro_at === selected) ? cut.scenes[selected - 1]?.visual : null;
  const scenes = single ? [{...cut.scenes[selected], start: 0, index: 1}] : cut.scenes;
  return {...cut,
    preview_context: previous && previous.media !== 'video' ? fileUrl(id, previous.file) : null,
    theme: {...cut.theme, logo: cut.theme?.logo ? fileUrl(id, cut.theme.logo) : null},
    duration: single ? scenes[0].duration : cut.duration, music: null,
    credit: single ? null : cut.credit, intro: single ? null : cut.intro, intro_at: single ? 0 : cut.intro_at,
    scenes: scenes.map(scene => ({...scene, audio: null,
      template: !scene.visual && ['photo','screenshot-pan','image-full'].includes(scene.template) ? 'hook' : scene.template,
      visual: scene.visual ? {...scene.visual, file: fileUrl(id, scene.visual.file)} : null})),
  };
}

function stamp(seconds: number) {
  const tenths = Math.round(seconds * 10);
  return Math.floor(tenths / 600) + ':' + (tenths % 600 / 10).toFixed(1).padStart(4, '0');
}

type Props = {
  id: string; board: ReturnType<typeof useStoryboard>; cut: Spec; approvals: boolean;
  full: boolean; seek: (time: number) => void; toggle: () => void;
  playhead: React.RefObject<HTMLInputElement | null>;
};

export function Storyboard({id, board, cut, approvals, full, seek, toggle, playhead}: Props) {
  const {selected, select, change, undo, redo} = board;
  const spec = board.spec!;
  const scenes = spec.scenes;
  const last = scenes.length - 1;
  const [drag, setDrag] = useState<number | null>(null);
  const [zoom, setZoom] = useState(1);
  const [trim, setTrim] = useState<{x: number; scale: number; seconds: number} | null>(null);
  const shot = cut.scenes[selected];
  const clamp = (seconds: number) => Math.min(180, Math.max(.5, Math.round(seconds * 10) / 10));
  function pin(seconds: number) {
    const next = [...scenes];
    next[selected] = {...next[selected], duration_override: clamp(seconds)};
    replace(next, selected);
  }
  const active = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const card = active.current;
    const strip = card?.parentElement;
    if (!card || !strip) return;
    const x = card.getBoundingClientRect().left - strip.getBoundingClientRect().left;
    if (x < 0 || x + card.offsetWidth > strip.clientWidth) strip.scrollLeft += x - 8;
  }, [selected, last]);

  function choose(i: number) {
    select(i);
    // Stop just past the transition so the selected scene, not its predecessor, is visible.
    const target = cut.scenes[i];
    if (full) seek(target.start + Math.min(1.2, target.duration * .65));
  }
  function replace(next: Scene[], position: number) {
    change({...spec, scenes: next, intro_at: Math.min(spec.intro_at || 0, next.length)}, position);
  }
  function move(from: number, to: number) {
    if (from === to || to < 0 || to > last) return;
    const next = [...scenes];
    next.splice(to, 0, ...next.splice(from, 1));
    replace(next, to);
  }
  function insert(copy: boolean) {
    const next = [...scenes];
    const scene: Scene = copy ? {...scenes[selected]} : {
      index: Math.max(40, ...scenes.map(s => s.index)) + 1, template: 'hook',
      text: {headline: 'New scene'}, narration: '', duration: 4, start: 0, hold: 0,
      walkthrough: 'auto', continuity: 'auto', visual_request: {kind: 'none'},
      image_approved: false, larger_detail: false,
    };
    next.splice(selected + 1, 0, scene);
    replace(next, selected + 1);
  }
  const missing = scenes.findIndex(scene => !scene.narration.trim());
  const {background, text, typography} = spec.theme;
  const fontFamily = typography === 'mono' ? 'monospace' : typography === 'serif' ? 'serif' : 'sans-serif';
  return <div className="storyboard">
    <div className="board-tools">
      <strong>Storyboard · {scenes.length} {last ? 'scenes' : 'scene'}</strong>
      <button onClick={undo} disabled={!undo}><Undo2/>Undo edit</button>
      <button onClick={redo} disabled={!redo}><Redo2/>Redo edit</button>
      <button onClick={() => insert(false)} disabled={last >= 39}><Plus/>Add text</button>
      <button onClick={() => insert(true)} disabled={last >= 39}><Copy/>Duplicate</button>
      <button onClick={() => replace(scenes.filter((_, i) => i !== selected), Math.min(selected, last - 1))}
        disabled={!last}><Trash2/>Delete scene</button>
    </div>
    <div className="timeline" aria-label="Scene timeline">
      {scenes.map((scene, i) => {
        const visual = scene.visual;
        return <button key={i} ref={i === selected ? active : null} className={selected === i ? 'active' : ''}
          aria-pressed={selected === i}
          draggable onDragStart={e => {setDrag(i); e.dataTransfer.setData('text/plain', String(i));}}
          onDragOver={e => {if (drag !== null) e.preventDefault();}} onDragEnd={() => setDrag(null)}
          onDrop={e => {e.preventDefault(); if (drag !== null) move(drag, i); setDrag(null);}}
          onClick={() => choose(i)}>
          <span className="sr-only">Scene {i+1} · {visual && scene.text.headline}</span>
          <div className="board-thumb" style={{background, color: text, fontFamily}}>
            {visual ? visual.media === 'video' ?
              <video muted preload="metadata" src={fileUrl(id, visual.file)}/> :
              <img draggable={false} src={fileUrl(id, visual.file)} alt=""/> :
              <b>{scene.text.headline || scene.template}</b>}
          </div>
          <strong>{String(i + 1).padStart(2,'0')} · {scene.template}</strong>
          <small>{stamp(cut.scenes[i].start)} · {cut.scenes[i].duration.toFixed(1)}s</small>
          {approvals && visual && <i className={scene.image_approved ? 'approved' : ''}>{scene.image_approved ? '✓' : '!'}</i>}
        </button>;
      })}
    </div>
    <div className="board-tools">
      <button onClick={() => move(selected, selected - 1)} disabled={!selected}><ArrowLeft/>Move earlier</button>
      <button onClick={() => move(selected, selected + 1)} disabled={selected === last}>Move later<ArrowRight/></button>
      <label>Zoom <input type="range" min="1" max="5" step=".5" value={zoom} onChange={e => setZoom(+e.target.value)}/></label>
      <strong>{stamp(cut.duration)}</strong>
      <button aria-pressed={full} onClick={toggle}>{full ? 'Preview selected scene' : 'Preview full video'}</button>
    </div>
    <div className="board-scroll">
      <div style={{width: zoom * 100 + '%'}}>
        <div className="board-track">
          {cut.scenes.map((s, i) => <button key={i} aria-label={'Jump to scene ' + (i+1)}
            title={stamp(s.start) + ' · ' + s.text.headline} aria-pressed={selected === i}
            style={{left: 100 * s.start / cut.duration + '%', width: 100 * s.duration / cut.duration + '%'}}
            onClick={() => choose(i)}>{i+1}</button>)}
          {cut.intro && <span title="Intro" style={{left: 100 * (cut.intro_at ? cut.scenes[0].duration : 0) / cut.duration + '%',
            width: 100 * cut.intro.duration / cut.duration + '%'}}>Intro</span>}
          {!!cut.credit?.duration && <span title="Credit" style={{right: 0, width: 100 * cut.credit.duration / cut.duration + '%'}}>◆</span>}
          <div className="board-trim" role="slider" aria-label="Selected scene duration" tabIndex={0}
            aria-valuemin={.5} aria-valuemax={180} aria-valuenow={trim?.seconds ?? clamp(shot.duration)}
            aria-valuetext={(trim?.seconds ?? clamp(shot.duration)) + ' seconds'}
            title="Drag to set the scene duration or use the arrow keys"
            style={{left: Math.min(100, 100 * (shot.start + (trim?.seconds ?? shot.duration)) / cut.duration) + '%'}}
            onKeyDown={e => {
              if (['ArrowLeft','ArrowDown','ArrowRight','ArrowUp'].includes(e.key)) {
                e.preventDefault();
                pin(shot.duration + (['ArrowLeft','ArrowDown'].includes(e.key) ? -.1 : .1));
              }
            }}
            onPointerDown={e => {
              e.currentTarget.setPointerCapture(e.pointerId);
              setTrim({x:e.clientX, scale:cut.duration/e.currentTarget.parentElement!.clientWidth, seconds:shot.duration});
            }}
            onPointerMove={e => {
              if (trim) setTrim({...trim, seconds:clamp(shot.duration + (e.clientX - trim.x)*trim.scale)});
            }}
            onPointerCancel={() => setTrim(null)}
            onPointerUp={() => {
              if (trim && trim.seconds !== shot.duration) pin(trim.seconds);
              setTrim(null);
            }}/>
        </div>
        {full && <input ref={playhead} type="range" aria-label="Video playhead" min="0" max={cut.duration}
          step=".01" defaultValue="0" onChange={e => seek(+e.target.value)}/>}
      </div>
    </div>
    <small>{trim ? 'Scene ' + (selected + 1) + ' · ' + trim.seconds.toFixed(1) + ' seconds' :
      'Drag cards to reorder or the handle to adjust duration. Save to recalculate narration timing.'}</small>
    {board.structural && missing >= 0 && <p role="status">Enter narration for scene {missing + 1} before saving.</p>}
  </div>;
}
