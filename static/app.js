"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const a=document.createElement(tag);if(txt!==undefined)a.textContent=String(txt);if(cls)a.className=cls;return a;};
const icons={
 dashboard:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 folder:'<path d="M3 7V5a2 2 0 0 1 2-2h5l3 3h6a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 1 1 0 6M17 14a5 5 0 0 1 4 5v1"/>',
 alert:'<path d="M10.3 4.1 2.8 17.5A2 2 0 0 0 4.5 20h15a2 2 0 0 0 1.7-2.5L13.7 4.1a2 2 0 0 0-3.4 0zM12 9v4M12 16h.01"/>',
 network:'<rect x="9" y="2" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="16" y="16" width="6" height="6" rx="1"/><path d="M12 8v4M5 16v-4h14v4"/>',
 database:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 3 16 3 16 0V5M4 12v7c0 3 16 3 16 0v-7"/>',
 file:'<path d="M6 3h8l5 5v13H6zM14 3v6h5M9 13h7M9 17h7"/>',
 flask:'<path d="M9 3h6M10 3v7L4 19a1.5 1.5 0 0 0 1 2h14a1.5 1.5 0 0 0 1-2l-6-9V3M7 15h10"/>',
 upload:'<path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4"/>',download:'<path d="M12 4v12M7 11l5 5 5-5M4 17v4h16v-4"/>',
 play:'<path d="m8 5 11 7-11 7z" fill="currentColor" stroke="none"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18M8 15h3M14 15h2"/>',
 userplus:'<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a7 7 0 0 1 14 0v2M19 8v6M16 11h6"/>',
 shield:'<path d="m12 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6zM8 12l3 3 5-5"/>',
 check:'<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m7 12 3 3 7-7"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>'
};
function icon(name){const x=el("span");x.setAttribute("aria-hidden","true");x.innerHTML='<svg viewBox="0 0 24 24">'+(icons[name]||icons.file)+'</svg>';return x;}
document.querySelectorAll("[data-icon]").forEach(n=>{n.append(icon(n.dataset.icon));});
const roleNames={coordinator:"Координатор",resources:"Агент управления ресурсами",schedule:"Агент контроля сроков",registration:"Агент набора участников",reviewer:"Агент-рецензент"};
const labels={schedule:"Контроль сроков",resources:"Загрузка команды",registration:"Регистрация участников"};
const taskLabels={todo:"Не начата",in_progress:"В работе",done:"Выполнена"};
const modeLabels={coordinated:"Согласование по правилам",coordinated_hf:"Базовая модель (Transformers)",coordinated_qlora:"Дообученная модель (QLoRA)",coordinated_ollama:"Согласование с моделью (Ollama)",verified:"Правила и проверка",ollama:"Модель и проверка",demo:"Базовые правила 0.1",legacy_ollama:"Базовая модель 0.1 (Ollama)"};
const modeNotes={coordinated:"Агенты проверяют сроки и загрузку по правилам, без ИИ.",coordinated_hf:"Qwen2.5-3B через Transformers. Адаптер выключен во всех ролях.",coordinated_qlora:"Адаптер QLoRA применяется только при согласовании сроков и загрузки. Первичный анализ и рецензирование выполняет базовая модель.",coordinated_ollama:"Локальная языковая модель участвует в согласовании, координатор проверяет ограничения.",verified:"Проверка допустимых действий и загрузки по правилам, без межагентного согласования.",ollama:"Локальная модель выбирает действия, выполняются проверка ограничений и рецензирование.",demo:"Исходные правила и шаблонные рекомендации.",legacy_ollama:"Свободная генерация исходной версии без содержательной проверки."};
const sampleDefs=[
 ["extended","/api/sample","Два резервных сотрудника","Первый сотрудник не успевает в срок, второй успевает."],
 ["blocked","/api/sample-blocked","Резервный сотрудник не успевает в срок","У сотрудника есть свободные часы, но он не успевает выполнить работу в срок."],
 ["onTime","/api/sample-on-time","Резервный сотрудник успевает в срок","Первый резервный сотрудник успевает выполнить работу в срок."],
 ["v021","/api/sample-v021","Пример версии 0.2.1","Не указано, когда резервный сотрудник сможет выполнить работу."],
 ["original","/api/sample-original","Исходный пример версии 0.1","Не указано, кому можно передать часть работы."]
];
const outcomeLabels={agreement:"Агенты согласовали вариант",policy_arbitration:"Выбрано по правилам, есть замечания",manual:"Требуется решение руководителя"};
const decisionLabels={revise:"Рассмотреть другой вариант",manual:"Передать вопрос руководителю",accept:"Вариант прошёл проверку",accept_with_disagreement:"Вариант прошёл проверку, но есть замечания"};
const messageLabels={INITIAL:"Исходное предложение",PROPOSE:"Предложение",FEEDBACK:"Заключение",RESPONSE:"Ответ на заключение",DECISION:"Решение координатора",FINAL_MANUAL:"Передано руководителю"};
const phases={choice:"Первичный выбор",negotiation_schedule:"Согласование: сроки",negotiation_resources:"Согласование: ресурсы",review:"Рецензирование"};
let portfolio=null, preview=null, last=null, research=false, page="overview", busy=false, sampleKey=null, sourceName="", noticeTimer=null, editorDirty=false, researchChosen=false;
const fmt=n=>typeof n==="number"?n.toLocaleString("ru-RU",{maximumFractionDigits:2}):String(n??"—");
const pct=(a,b)=>b>0?Math.round(a/b*100):0;
const date=s=>typeof s==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(s)?s.slice(8,10)+"."+s.slice(5,7)+"."+s.slice(0,4):String(s??"Не указана");
const duration=ms=>ms==null?"—":ms>=1000?fmt(ms/1000)+" с":fmt(ms)+" мс";
const chip=(txt,style="")=>el("span",txt,"chip "+style);
function projects(){return portfolio?.projects||[]}
function tasks(){return projects().flatMap(p=>p.tasks.map(t=>({...t,project:p.name,projectId:p.id})))}
function person(id){return portfolio?.resources.find(r=>r.id===id)?.name||String(id??"Не указан")}
function projectName(id){return projects().find(p=>p.id===id)?.name||String(id??"Не указан")}
function taskName(id){return tasks().find(t=>t.id===id)?.name||String(id??"Не указана")}
const plural=(n,one,few,many)=>n%100>=11&&n%100<=14?many:n%10===1?one:n%10>=2&&n%10<=4?few:many;
function issueTitle(i){
  const e=i.evidence||{};
  if(i.agent==="schedule"){
    const d=e.days_to_due, n=Math.abs(d);
    const when=d<0?"просрочена на "+n+" "+plural(n,"день","дня","дней"):d===0?"срок сегодня":"до срока "+n+" "+plural(n,"день","дня","дней");
    return "«"+taskName(e.task_id)+"»: "+when;
  }
  if(i.agent==="resources")return "Перегрузка: "+person(e.resource_id)+" (+"+fmt(e.excess_hours)+" ч)";
  if(i.agent==="registration")return "Недобор участников: "+projectName(e.project_id)+" ("+fmt(pct(e.registered,e.target))+"% от плана)";
  return i.title;
}
const checksText={
  "Разрешение делегирования задано во входных данных.":"В исходных данных разрешено передать эту часть работы.",
  "Общий объём трудозатрат сохранён.":"Общий объём работы не меняется.",
  "Лимит получателя не превышен.":"У нового исполнителя достаточно свободных часов.",
  "Проект и срок задачи не изменены.":"Проект и срок задачи не меняются.",
  "Неверная связь задачи, проекта или ресурса.":"Задача, проект или исполнитель не соответствуют исходным данным.",
  "Делегирование не разрешено.":"Передача этой работы не разрешена.",
  "Превышен допустимый объём делегирования.":"Предложено передать больше часов, чем разрешено.",
  "Получатель будет перегружен с учётом уже выбранных действий.":"С учётом других предложений новый исполнитель окажется перегружен.",
  "Действие не соответствует текущему объёму перегрузки.":"Объём передаваемой работы не соответствует текущей перегрузке.",
  "Выбранный идентификатор отсутствует среди разрешённых вариантов.":"Выбран недоступный вариант.",
  "Действие относится к выявленному сигналу.":"Предложение относится к выявленной проблеме.",
  "Эффект количественно не установлен; требуются решение и проверка руководителя.":"Эффект не рассчитан. Нужна оценка руководителя.",
  "Заданная дата готовности делегируемой части не позже исходного срока и конца окна.":"Указанная дата готовности не позже срока задачи и конца расчётной недели.",
  "В пределах лимита раундов не подтверждено допустимое по срокам перераспределение.":"Ни один из рассмотренных вариантов перераспределения не прошёл обе проверки.",
  "Исходный срок уже нарушен; делегирование не подтверждает соблюдение дедлайна.":"Задача уже просрочена. Передача части работы не устранит просрочку.",
  "Не задана подтверждённая дата готовности делегируемой части.":"Не указано, когда переданная часть работы будет готова.",
  "Дата готовности не укладывается в исходный дедлайн или 7-дневное окно.":"Указанная дата готовности выходит за срок задачи или пределы расчётной недели.",
  "Заданная дата готовности укладывается в дедлайн и окно; полный график и фактическое исполнение не подтверждены.":"Указанная дата готовности укладывается в срок задачи и расчётную неделю. Полный график не проверялся.",
  "Формальные условия этого этапа соблюдены.":"Условия проверки соблюдены.",
  "Необходим другой вариант либо ручное согласование.":"Нужен другой вариант или решение руководителя."
};
function checkText(value){return checksText[value]||value;}
const traceTexts={
 "Входные данные проверены; дата среза зафиксирована.":"Исходные данные и дата, на которую выполняется анализ, проверены.",
 "Проверены разрешённые варианты, объём делегирования и суммарная нагрузка; действия не выполнялись.":"Проверены допустимые варианты, объём передаваемой работы и общая загрузка. Изменений нет.",
 "Сопоставил рекомендации нескольких ролей с фактами; вердикт консультативный.":"Рецензент сопоставил рекомендации разных агентов с исходными данными. Его выводы требуют проверки.",
 "Не вызывался: режим без LLM, отсутствуют сигналы либо рецензия перенесена на этап после согласования.":"На этом этапе рецензирование не проводилось.",
 "Составлены сводка и гипотетический сценарий нагрузки; подтверждение руководителем обязательно.":"Подготовлены сводка и расчёт загрузки. Решение принимает руководитель.",
 "Первоначальный сценарий передан в контур согласования; финальное решение ещё не принято.":"Первоначальные предложения переданы агентам на согласование.",
 "Консультативно оценил итоговые рекомендации; не меняет численные проверки.":"Рецензент оценил итоговые рекомендации. Результаты расчётов не изменены.",
 "Итоговый сценарий рассчитан заново; расхождения и раунды сохранены. Фактических изменений нет.":"Пересчитана загрузка по итоговым предложениям. Этапы и замечания сохранены. Данные не изменены.",
 "Сигналы объединены, отсортированы по приоритету; решения оставлены руководителю.":"Отклонения объединены и отсортированы по приоритету. Решения принимает руководитель."
};
function traceText(s){
  if(traceTexts[s])return traceTexts[s];
  return s.replace(/^Сигналов: (\d+); (.*)$/,(_,n,m)=>"Найдено отклонений: "+n+". "+({"выбор структурированных действий LLM":"ИИ выбрал вариант из списка.","выбор по правилам":"Варианты выбраны по правилам.","LLM + проверка ID":"ИИ предложил действия, проверены идентификаторы.","детерминированный инструмент":"Анализ по правилам."}[m]||m))
    .replace("раундов:","этапов:").replace("ручных обработок после повторной попытки:","ответов заменено после повторной попытки:");
}
function errorText(value){
  const s=String(value??"");
  if(research)return s;
  if(s.startsWith("Unexpected")||s.startsWith("JSON.parse")||s.startsWith("Expecting"))return "Не удалось прочитать JSON. Проверьте формат файла.";
  const fields={as_of:"Дата данных (as_of)",resources:"Сотрудники (resources)",projects:"Проекты (projects)",event_date:"Дата мероприятия (event_date)",registration_target:"План регистрации (registration_target)",registered:"Число регистраций (registered)",tasks:"Задачи (tasks)",due:"Срок задачи (due)",week_capacity_hours:"Доступные часы на неделю (week_capacity_hours)",week_hours:"Работа на неделю (week_hours)",status:"Статус задачи (status)",max_hours:"Лимит передаваемых часов (max_hours)"};
  return s.replace(/^(\w+):/, (m,k)=>fields[k]?fields[k]+":":m)
    .replace("ресурс отсутствует","исполнитель не найден в списке сотрудников")
    .replace("MVP: до 50 ресурсов","Допустимо до 50 сотрудников")
    .replace("MVP: до 100 задач","Допустимо до 100 задач")
    .replace("MVP: для режима LLM сейчас доступно не более 30 сигналов за запуск.","В режиме с ИИ можно обработать не более 30 отклонений за один запуск.")
    .replace("Неизвестный или повторный ID сигнала","Модель вернула неизвестный или повторяющийся идентификатор отклонения");
}
function notify(text,kind=""){
  clearTimeout(noticeTimer);
  const x=$("status");x.textContent=text;x.className="status "+kind;x.hidden=!text;
  if(text&&kind!=="busy"&&kind!=="error")noticeTimer=setTimeout(()=>x.hidden=true,4500);
}
function setBusy(x,analyzing=false){
  busy=x;
  document.querySelectorAll("#work-mode,#mode,#model,#file,#input,#apply-json,#reset-json,#sample-list button").forEach(e=>e.disabled=x);
  $("analyze").disabled=x||!portfolio;
  $("research-analyze").disabled=x||!portfolio;
  $("analyze-label").textContent=x?(analyzing?"Анализируем…":"Подождите…"):"Запустить анализ";
  $("research-analyze-label").textContent=x?(analyzing?"Анализируем…":"Подождите…"):"Запустить эксперимент";
}
async function api(path,body=null){
  const res=await fetch(path,body===null?undefined:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const d=await res.json();if(!res.ok)throw Error(d.error||"Ошибка сервера");return d;
}
function go(name){
  if(name==="research"&&!research)setView(true);
  if(!$("page-"+name))return;
  page=name;
  document.querySelectorAll(".page").forEach(p=>p.hidden=p.id!=="page-"+name);
  document.querySelectorAll("[data-page]").forEach(b=>{const active=b.dataset.page===name;b.classList.toggle("active",active);if(active)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");});
  const label=document.querySelector('[data-page="'+name+'"]');
  $("breadcrumb").textContent=label?label.childNodes[1]?.textContent?.trim()||label.textContent.trim():"Обзор портфеля";
  window.scrollTo({top:0,behavior:"instant"});
}
function setView(on){
  research=on;
  $("work-view").classList.toggle("selected",!on);$("research-view").classList.toggle("selected",on);
  $("work-view").setAttribute("aria-pressed",String(!on));$("research-view").setAttribute("aria-pressed",String(on));
  document.querySelectorAll(".research-only:not(.page)").forEach(x=>x.hidden=!on);
  $("work-mode").hidden=on;$("work-mode").previousElementSibling.hidden=on;
  $("research-mode-link").hidden=!on;$("research-mode-current").hidden=!on;
  if(!on&&page==="research")go("overview");
  if(on&&!researchChosen){$("mode").value=$("work-mode").value;}
  else if(["coordinated","coordinated_qlora"].includes($("mode").value))$("work-mode").value=$("mode").value;
  updateMode();renderAll();
}
function updateMode(){
  const m=research?$("mode").value:$("work-mode").value;
  $("last-analysis").hidden=!last;
  if(last)$("last-analysis").textContent="Последний анализ: "+publicMode(last.mode)+" · "+duration(last.elapsed_ms)+(last.mode!==m?" · Следующий анализ будет в другом режиме.":"");
  $("model-group").hidden=!m.includes("ollama");
  $("mode-note").textContent=modeNotes[m];
  $("research-mode-current").textContent=modeLabels[m]||m;
}
function publicMode(m){return !research&&m==="coordinated_qlora"?"Анализ с ИИ":!research&&m==="coordinated"?"Анализ по правилам":modeLabels[m]||m;}
function kpis(target,items){
  const box=typeof target==="string"?$(target):target;box.replaceChildren();
  for(const item of items){
    const c=el("div",undefined,"kpi "+(item.style||"")),h=el("div",undefined,"kpi-head");h.append(el("span",item.label));
    if(item.icon){const i=icon(item.icon);i.className="kpi-icon";h.append(i)}
    c.append(h,el("strong",fmt(item.value)));
    if(item.note)c.append(el("small",item.note));
    box.append(c);
  }
}
function empty(target,title,description,link=null){
  const box=typeof target==="string"?$(target):target;box.replaceChildren();
  const e=el("div",undefined,"empty");e.append(el("strong",title),el("p",description));
  if(link){const b=el("button",link.label,"button secondary");b.dataset.go=link.page;e.append(b);}
  box.append(e);
}
const needAnalysis={label:"Перейти к анализу",page:"overview"};
function progress(value,style=""){const bar=el("div",undefined,"progress "+style);bar.setAttribute("role","progressbar");bar.setAttribute("aria-valuemin","0");bar.setAttribute("aria-valuemax","100");bar.setAttribute("aria-valuenow",String(Math.max(0,Math.min(100,value))));const f=el("span");f.style.width=Math.max(0,Math.min(value,100))+"%";bar.append(f);return bar;}
function table(target,head,rows){
  const box=typeof target==="string"?$(target):target;box.replaceChildren();
  const wrap=el("div",undefined,"table-wrap"),t=el("table"),thead=el("thead"),tr=el("tr"),tbody=el("tbody");
  for(const name of head){const th=el("th",name);th.scope="col";tr.append(th);}
  thead.append(tr);t.append(thead);
  for(const row of rows){const r=el("tr");for(const value of row){const cell=el("td");cell.append(value instanceof Node?value:document.createTextNode(String(value??"—")));r.append(cell);}tbody.append(r);}
  t.append(tbody);wrap.append(t);box.append(wrap);
}
function counts(){
  const ts=tasks(),ps=projects();return {projects:ps.length,tasks:ts.length,done:ts.filter(t=>t.status==="done").length,registered:ps.reduce((a,p)=>a+p.registered,0),target:ps.reduce((a,p)=>a+p.registration_target,0)};
}
function overview(){
  if(!portfolio){empty("overview-projects","Нет данных","Выберите набор данных.",{label:"Данные портфеля",page:"data"});empty("overview-loads","Нет данных","Загрузите портфель.");empty("overview-risks","Анализ не запущен","Загрузите данные и запустите анализ.");return;}
  const c=counts(),s=last?.summary;
  kpis("kpis",[
    {label:"Проекты",value:c.projects,icon:"folder",note:"Всего в портфеле"},
    {label:"Задачи",value:c.tasks,icon:"check",note:"Выполнено: "+c.done},
    {label:"Регистрация участников",value:fmt(c.registered)+" / "+fmt(c.target),icon:"users",note:pct(c.registered,c.target)+"% от плана"},
    {label:"Выявленные отклонения",value:s?s.signals:"—",icon:"alert",style:s?.high?"danger":"",note:s?s.high+" высокого приоритета · "+s.cross_project+" межпроектных":"Запустите анализ"}
  ]);
  $("snapshot").textContent="По состоянию на "+date(portfolio.as_of)+" · "+sourceName;
  $("risk-count").hidden=!s||!s.signals;$("risk-count").textContent=s?.signals??"";
  const list=$("overview-projects");list.replaceChildren();
  for(const p of projects()){
    const data=last?.projects.find(q=>q.id===p.id);const r=el("div",undefined,"project-row"),head=el("div",undefined,"project-top"),sub=el("div",undefined,"project-sub");
    head.append(el("strong",p.name));
    if(data)head.append(chip(data.signal_count?fmt(data.signal_count)+" "+plural(data.signal_count,"отклонение","отклонения","отклонений"):"Без отклонений",data.status==="high"?"high":data.signal_count?"medium":"clear"));
    sub.append(el("span","Мероприятие: "+date(p.event_date)),el("span","Выполнено задач: "+p.tasks.filter(t=>t.status==="done").length+" / "+p.tasks.length));
    const b=el("div",undefined,"bar-label");b.append(el("span","Регистрация: "+fmt(p.registered)+" / "+fmt(p.registration_target)),el("strong",pct(p.registered,p.registration_target)+"%"));r.append(head,sub,b,progress(pct(p.registered,p.registration_target)));list.append(r);
  }
  renderLoads("overview-loads",preview.loads);
  const target=$("overview-risks");
  if(!last){empty(target,"Анализ ещё не выполнен","Запустите анализ, чтобы получить рекомендации по срокам, загрузке команды и регистрации.");return;}
  if(!last.issues.length){empty(target,"Отклонений не выявлено","По результатам анализа отклонений не обнаружено.");return;}
  target.replaceChildren();
  for(const i of last.issues.slice(0,4)){
    const r=el("div",undefined,"risk-teaser"),b=el("div",undefined,"teaser-body");b.append(el("h3",issueTitle(i)),el("p",i.project_ids.map(projectName).join(" · ")));r.append(b,chip(i.priority==="high"?"Высокий":"Средний",i.priority));target.append(r);
  }
  if(last.issues.length>4){const b=el("button","Ещё "+(last.issues.length-4)+" — все рекомендации →","link-button");b.dataset.go="risks";target.append(b);}
}
function renderProjects(){
  if(!portfolio){empty("project-list","Нет данных","Загрузите данные.",{label:"Импорт данных",page:"data"});empty("task-table","Нет задач","Загрузите данные.");return;}
  const rows=projects().map(p=>{
    const d=last?.projects.find(q=>q.id===p.id),bar=el("div");bar.append(el("span",fmt(p.registered)+" / "+fmt(p.registration_target)),progress(pct(p.registered,p.registration_target)));
    return [el("strong",p.name),date(p.event_date),p.tasks.filter(t=>t.status==="done").length+" / "+p.tasks.length,bar,d?chip(d.signal_count?fmt(d.signal_count):"Нет",d.signal_count?(d.status==="high"?"high":"medium"):"clear"):"Не проверено"];
  });
  table("project-list",["Проект","Дата мероприятия","Выполнено задач","Регистрация (факт / план)","Отклонения"],rows);
  const filter=$("project-filter"),value=filter.value;filter.replaceChildren(new Option("Все проекты",""));for(const p of projects())filter.append(new Option(p.name,p.id));if(projects().some(p=>p.id===value))filter.value=value;
  renderTasks();
}
function renderTasks(){
  if(!portfolio)return;
  const p=$("project-filter").value,s=$("task-filter").value;
  const rows=tasks().filter(t=>(!p||t.projectId===p)&&(!s||t.status===s)).map(t=>{
    const title=el("div");title.append(el("strong",t.name),el("small",t.project));
    return [title,person(t.resource_id),date(t.due),chip(taskLabels[t.status],t.status==="done"?"clear":t.status==="in_progress"?"info":""),fmt(t.week_hours)+" ч"];
  });
  if(!rows.length)empty("task-table","Нет подходящих задач","Измените фильтры.");
  else table("task-table",["Задача","Исполнитель","Срок","Статус","Работа на неделю"],rows);
}
function renderLoads(target,loads){
  const box=$(target);box.replaceChildren();
  if(!loads?.length){empty(box,"Нет сотрудников","В загруженных данных нет сотрудников.");return;}
  for(const r of loads){const l=el("div",undefined,"load"),h=el("div",undefined,"load-top");h.append(el("span",r.name),el("strong",fmt(r.hours)+" / "+fmt(r.capacity)+" ч"));l.append(h,progress(r.capacity>0?r.hours/r.capacity*100:(r.hours>0?100:0),r.excess_hours>0?"over":""));if(r.excess_hours>0)l.append(el("small","Перегрузка на "+fmt(r.excess_hours)+" ч"));box.append(l);}
}
function renderTeam(){
  if(!preview){empty("team-loads","Нет данных","Загрузите портфель.");empty("forecast-table","Нет расчёта","Запустите анализ.");return;}
  const loads=preview.loads;
  kpis("team-kpis",[{label:"Сотрудники",value:loads.length},{label:"Оставшаяся работа, ч",value:loads.reduce((a,r)=>a+r.hours,0)},{label:"Доступно, ч",value:loads.reduce((a,r)=>a+r.capacity,0)},{label:"Перегрузка, ч",value:loads.reduce((a,r)=>a+r.excess_hours,0),style:loads.some(r=>r.excess_hours>0)?"danger":""}]);
  renderLoads("team-loads",loads);
  if(!last?.verification_summary){$("forecast-kpis").replaceChildren();empty("forecast-table",last?"В этом режиме нет расчёта перераспределения":"Анализ ещё не выполнен","Запустите анализ с проверкой рекомендаций.",needAnalysis);return;}
  const v=last.verification_summary;
  kpis("forecast-kpis",[{label:"Перегрузка сейчас, ч",value:v.excess_before,style:v.excess_before?"danger":""},{label:"Перегрузка по расчёту, ч",value:v.excess_after,style:v.excess_after?"danger":"success"},{label:"Прошли расчётную проверку",value:v.capacity_verified},{label:"Нужно решение руководителя",value:v.manual_review},{label:"Отклонено",value:v.rejected}]);
  table("forecast-table",["Сотрудник","Исходная загрузка","Загрузка по расчёту","Доступно","Перегрузка до → после"],last.forecast_loads.map(f=>[person(f.resource_id),fmt(f.before_hours)+" ч",fmt(f.after_hours)+" ч",fmt(f.capacity)+" ч",chip(fmt(f.excess_before)+" → "+fmt(f.excess_after)+" ч",f.excess_after?"high":"clear")]));
}
function facts(i){
  const e=i.evidence||{},list=el("div",undefined,"fact-list");
  const entries=i.agent==="schedule"?[["Задача",taskName(e.task_id)],["Проект",projectName(e.project_id)],["Срок",date(e.due)],["Статус",taskLabels[e.status]||"Не указан"],[e.days_to_due<0?"Дней просрочки":"Дней до срока",Math.abs(e.days_to_due)]]:
    i.agent==="registration"?[["Проект",projectName(e.project_id)],["Зарегистрировано",e.registered],["План регистрации",e.target],["Выполнение плана",e.share_percent==null?null:fmt(e.share_percent)+"%"],["Дней до мероприятия",e.days_to_event],["Порог предупреждения",e.threshold_percent==null?null:fmt(e.threshold_percent)+"%"]]:
    [["Сотрудник",e.name||person(e.resource_id)],["Оставшийся объём работ",e.hours==null?null:fmt(e.hours)+" ч"],["Доступное время",e.capacity==null?null:fmt(e.capacity)+" ч"],["Перегрузка",e.excess_hours==null?null:fmt(e.excess_hours)+" ч"]];
  for(const pair of entries){if(pair[1]===undefined||pair[1]===null)continue;const a=el("div",undefined,"fact");a.append(el("span",pair[0]),el("strong",fmt(pair[1])));list.append(a);}
  if(Array.isArray(e.tasks)){const x=el("div",undefined,"fact");x.append(el("span","Работы сотрудника"),el("strong",e.tasks.map(t=>taskName(t.task_id)+" — "+fmt(t.hours)+" ч").join("; ")));list.append(x);}
  return list;
}
function optionLabel(o){
  if(!o)return "Вариант не выбран";
  if(o.kind==="delegate_hours")return "Передать часть задачи «"+taskName(o.task_id)+"» ("+fmt(o.hours)+" ч) сотруднику «"+person(o.to_resource)+"»";
  return ({escalate_capacity:"Обсудить перегрузку с руководителем",recover_delay:"Согласовать план завершения задачи",escalate_blocker:"Сообщить руководителю о просрочке",confirm_readiness:"Уточнить готовность задачи",review_blockers:"Выяснить, что мешает выполнению",review_outreach:"Проверить каналы привлечения участников",review_registration_funnel:"Проверить этапы регистрации"})[o.kind]||"Предложенное действие";
}
function actionText(i){
  const o=i.selected_option,v=i.verification,e=i.evidence||{};
  const task="«"+taskName(e.task_id)+"»",project="«"+projectName(e.project_id)+"»";
  const assignee=tasks().find(t=>t.id===e.task_id)?.resource_id;
  if(o?.kind==="delegate_hours"&&v?.effect){
    const f=v.effect,sc=v.schedule_check;
    return "Передать часть задачи «"+taskName(f.task_id)+"» ("+fmt(f.hours)+" ч) сотруднику «"+person(f.target)+"». Подтвердить его доступность и согласие."+(sc?.confirmed_ready_by?" Указанный срок готовности этой части работы — "+date(sc.confirmed_ready_by)+".":"")+" Проект и срок задачи сохраняются.";
  }
  if(o?.kind==="escalate_capacity")return "Обсудить с руководителем дополнительное рабочее время или изменение плана для сотрудника «"+person(e.resource_id)+"». Перегрузка пока не устранена.";
  if(o?.kind==="recover_delay")return "Уточнить у исполнителя причины просрочки задачи "+task+" и согласовать план её завершения. Изменять срок только с разрешения руководителя.";
  if(o?.kind==="escalate_blocker")return "Сообщить руководителю проекта о просрочке задачи "+task+" и согласовать дальнейшие действия.";
  if(o?.kind==="confirm_readiness")return "Попросить исполнителя ("+person(assignee)+") подтвердить готовность задачи "+task+" к "+date(e.due)+".";
  if(o?.kind==="review_blockers")return "Проверить, что осталось сделать по задаче "+task+", выяснить, что мешает выполнению, и при необходимости помочь исполнителю.";
  if(o?.kind==="review_outreach"){
    const gap=Math.max(0,e.target-e.registered);
    return "Проверить, как идёт привлечение участников проекта "+project+", и согласовать дополнительные каналы. До выполнения плана осталось зарегистрировать "+fmt(gap)+" "+plural(gap,"участника","участников","участников")+".";
  }
  if(o?.kind==="review_registration_funnel")return "Проверить этапы регистрации в проекте "+project+", выяснить, на каких этапах участники не доходят до регистрации, и согласовать дальнейшие действия. Прогноз набора не рассчитан.";
  if(v?.status==="rejected")return i.agent==="resources"?"Обсудить перегрузку сотрудника с руководителем. Первоначальный вариант не прошёл проверку.":"Передать вопрос руководителю. Первоначальный вариант не прошёл проверку.";
  if(i.action_origin==="rule"){
    if(i.agent==="schedule")return e.days_to_due<0?"Уточнить причины просрочки задачи "+task+" и согласовать план завершения.":"Уточнить у исполнителя, успеет ли он завершить задачу "+task+" в срок.";
    if(i.agent==="resources")return "Обсудить перераспределение работы между сотрудниками или изменение сроков с руководителем.";
    if(i.agent==="registration")return "Проверить динамику регистрации и согласовать дополнительные каналы привлечения участников.";
  }
  return i.action;
}
function renderRisks(){
  const box=$("issues");
  if(!last){empty(box,"Анализ ещё не выполнен","Запустите анализ для получения рекомендаций.",needAnalysis);return;}
  const p=$("priority-filter").value,agent=$("agent-filter").value,issues=last.issues.filter(i=>(!p||i.priority===p)&&(!agent||i.agent===agent));
  if(!issues.length){empty(box,"Нет подходящих отклонений",last.issues.length?"Измените фильтры.":"По выбранному режиму отклонений не выявлено.");return;}
  box.replaceChildren();
  for(const i of issues){
    const card=el("article",undefined,"issue"),head=el("div",undefined,"issue-top"),h=el("div");h.append(el("p",labels[i.agent],"issue-meta"),el("h3",issueTitle(i),"issue-title"),el("p",i.project_ids.map(projectName).join(" · "),"issue-meta"));head.append(h,chip(i.priority==="high"?"Высокий приоритет":"Средний приоритет",i.priority));card.append(head);
    const action=el("div",undefined,"issue-action");action.append(el("strong",i.action_origin==="ollama"?"Предложение модели (без расчётной проверки)":"Рекомендация"),el("p",actionText(i)));card.append(action);
    const v=i.verification;
    if(v){
      const proof=el("div",undefined,"proof"),map={capacity_verified:[v.schedule_check?.status==="pass"?"Проверка срока и загрузки пройдена":"Проверка загрузки пройдена","clear"],manual_review:["Требуется решение руководителя","medium"],rejected:["Вариант не прошёл проверку","high"]};proof.append(chip(...(map[v.status]||["Требуется проверка","medium"])));
      if(v.effect){const f=v.effect;proof.append(el("p","Загрузка по расчёту: "+person(f.source)+" — "+fmt(f.source_before)+" → "+fmt(f.source_after)+" ч; "+person(f.target)+" — "+fmt(f.target_before)+" → "+fmt(f.target_after)+" ч."));}
      const u=el("ul");for(const c of v.checks||[])u.append(el("li",checkText(c)));if(u.children.length)proof.append(u);
      if(v.status==="capacity_verified")proof.append(el("p","Для выполнения нужно решение руководителя. Изменения не внесены.","detail-note"));
      if(i.fallback)proof.append(el("p","Первоначальный вариант не принят. Предложено другое действие.","detail-note"));
      if(i.model_review)proof.append(el("p","Рецензент: "+(i.model_review.verdict==="review"?"есть замечания":"замечаний нет")+". Это мнение модели, а не результат расчётной проверки.","detail-note"));
      card.append(proof);
    }
    const fd=el("details");fd.append(el("summary","Основания для рекомендации"),facts(i));card.append(fd);
    if(research||i.model_review||i.action_origin==="constrained_llm"){
      const raw=el("details");raw.append(el("summary",research?"Ответы модели и технические данные":"Ответ модели (без редактирования)"));
      if(i.rationale&&(research||i.action_origin==="constrained_llm"))raw.append(el("p","Обоснование (исходный текст): "+i.rationale,"detail-note"));
      if(i.model_review)raw.append(el("p","Рецензия модели, дословно: "+i.model_review.reason,"detail-note"));
      if(research)raw.append(el("pre",JSON.stringify({id:i.id,action_origin:i.action_origin,evidence:i.evidence,selected_option:i.selected_option,verification:v},null,2)));card.append(raw);
    }
    box.append(card);
  }
}
function renderAgents(){
  const k=$("negotiation-kpis"),box=$("negotiation-cases"),messages=$("messages"),trace=$("trace");k.replaceChildren();messages.replaceChildren();
  if(!last){empty(box,"Согласование ещё не проводилось","После запуска анализа здесь будут показаны рассмотренные варианты и заключения агентов.",needAnalysis);empty(trace,"Нет записей","Запустите анализ портфеля.");return;}
  const n=last.negotiation_summary;
  if(!n)empty(box,"Режим без согласования","Выберите режим, в котором агенты согласуют предложения.",needAnalysis);
  else{
    kpis(k,[{label:"Конфликты",value:n.cases},{label:"Этапы согласования",value:n.rounds},{label:"Согласованные варианты",value:n.agreements},{label:"Варианты изменены",value:n.changed_actions},{label:"Нужно решение руководителя",value:n.manual_cases}]);
    if(!last.negotiation_cases.length)empty(box,"Нет конфликтов для согласования","Не найдено конфликтов загрузки, требующих согласования.");
    else{
      box.replaceChildren();
      for(const c of last.negotiation_cases){
        const issue=last.issues.find(i=>i.id===c.signal_id),a=el("article",undefined,"neg-case"),h=el("div",undefined,"case-heading"),b=el("div");b.append(el("h3",issue?issueTitle(issue):"Конфликт загрузки"),el("p","Первоначальный вариант: "+optionLabel(c.initial_option)),el("p","Итог: "+optionLabel(c.final_option)));h.append(b,chip(outcomeLabels[c.outcome]||"Требуется рассмотрение",c.outcome==="agreement"?"clear":"medium"));a.append(h);
        if(research&&c.initial_rationale)a.append(el("p","Первоначальное обоснование, дословно: "+c.initial_rationale,"detail-note"));
        for(const round of c.rounds){
          const x=el("div",undefined,"round"),sc=round.schedule_check,cap=round.capacity_check,rh=el("div",undefined,"round-header");
          rh.append(el("h3","Этап "+round.round+" · "+optionLabel(round.candidate)),chip(sc.status==="pass"?"Проверка срока пройдена":sc.status==="uncertain"?"Нет сведений о готовности":"Проверка срока не пройдена",sc.status==="pass"?"clear":"high"));x.append(rh);
          x.append(el("p","Срок готовности части работы: "+date(sc.confirmed_ready_by)+" · Не позднее: "+date(sc.latest_allowed)),el("p",checkText(sc.reason)));
          if(cap.effect){const f=cap.effect;x.append(el("p","Загрузка при перераспределении: "+person(f.source)+" — "+fmt(f.source_before)+" → "+fmt(f.source_after)+" ч; "+person(f.target)+" — "+fmt(f.target_before)+" → "+fmt(f.target_after)+" ч."));}
          else x.append(el("p",cap.status==="capacity_verified"?"Проверка загрузки пройдена":"Проверка загрузки не пройдена."));
          for(const [name,ad] of [["Агент контроля сроков → Агент управления ресурсами",round.schedule_advice],["Агент управления ресурсами → Координатор",round.resource_advice]]){
            const m=el("div",undefined,"message");m.append(el("strong",name+" · "+(ad.verdict==="support"?"Поддерживает предложение":"Есть замечания")),el("small",ad.origin==="llm"?"Мнение модели — нужна проверка":ad.origin==="rule"?"Вывод по правилам":"Не получен корректный ответ модели"));if(ad.origin==="rule"){m.append(el("p",checkText(ad.reason)));}else{const d=el("details");d.append(el("summary","Ответ модели (без редактирования)"),el("p",ad.reason));if(research)d.open=true;m.append(d);}x.append(m);
          }
          x.append(el("p","Координатор: "+(decisionLabels[round.decision]||"Нужна проверка"),"decision"));a.append(x);
        }
        box.append(a);
      }
    }
    if(research)for(const m of last.messages||[]){const d=el("details");d.append(el("summary",m.sequence+". "+roleNames[m.sender]+" → "+roleNames[m.recipient]+" · "+(messageLabels[m.kind]||m.kind)),el("pre",JSON.stringify(m,null,2)));messages.append(d);}
  }
  const ul=el("ol",undefined,"timeline");
  for(const t of last.trace){const l=el("li");l.append(el("strong",research?t.step:({"Проверка портфельных ограничений":"Проверка рекомендаций","Протокол LLM":"Проверка ответов модели","Согласование ресурсов и сроков":"Согласование загрузки и сроков"}[t.step]||t.step)),el("p",research?t.detail:traceText(t.detail)),el("small",t.ms===undefined?"":duration(t.ms)));ul.append(l);}
  trace.replaceChildren(ul);
}
function renderData(){
  if(portfolio){const c=counts();kpis("data-summary",[{label:"По состоянию на",value:date(portfolio.as_of)},{label:"Проекты",value:c.projects},{label:"Задачи",value:c.tasks},{label:"Сотрудники",value:portfolio.resources.length}]);$("data-source").textContent=sourceName;}
  $("download-input").disabled=!portfolio;
  const list=$("sample-list");list.replaceChildren();
  for(const [key,path,name,desc] of sampleDefs){const c=el("div",undefined,"sample-card "+(sampleKey===key?"selected":"")),h=el("h3",name),b=el("button",sampleKey===key?"Загружен":"Загрузить пример","button "+(sampleKey===key?"primary":"secondary"));b.disabled=busy||sampleKey===key;b.addEventListener("click",()=>loadSample(key));c.append(h,el("p",desc),b);list.append(c);}
}
function reportMetrics(target){
  if(!last){empty(target,"Нет результата","После анализа здесь появятся показатели.",needAnalysis);return;}
  const box=$(target);box.replaceChildren();
  const s=last.inference,stats=[{label:"Запросы к модели",value:last.llm_calls},{label:"Время анализа",value:duration(last.elapsed_ms)},{label:"Ошибки формата",value:last.model_protocol?.invalid_responses??0},{label:"Резервные ответы",value:last.model_protocol?.fallbacks??0}];
  if(s)stats.push({label:"Запросы без адаптера",value:s.base_calls},{label:"Запросы с адаптером",value:s.adapter_calls},{label:"Подготовка модели",value:duration(s.preparation_ms)});
  const k=el("div",undefined,"kpis compact");kpis(k,stats);box.append(el("p",modeLabels[last.mode],"report-name"),k);
  if(last.model)box.append(el("p","Модель: "+last.model,"detail-note"));
  if(s)box.append(el("p","Версия весов: "+s.model_revision+" · "+s.quantization+" · Декодирование: "+s.decoding,"detail-note"));
  if(last.model_protocol?.events?.length){const d=el("details");d.append(el("summary","Сведения о нарушениях формата"),el("pre",JSON.stringify(last.model_protocol.events,null,2)));box.append(d);}
}
function renderReports(){
  $("download").disabled=!last;
  if(!last){empty("report-summary","Отчёт ещё не сформирован","После анализа сможете скачать отчёт.",needAnalysis);reportMetrics("report-metrics");reportMetrics("research-metrics");$("generation-table").replaceChildren();return;}
  const box=$("report-summary"),k=el("div",undefined,"kpis compact"),s=last.summary;
  kpis(k,[{label:"Проекты",value:s.projects},{label:"Задачи",value:s.tasks},{label:"Выявленные отклонения",value:s.signals},{label:"Высокий приоритет",value:s.high},{label:"Межпроектные отклонения",value:s.cross_project}]);
  box.replaceChildren(el("p",publicMode(last.mode),"report-name"),el("p","По состоянию на "+date(last.as_of)+" · Версия расчётного режима "+(last.version||"0.1"),"report-meta"),k);
  if(last.verification_summary){const v=last.verification_summary;box.append(el("p","Оценка перегрузки при выполнении рекомендаций: "+fmt(v.excess_before)+" → "+fmt(v.excess_after)+" ч."));}
  if(last.negotiation_summary)box.append(el("p","Вариантов согласовано агентами: "+last.negotiation_summary.agreements+"; выбрано по правилам при разногласиях: "+last.negotiation_summary.policy_arbitrations+".","detail-note"));
  box.append(el("p","В JSON сохранены исходные ответы и технические идентификаторы. Рекомендации не применены к данным.","detail-note"));
  reportMetrics("report-metrics");reportMetrics("research-metrics");
  if(last.inference?.generations?.length)table("generation-table",["№","Этап","Веса","Входные / выходные токены","Время"],last.inference.generations.map(g=>[g.call,phases[g.phase]||g.phase,g.weights==="adapter"?"С адаптером":"Базовые",fmt(g.input_tokens)+" / "+fmt(g.output_tokens),duration(g.elapsed_ms)]));else $("generation-table").replaceChildren();
}
function renderAll(){overview();renderProjects();renderTeam();renderRisks();renderAgents();renderData();renderReports();}
async function installData(data,source,key=null){
  const p=await api("/api/preview",{portfolio:data});
  portfolio=data;preview=p;sourceName=source;sampleKey=key;last=null;editorDirty=false;updateMode();
  $("input").value=JSON.stringify(data,null,2);$("priority-filter").value="";$("agent-filter").value="";$("task-filter").value="";
  renderAll();
}
async function loadSample(key){
  if(busy)return;const def=sampleDefs.find(x=>x[0]===key);if(!def)return;
  setBusy(true);notify("Загружаем данные…","busy");
  try{const data=await api(def[1]);await installData(data,"Пример · "+def[2],key);notify("Пример загружен.");}
  catch(e){notify("Не удалось загрузить данные: "+errorText(e.message),"error");}
  finally{setBusy(false);renderData();}
}
function downloadJson(value,name){
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"})),a=el("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1200);
}
async function run(){
  if(busy||!portfolio)return;
  if(editorDirty){setView(true);go("data");notify("Сначала примените или отмените изменения в редакторе данных.","error");return;}
  const mode=research?$("mode").value:$("work-mode").value;
  setBusy(true,true);notify(["coordinated","verified","demo"].includes(mode)?"Анализируем по правилам…":"Анализируем данные. Это может занять несколько минут. Не закрывайте приложение.","busy");
  try{
    const r=await api("/api/analyze",{portfolio,mode,model:$("model").value});last=r;updateMode();renderAll();notify("Анализ завершён.");go("overview");
  }catch(e){notify("Анализ не завершён: "+errorText(e.message)+(last?" Показан предыдущий завершённый результат.":""),"error");}
  finally{setBusy(false);renderData();}
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-page],[data-go]");if(b)go(b.dataset.page||b.dataset.go);});
$("work-view").addEventListener("click",()=>{if(research)setView(false)});
$("research-view").addEventListener("click",()=>{if(!research)setView(true)});
$("work-mode").addEventListener("change",updateMode);$("mode").addEventListener("change",()=>{researchChosen=true;updateMode();});
$("analyze").addEventListener("click",run);$("research-analyze").addEventListener("click",run);
$("project-filter").addEventListener("change",renderTasks);$("task-filter").addEventListener("change",renderTasks);
$("priority-filter").addEventListener("change",renderRisks);$("agent-filter").addEventListener("change",renderRisks);
$("input").addEventListener("input",()=>editorDirty=true);
$("reset-json").addEventListener("click",()=>{$("input").value=portfolio?JSON.stringify(portfolio,null,2):"";editorDirty=false;notify("Правки отменены.")});
$("apply-json").addEventListener("click",async()=>{
  if(busy)return;setBusy(true);notify("Проверяем данные…","busy");
  try{await installData(JSON.parse($("input").value),"Отредактированные данные");notify("Изменения применены.");}catch(e){notify("Данные не применены: "+errorText(e.message),"error");}finally{setBusy(false);renderData();}
});
$("file").addEventListener("change",async e=>{
  if(busy)return;const file=e.target.files[0];if(!file)return;setBusy(true);notify("Проверяем файл…","busy");
  try{if(file.size>1000000)throw Error("Файл больше 1 МБ.");const d=JSON.parse((await file.text()).replace(/^\uFEFF/,""));await installData(d,"Импортированный файл: "+file.name);notify("Данные загружены и проверены.");}
  catch(err){notify("Не удалось загрузить: "+errorText(err.message),"error");}
  finally{e.target.value="";setBusy(false);renderData();}
});
$("download").addEventListener("click",()=>{if(last)downloadJson(last,"portfolio_report_"+last.mode+"_"+last.as_of+".json")});
$("download-input").addEventListener("click",()=>{if(portfolio)downloadJson(portfolio,"portfolio_"+portfolio.as_of+".json")});
setView(false);go("overview");loadSample("extended");
