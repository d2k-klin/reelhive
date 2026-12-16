// Editorial yearbook. The same stills reflow below the type on phones and square canvases.
import {Img, Node, Rect} from '@revideo/2d';
import {all, easeOutCubic, tween, waitFor} from '@revideo/core';
import type {Part} from '../measure';
import type {SceneSpec} from '../spec';
import {stack, text, type Stage} from '../stage';
import {shotRoot, staggered, type Shot} from './kit';
import {fit} from './recap';

const ink = '#0b0c0b', paper = '#f6f2e8', lime = '#daff5c';
const number = (n:number) => String(n).padStart(2,'0');

function* picture(file:string, width:number, height:number): Generator<any,Img> {
  const img = new Img({src:file, layout:false, radius:14, clip:true});
  yield img.toPromise();
  const natural = img.naturalSize();
  img.size(natural.scale(Math.min(width/natural.x,height/natural.y)));
  return img;
}

export function* showcase(stage:Stage, layer:Node, scene:SceneSpec, year:number, total:number):Generator<any,Shot> {
  const {w,h,s} = stage;
  const root = shotRoot(layer);
  const first = scene.index===1, last = scene.index===total;
  const files = scene.gallery ?? [], chart = scene.monthly;
  const split = !!(files.length || chart), wide = w>h;
  const light = !last && scene.index%4===0 && files.length<6;
  const foreground = light ? ink : paper, accent = light ? '#215644' : lime;
  root.add(new Rect({width:w,height:h,fill:light ? paper : ink}));
  const parts:Part[] = [];
  const label = scene.kicker || (first ? 'Year in review' : last ? 'Looking ahead' : 'Year in review');
  const header = text(stage,label.toUpperCase(),{size:s*.026,width:w*.61,weight:600,align:'left',color:foreground});
  const counter = text(stage,number(scene.index)+'  /  '+year,{size:s*.025,width:w*.23,weight:600,color:foreground});
  header.fontFamily('"Roboto Mono Variable",monospace');
  counter.fontFamily(header.fontFamily());
  counter.textAlign('right');
  header.position([-w*.135,-h*.412]);
  counter.position([w*.325,-h*.412]);
  root.add(header);
  root.add(counter);
  fit(header,h*.064,w*.61);
  parts.push({node:header,role:'label'},{node:counter,role:'label'});
  const step = w*.88/total;
  for(let i=0;i<total;i++) root.add(new Rect({x:(i-(total-1)/2)*step,y:h*.422,
    width:step*.91,height:s*.004,fill:i<scene.index?accent:foreground,opacity:i<scene.index?1:.19}));

  const column = wide && split;
  const width = w*(column ? .345 : .84);
  const x = column ? -w*.2675 : 0;
  const align = column ? 'left' : 'center';
  const compact = split && !wide;
  const headline:string = scene.text.headline;
  const hero = text(stage,headline,{size:s*(headline.length<=5 ? .27 : headline.length>14 ? .102 : .14),
    width,weight:800,align,color:scene.icon ? foreground : accent});
  const description = text(stage,scene.text.subline,{size:s*(first ? .085 : split ? .048 : .059),
    width,weight:first ? 700 : 450,align,color:foreground});
  if(!first) description.fontFamily('"Source Serif 4 Variable",Georgia,serif');
  const blocks = [];
  if(scene.icon){
    const size = s*(compact ? .085 : .15);
    const icon = yield* picture(scene.icon,size,size);
    icon.x(column ? x-width/2+icon.width()/2 : x);
    root.add(icon);
    parts.push({node:icon,role:'visual'});
    blocks.push(icon);
  }
  for(const node of [hero,description]) {
    node.x(x);
    root.add(node);
    blocks.push(node);
  }
  fit(hero,h*(compact ? .125 : scene.icon ? .21 : .32),width);
  fit(description,h*(compact ? .115 : scene.icon ? .205 : .24),width);
  stack(blocks, [s*(compact ? .013 : .036),s*(compact ? .013 : .03)],compact ? -h*.185 : 0);
  parts.push({node:hero,role:'headline'},{node:description,role:'subline'});

  const cx = wide ? w*.189 : 0, cy = wide ? 0 : h*.196;
  const areaW = w*(wide ? .51 : .85), areaH = h*(wide ? .69 : .345);
  const bars:Rect[] = [];
  if(chart){
    const gap = areaW/12, max = Math.max(...chart,1);
    const baseline = cy+areaH*.32;
    chart.forEach((value,i)=>{
      const x = cx+(i-5.5)*gap;
      const bar = new Rect({x,y:baseline,offsetY:1,width:gap*.71,height:Math.max(s*.005,value/max*areaH*.72),
        radius:gap*.09,fill:value===max ? accent : light ? '#8b9b81' : '#687160'});
      root.add(bar);
      bars.push(bar);
      const month = text(stage,'JFMAMJJASOND'[i],{size:s*.024,width:gap,weight:600,color:foreground});
      month.position([x,baseline+s*.039]);
      root.add(month);
      parts.push({node:month,role:'label'});
    });
  }
  const images:Img[] = [];
  const cols = files.length>=7 ? 3 : files.length>=2 ? 2 : 1;
  const rows = Math.ceil(files.length/cols);
  for(const [i,file] of files.entries()){
    const n = Math.min(cols,files.length-Math.floor(i/cols)*cols);
    const image = yield* picture(file,areaW/cols-s*.016,areaH/rows-s*.016);
    image.position([cx+(i%cols-(n-1)/2)*areaW/cols,cy+(Math.floor(i/cols)-(rows-1)/2)*areaH/rows]);
    if(first) image.rotation(-4);
    root.add(image);
    images.push(image);
    parts.push({node:image,role:'visual'});
  }
  const confetti:Rect[] = [];
  if(last) for(let i=0;i<42;i++){
    const fleck = new Rect({x:w*(i%2 ? 1 : -1)*(.33+(i*19%17)*.01),y:h*((i*13%43)/43-.5),
      width:s*.004,height:s*.017,radius:3,rotation:i*41,fill:i%3 ? paper : lime,opacity:.65});
    root.add(fleck);
    confetti.push(fleck);
  }
  return {
    root,parts,fullBleed:true,
    enter(seconds){
      const match = !first && /^([+]?)([\d,]+)(%?| [a-z -]+)$/.exec(headline);
      const value = match && Number(match[2].replaceAll(',',''));
      return all(staggered(stage,parts)(seconds),
        match && value && Number.isSafeInteger(value) ? tween(seconds,t=>{
          hero.text(match[1]+Math.round(value*easeOutCubic(t)).toLocaleString('en-US')+match[3]);
        },()=>hero.text(headline)) : waitFor(seconds),
        ...bars.map((bar,i)=>{
          const height = bar.height();
          return tween(seconds,t=>bar.height(height*easeOutCubic(Math.min(1,Math.max(0,1.6*t-i*.05)))));
        }));
    },
    hold(seconds){
      return all(waitFor(seconds),...images.map(img=>img.scale(images.length===1 ? 1.035 : 1.016,seconds)),
        ...confetti.map(piece=>all(piece.rotation(piece.rotation()+135,seconds),piece.y(piece.y()+s*.17,seconds))));
    },
  };
}
