const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const html=fs.readFileSync('static/index.html','utf8');
const js=fs.readFileSync('static/app.js','utf8');
class Element {
  constructor(tag,text=''){this.tagName=tag;this._text=text;this.children=[];this.dataset={};this.style={};this.className='';this.value='';this.classList={toggle(){}};this.disabled=false;this.hidden=false;this.attributes={};}
  append(...nodes){this.children.push(...nodes.map(n=>n instanceof Element?n:new Element('#text',String(n))));}
  replaceChildren(...nodes){this._text='';this.children=[];this.append(...nodes);}
  set textContent(s){this._text=String(s);this.children=[];}
  get textContent(){return this._text+this.children.map(n=>n.textContent).join('');}
  set innerHTML(s){this.markup=s;}
  setAttribute(k,v){this.attributes[k]=v;}
  removeAttribute(k){delete this.attributes[k];}
  addEventListener(){}
  get childNodes(){return this.children;}
}
const ids={};for(const m of html.matchAll(/<([a-z0-9]+)[^>]*\sid="([^"]+)"/g))ids[m[2]]=new Element(m[1]);
const playIcons=[];
for(const [id,label] of [['analyze','Запустить анализ'],['research-analyze','Запустить эксперимент']]){
  assert.match(html,new RegExp('id="'+id+'"[^>]*><span data-icon="play" aria-hidden="true"></span><span id="'+id+'-label">'+label+'</span>'));
  const icon=new Element('span');icon.dataset.icon='play';playIcons.push(icon);
  ids[id+'-label'].textContent=label;ids[id].append(icon,ids[id+'-label']);
}
const document={
  getElementById(id){assert.ok(ids[id], 'unknown id '+id);return ids[id];},
  createElement(tag){return new Element(tag);},
  createTextNode(txt){return new Element('#text',txt);},
  querySelectorAll(s){return s==='[data-icon]'?playIcons:[];},
  addEventListener(){}
};
const context=vm.createContext({document,Node:Element,Option:function(t,v){const n=new Element('option',t);n.value=v;return n;},clearTimeout(){},setTimeout(){},console});
vm.runInContext(js.replace(/setView\(false\);go\("overview"\);loadSample\("extended"\);\s*$/,''),context);
const fixtures=JSON.parse(fs.readFileSync(0,'utf8'));
let renders=0;
for(const f of fixtures){
  context.fixture=f;
  for(const research of [false,true]){
    context.isResearch=research;
    vm.runInContext('portfolio=fixture.portfolio;preview=fixture.preview;last=fixture.result;sourceName=fixture.name;research=isResearch; renderAll();',context);
    assert.ok(ids['issues'].textContent.length);
    assert(!ids['issues'].textContent.includes('undefined'));
    assert(!ids['negotiation-cases'].textContent.includes('undefined'));
    assert(!ids['report-summary'].textContent.includes('undefined'));
    renders++;
  }
}
for(const [busy,analyzing,expectedA,expectedB] of [[true,false,'Подождите…','Подождите…'],[true,true,'Анализируем…','Анализируем…'],[false,false,'Запустить анализ','Запустить эксперимент']]){
  vm.runInContext('setBusy('+busy+','+analyzing+')',context);
  assert.equal(ids.analyze.textContent,expectedA);
  assert.equal(ids['research-analyze'].textContent,expectedB);
  assert.equal(ids.analyze.disabled,busy);
  assert.equal(ids['research-analyze'].disabled,busy);
  for(const icon of playIcons){assert.equal(icon.children.length,1);assert.match(icon.children[0].markup,/<svg/);}
}
console.log('PASS: '+renders+' renderings of rule and mocked model reports in both interface modes, both buttons and unchanged icons across busy states.');
