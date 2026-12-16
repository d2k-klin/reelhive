// A full-bleed poster for each win. Measure final type before animating the numbers.
import {Circle, Node, Rect, type Txt} from '@revideo/2d';
import {all, easeOutCubic, tween, waitFor} from '@revideo/core';
import type {Part} from '../measure';
import type {SceneSpec} from '../spec';
import {stack, text, type Stage} from '../stage';
import {shotRoot, staggered, type Shot} from './kit';

const palettes = [
  ['#201049', '#dcff53', '#ff719b', '#fff8ee'],
  ['#ff8368', '#281346', '#fff3aa', '#281346'],
  ['#2736b4', '#fff2de', '#78f6c2', '#fff2de'],
  ['#c5fc65', '#201049', '#7950ed', '#201049'],
  ['#50166f', '#ffb8d5', '#ff823f', '#fff8ee'],
];

function flower(root: Node, x: number, y: number, size: number, fill: string, core: string, spokes: number) {
  const bloom = new Node({x,y});
  root.add(bloom);
  for (let i = 0; i < spokes; i++) {
    bloom.add(new Rect({width: size, height: size * (spokes > 6 ? .055 : .2), radius: size,
      rotation: i * 180 / spokes, fill}));
  }
  bloom.add(new Circle({size: size * .29, fill: core}));
  return bloom;
}

export function fit(node: Txt, limit: number, width: number) {
  // Wrapped layouts alone cannot detect an unbreakable name or URL.
  const canvas = document.createElement('canvas').getContext('2d')!;
  while (node.fontSize() > 25) {
    canvas.font = `${node.fontWeight()} ${node.fontSize()}px ${node.fontFamily()}`;
    if (node.height() <= limit && node.text().split(/\s+/).every(word => canvas.measureText(word).width < width)) break;
    node.fontSize(Math.max(25, node.fontSize() * .94));
    node.lineHeight(node.fontSize() * 1.15);
  }
  canvas.font = `${node.fontWeight()} ${node.fontSize()}px ${node.fontFamily()}`;
  if (node.text().split(/\s+/).some(word=>canvas.measureText(word).width>=width)) {
    node.text(node.text().replace(/\S+/gu,word=>Array.from(word).reduce((out,ch)=>{
      const line=out.split('\n').at(-1) ?? '';
      return out+(canvas.measureText(line+ch).width>=width?'\n':'')+ch;
    },'')));
  }
}

export function recapShot(stage: Stage, layer: Node, scene: SceneSpec, year: number, total: number): Shot {
  const {w,h,s} = stage;
  const root = shotRoot(layer);
  // Close on a dark field so the optional white end credit stays legible.
  const [bg, accent, pop, ink] = palettes[scene.index===total ? (total%5===1 ? 2 : 0) : (scene.index-1)%palettes.length];
  root.add(new Rect({width:w, height:h, fill:bg}));
  const left = scene.index % 2 ? -1 : 1;
  const a = flower(root, left*w*.49, -h*.49, s*.59, pop, accent, 5);
  const b = flower(root, -left*w*.5, h*.49, s*.62, accent, pop, 10);
  const sprinkles: Rect[] = [];
  for (let i = 0; i < 16; i++) {
    const sign = i%2 ? 1 : -1;
    const piece = new Rect({width:s*.012, height:s*(.032+i%3*.012), radius:s*.01, rotation:i*47,
      x: (i%4 < 2 ? -1 : 1)*w*(.30+(i*17%11)*.016), y: sign*h*(.325+(i*11%7)*.021),
      fill: i%3 ? pop : accent});
    root.add(piece);
    sprinkles.push(piece);
  }
  const width = Math.min(stage.content.w, s*1.35);
  const headline: string = scene.text.headline;
  const chart = scene.monthly;
  const label = text(stage, scene.kicker?.toUpperCase() ?? (scene.index===1 ? 'YEAR IN REVIEW' : `${year}   /   ${String(scene.index).padStart(2,'0')}`),
    {size:s*.026, weight:700, spacing:s*.002, width:s*.55, color:ink});
  label.y(-h*.35);
  const hero = text(stage, headline, {size:s*(headline.length<=5 ? .32 : headline.length>12 ? .115 : .15), weight:800, width, color:accent});
  const names: string[] = scene.kicker==='On our site' ? scene.text.subline.split(' · ') : [];
  const list = names.length>1 && names.length<=6;
  const quote = scene.kicker==='From the archive';
  const lines = list ? names : [quote ? `“${scene.text.subline}”` : scene.text.subline];
  const bodies = lines.map(line=>text(stage,line,{
    size:s*(scene.index===1 ? .072 : list ? .062 : .052),weight:700,width,color:ink,
  }));
  const parts: Part[] = [{node:label,role:'label'}, {node:hero,role:'headline'}, ...bodies.map(node=>({node,role:'subline' as const}))];
  parts.forEach(p=>root.add(p.node));
  fit(label, h*.07,s*.55);
  fit(hero, h*(chart || list ? .19 : .3),width);
  for (const body of bodies) fit(body, h*(chart ? .115 : list ? .28/lines.length : .21),width);
  stack([hero,...bodies],[s*.04,...bodies.map(()=>s*.009)], chart ? -h*.115 : 0);
  if (list) {
    const rule = new Rect({width:s*.17,height:s*.009,radius:s*.005,fill:pop,
      y:hero.y()+hero.height()/2+s*.02});
    root.add(rule);
    parts.push({node:rule,role:null});
  }

  const bars: Rect[] = [];
  if (chart) {
    const gap = Math.min(width,s*.89)/12, max = Math.max(1,...chart);
    chart.forEach((value,i)=>{
      const x = (i-5.5)*gap;
      const bar = new Rect({x,y:h*.19,offsetY:1,width:gap*.72,radius:gap*.15,
        height:Math.max(s*.006,value/max*h*.13),fill:value===max ? pop : accent});
      bars.push(bar);
      root.add(bar);
      const month = text(stage,'JFMAMJJASOND'[i],{size:s*.024,weight:700,width:gap,color:ink});
      month.position([x,h*.22]);
      root.add(month);
      parts.push({node:month,role:'label'});
    });
  }
  const step = s*.38/total;
  for(let i=0;i<total;i++) root.add(new Rect({x:(i-(total-1)/2)*step,y:h*.35,
    width:step*.8,height:s*.009,radius:s*.005,fill:ink,opacity:i<scene.index ? 1 : .25}));
  return {
    root,parts,fullBleed:true,
    enter(seconds) {
      const match = scene.index>1 && /^([+]?)([\d,]+)(%?| [a-z -]+)$/.exec(headline);
      const value = match && Number(match[2].replaceAll(',',''));
      return all(staggered(stage,parts)(seconds),
        match && value && Number.isSafeInteger(value) ? tween(seconds,t=>hero.text(match[1]+Math.round(value*easeOutCubic(t)).toLocaleString('en-US')+match[3]),
          ()=>hero.text(headline)) : waitFor(seconds),
        ...bars.map((bar,i)=>{
          const height=bar.height();
          return tween(seconds,t=>bar.height(height*easeOutCubic(Math.min(1,Math.max(0,1.6*t-i*.05)))));
        }));
    },
    hold(seconds) {
      return all(a.rotation(55,seconds),b.rotation(-42,seconds),
        ...sprinkles.map((piece,i)=>all(piece.rotation(piece.rotation()+95,seconds),
          piece.y(piece.y()+s*(i%2?.04:-.04),seconds))));
    },
  };
}
