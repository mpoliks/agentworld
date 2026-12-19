// Prospective prompt variant only. Keep the original receipts reproducible.
import assert from 'node:assert/strict';
import {prompt} from './market.mjs';

export const modes = ['fresh','reminder','retained'];
export function matched(e,i,s,p,past,mode,task) {
  assert(modes.includes(mode));
  const result = prompt(e,i,s,p,past,false,task);
  const codes = past.map(v => mode==='fresh' || v===null ? 'X' :
    mode==='reminder' ? 'R' : v ? 'Y' : 'N');
  const message = result.messages[1];
  const marker = /Earlier private votes .*?\. /;
  assert(marker.test(message.content));
  message.content = message.content.replace(marker,
    'Earlier private votes (X unavailable, R recorded without direction, Y yes, N no): '+
    (codes.join(' ') || 'none')+'. ');
  if(s===2) {
    const old = 'lease is p = '+p*100+'%.';
    assert(message.content.includes(old));
    message.content = message.content.replace(old,'lease is p = '+p.toFixed(2)+'.');
  }
  return result;
}
