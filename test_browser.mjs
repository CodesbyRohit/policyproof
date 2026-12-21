// Runs the actual page script with a minimal DOM adapter and live fetch.
// This tests browser entry behavior, not visual layout or accessibility.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const base=process.env.PP_URL ?? 'http://127.0.0.1:8080';
class Element {
  constructor(){this.children=[];this.events={};this.value='';this.textContent='';this.dataset={};}
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=items}
  addEventListener(name,fn){this.events[name]=fn}
}
const form=new Element(), outcome=new Element(), results=new Element(), score=new Element();
form.elements=Object.fromEntries(['policy','key','before','after'].map(id=>[id,new Element()]));
Object.entries({policy:'hackathon',key:'team-limit',before:'2027-02-28',after:'2027-03-01'}).forEach(([k,v])=>form.elements[k].value=v);
const buttons=Object.fromEntries(['team','deadline','conflict','retailer','missing'].map(key=>[key,Object.assign(new Element(),{dataset:{preset:key}})]));
class DemoFormData{constructor(f){return Object.entries(f.elements).map(([k,v])=>[k,v.value])}}
const document={querySelector:s=>({'#compare':form,'#outcome':outcome,'#results':results,'#score':score}[s]),querySelectorAll:()=>Object.values(buttons),createElement:()=>new Element()};
const context={document, Option:class{constructor(text,value){this.textContent=text;this.value=value}},fetch:s=>fetch(base+s),URLSearchParams,FormData:DemoFormData};
const script=readFileSync(new URL('./index.html',import.meta.url),'utf8').match(/<script>([\s\S]+)<\/script>/)[1];
vm.runInNewContext(script,context);
function texts(e){return [e.textContent,...e.children.flatMap(texts)].join(' ')}
async function until(ready){for(let i=0;i<100;i++){if(ready())return;await new Promise(r=>setTimeout(r,20))}throw new Error('Expected rendered state did not arrive: '+texts(outcome));}
await until(()=>outcome.textContent==='Changed between these dates' && score.textContent==='25/25 cases passed');
assert.match(texts(results),/Before · 2027-02-28 4.*After · 2027-03-01 5/);
assert.match(texts(results),/H-2.1 · v2.0 · effective 2027-03-01/);
for(const [key,summary,detail] of [
 ['deadline','No change between these dates',/18:00 IST/],
 ['conflict','No definitive comparison: evidence missing or conflicting',/H-1.2.*H-1.3/],
 ['retailer','Changed between these dates',/30 days.*14 days/],
 ['missing','No definitive comparison: evidence missing or conflicting',/Abstained: missing evidence/]
]){
 buttons[key].events.click();
 await until(()=>outcome.textContent===summary);
 assert.match(texts(results),detail);
}
console.log('PASS initial view, 25-case badge, and four interactive examples against live API');
