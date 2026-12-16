import {it, expect} from 'vitest';
import {actionFor} from '../src/components/walkthrough';
import type {Visual, SceneSpec} from '../src/spec';

it('targets a measured control or explicit point and never clicks by default', () => {
  const page = {focus:{x:0.2,y:0.1,width:0.4,height:0.2}} as Visual;
  const scene = {} as SceneSpec;
  expect(actionFor(scene, page)).toEqual({x:0.4,y:0.2,click:false});
  expect(actionFor({...scene,walkthrough:'click',pointer:{x:0.5,y:1}}, page)).toEqual({x:0.5,y:1,click:true});
  expect(actionFor({...scene,walkthrough:'off'},page)).toBeNull();
  expect(actionFor({...scene,walkthrough:'scroll'},page)).toBeNull();
  expect(actionFor(scene,{...page,media:'video'})).toBeNull();
});
