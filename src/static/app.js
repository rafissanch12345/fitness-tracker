'use strict';
const $ = (selector) => document.querySelector(selector);
const token = $('meta[name="csrf-token"]').content;
const state = { week: null, summary: null, workouts: [], history: [], editing: null, deleting: null, refreshId: 0, historyId: 0 };
const today = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-${String(now.getDate()).padStart(2,'0')}`;
};
const parseDate = (text) => { const [y,m,d] = text.split('-').map(Number); return new Date(y,m-1,d,12); };
const iso = (value) => `${value.getFullYear()}-${String(value.getMonth()+1).padStart(2,'0')}-${String(value.getDate()).padStart(2,'0')}`;
const addDays = (text, days) => { const value = parseDate(text); value.setDate(value.getDate()+days); return iso(value); };
const weekStart = (text) => { const value=parseDate(text); return addDays(text,-((value.getDay()+6)%7)); };
const displayDate = (text, opts={month:'short',day:'numeric',year:'numeric'}) => parseDate(text).toLocaleDateString('en-US',opts);
const weekText = (start) => `${displayDate(start,{month:'short',day:'numeric'})} – ${displayDate(addDays(start,6))}`;
const element = (tag, className, text) => { const el=document.createElement(tag);if(className)el.className=className;if(text!==undefined)el.textContent=text;return el; };

async function api(path, method='GET', payload) {
  let response;
  try {
    response = await fetch(path,{ method, credentials:'same-origin', headers: payload === undefined ? {} : {'Content-Type':'application/json','X-CSRF-Token':token}, ...(payload===undefined?{}:{body:JSON.stringify(payload)}) });
  } catch (_) { throw new Error('Could not reach the app. Check that it is running, then try again.'); }
  if(response.status===204)return null;
  const result=await response.json();
  if(!response.ok){ const error=new Error(result.error?.message||'The request could not be completed.');error.fields=result.error?.fields||{};error.status=response.status;throw error; }
  return result;
}
function showError(target, message) { target.textContent=message;target.hidden=!message; }
function notify(message) { $('#notice').textContent=message;$('#notice').hidden=false; }
function clearErrors(form) {
  form.querySelectorAll('[aria-invalid]').forEach(el=>el.removeAttribute('aria-invalid'));
  form.querySelectorAll('.field-error').forEach(el=>el.textContent='');
  const banner=form.querySelector('.error-banner');if(banner)showError(banner,'');
}
function formErrors(form, banner, error, mapping) {
  clearErrors(form);showError(banner,error.message);
  for(const [key,message] of Object.entries(error.fields||{})){
    const input=mapping[key];if(!input)continue;
    input.setAttribute('aria-invalid','true');
    const description=document.getElementById(input.getAttribute('aria-describedby'));if(description)description.textContent=message;
  }
  (form.querySelector('[aria-invalid="true"]')||banner).focus();
}
function busy(button, working, label, busyLabel='Saving…') { button.disabled=working;button.textContent=working?busyLabel:label; }

function renderChart(days) {
  const host=$('#weekly-chart');host.replaceChildren();
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 560 205');svg.setAttribute('role','img');
  const description=days.map(day=>`${displayDate(day.date,{weekday:'long'})}: ${day.minutes} minutes`).join('; ');
  svg.setAttribute('aria-label',description);
  const ceiling=Math.max(30,Math.ceil(Math.max(...days.map(day=>day.minutes))/30)*30);
  function part(type,attrs,text){const node=document.createElementNS(ns,type);for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);if(text!==undefined)node.textContent=text;svg.append(node);return node;}
  for(let i=0;i<=3;i++){
    const y=162-i*45;
    part('line',{x1:37,x2:551,y1:y,y2:y,class:'chart-grid'});
    part('text',{x:29,y:y+4,'text-anchor':'end',class:'chart-axis'},String(Math.round(ceiling*i/3)));
  }
  days.forEach((day,i)=>{
    const x=57+i*71, height=day.minutes/ceiling*135;
    part('rect',{x,y:162-Math.max(2,height),width:31,height:Math.max(2,height),rx:5,class:'chart-bar'+(day.date===today()?' today':'')});
    part('text',{x:x+15.5,y:190,'text-anchor':'middle',class:'chart-axis'},displayDate(day.date,{weekday:'short'}));
  });
  host.append(svg);
}
function emptyState(host, filtered) {
  const wrap=element('div','empty-state');wrap.append(element('span','','↗'),element('h3','',filtered?'No workouts match these filters.':'Your next small step starts here.'),element('p','',filtered?'Try another date range or activity name.':'Log your first workout. A short walk counts, too.'));
  if(!filtered){const button=element('button','secondary','Log a workout');button.type='button';button.addEventListener('click',()=>openWorkout());wrap.append(button);}
  host.append(wrap);
}
function renderWorkouts(host, workouts, editable=false, filtered=false) {
  host.replaceChildren();if(!workouts.length){emptyState(host,filtered);return;}
  for(const workout of workouts){
    const row=element('div','workout-row');row.append(element('span','workout-icon','↗'));
    const main=element('div','workout-main');main.append(element('strong','',workout.activity),element('p','workout-meta',displayDate(workout.workout_date)));
    if(editable&&workout.notes)main.append(element('p','workout-notes',workout.notes));
    row.append(main,element('span','workout-time',`${workout.duration_minutes} min`));
    if(editable){const actions=element('div','row-actions');for(const action of ['Edit','Delete']){const button=element('button',action==='Delete'?'delete':'',action);button.type='button';button.setAttribute('aria-label',`${action} ${workout.activity} on ${displayDate(workout.workout_date)}`);button.addEventListener('click',()=>action==='Edit'?openWorkout(workout):openDelete(workout));actions.append(button);}row.append(actions);}
    host.append(row);
  }
}
function renderSummary(summary) {
  $('#stat-minutes').textContent=summary.minutes.toLocaleString();$('#stat-count').textContent=summary.count;$('#stat-days').textContent=summary.active_days;
  $('#goal-percent').textContent=summary.progress_percent===null?'—':`${summary.progress_percent}%`;
  $('#goal-ring-label').textContent=summary.target_minutes===null?'No goal set':'of your goal';
  $('#goal-detail').textContent=summary.target_minutes===null?'Set a target that fits your week.':`${summary.minutes.toLocaleString()} of ${summary.target_minutes.toLocaleString()} minutes`;
  $('#goal-progress').value=Math.min(100,summary.progress_percent||0);
  $('#dashboard-goal').textContent=summary.target_minutes===null?'Set weekly goal ↗':'Edit weekly goal ↗';
  $('#settings-goal').textContent=summary.target_minutes===null?'Set weekly goal':'Edit weekly goal';
  $('#goal-settings-current').textContent=summary.target_minutes===null?`No goal set for ${weekText(summary.week_start)}`:`${summary.target_minutes.toLocaleString()} minutes · ${weekText(summary.week_start)}`;
  renderChart(summary.days);
}
async function refresh() {
  const requestId=++state.refreshId;const week=state.week;
  showError($('#page-error'),'');$('#view-dashboard').setAttribute('aria-busy','true');
  try {
    const [summary,result]=await Promise.all([api(`/api/summary?week=${week}`),api(`/api/workouts?start=${week}&end=${addDays(week,6)}`)]);
    if(requestId!==state.refreshId)return;
    state.summary=summary;state.workouts=result.workouts;renderSummary(summary);renderWorkouts($('#recent-workouts'),result.workouts.slice(0,4));
  } catch(error){if(requestId===state.refreshId){showError($('#page-error'),error.message);state.summary=null;}}
  finally{if(requestId===state.refreshId)$('#view-dashboard').setAttribute('aria-busy','false');}
}
async function loadHistory() {
  const requestId=++state.historyId;const form=$('#filter-form');clearErrors(form);
  const query=new URLSearchParams(new FormData(form));const button=form.querySelector('[type=submit]');busy(button,true,'Apply filters','Loading…');
  try{const result=await api(`/api/workouts?${query}`);if(requestId!==state.historyId)return;state.history=result.workouts;$('#history-count').textContent=`${result.workouts.length} workout${result.workouts.length===1?'':'s'}`;renderWorkouts($('#history-workouts'),result.workouts,true,[...query.values()].some(Boolean));}
  catch(error){if(requestId===state.historyId){showError($('#page-error'),error.message);for(const [field,message] of Object.entries(error.fields||{})){const el=$(`#filter-${field}-error`);if(el)el.textContent=message;}$('#history-count').textContent='';$('#history-workouts').replaceChildren();}}
  finally{if(requestId===state.historyId)busy(button,false,'Apply filters');}
}
function setWeek(value) {
  if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||value<'1900-01-01'||value>'9998-12-31')return;
  state.week=weekStart(value);$('#week-date').value=value;$('#week-label').textContent=weekText(state.week);refresh();
}
function switchView() {
  const name=location.hash.slice(1)||'dashboard';const valid=['dashboard','history','goals'].includes(name)?name:'dashboard';
  for(const view of ['dashboard','history','goals'])$(`#view-${view}`).hidden=view!==valid;
  document.querySelectorAll('[data-view]').forEach(link=>{if(link.dataset.view===valid)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
  const titles={dashboard:['Your week in motion.','Every little effort adds up. Here’s yours.','Overview'],history:['A record of showing up.','Your workouts, all in one place.','Workout history'],goals:['Make it your own.','Set a weekly target that works for you.','Weekly goals']};
  const [title,subtitle,crumb]=titles[valid];$('#page-title').textContent=title;$('#page-subtitle').textContent=subtitle;$('#breadcrumb').textContent=`Your activity / ${crumb}`;
  showError($('#page-error'),'');if(valid==='history')loadHistory();
}
let dialogTrigger=null;
function showDialog(dialog) {dialogTrigger=document.activeElement;dialog.showModal();}
for(const dialog of document.querySelectorAll('dialog')){
  dialog.querySelectorAll('.close-dialog').forEach(button=>button.addEventListener('click',()=>dialog.close()));
  dialog.addEventListener('close',()=>{if(dialogTrigger?.isConnected)dialogTrigger.focus();else $('#add-workout').focus();});
}
function openWorkout(workout=null) {
  const form=$('#workout-form');form.reset();clearErrors(form);state.editing=workout;
  $('#workout-title').textContent=workout?'Edit workout':'Log a workout';
  $('#workout-date').value=workout?.workout_date||today();$('#workout-activity').value=workout?.activity||'';$('#workout-duration').value=workout?.duration_minutes||'';$('#workout-notes').value=workout?.notes||'';
  showDialog($('#workout-dialog'));
}
$('#add-workout').addEventListener('click',()=>openWorkout());
$('#workout-form').addEventListener('submit',async(event)=>{
  event.preventDefault();const button=$('#save-workout');if(button.disabled)return;
  const payload={workout_date:$('#workout-date').value,activity:$('#workout-activity').value,duration_minutes:$('#workout-duration').value===''?null:Number($('#workout-duration').value),notes:$('#workout-notes').value};
  busy(button,true,'Save workout');
  try{await api(state.editing?`/api/workouts/${state.editing.id}`:'/api/workouts',state.editing?'PATCH':'POST',payload);$('#workout-dialog').close();notify(state.editing?'Workout updated.':'Workout saved. One more effort recorded.');await Promise.all([refresh(),loadHistory()]);}
  catch(error){formErrors($('#workout-form'),$('#workout-form-error'),error,{workout_date:$('#workout-date'),activity:$('#workout-activity'),duration_minutes:$('#workout-duration'),notes:$('#workout-notes')});}
  finally{busy(button,false,'Save workout');}
});
function openGoal(){clearErrors($('#goal-form'));$('#goal-target').value=state.summary?.target_minutes||'';$('#goal-week-description').textContent=weekText(state.week);showDialog($('#goal-dialog'));}
$('#dashboard-goal').addEventListener('click',openGoal);$('#settings-goal').addEventListener('click',openGoal);
$('#goal-form').addEventListener('submit',async(event)=>{
  event.preventDefault();const button=$('#save-goal');if(button.disabled)return;busy(button,true,'Save goal');
  try{await api(`/api/goals/${state.week}`,'PUT',{target_minutes:$('#goal-target').value===''?null:Number($('#goal-target').value)});$('#goal-dialog').close();notify('Weekly goal saved. Make it your own.');await refresh();}
  catch(error){formErrors($('#goal-form'),$('#goal-form-error'),error,{target_minutes:$('#goal-target')});}
  finally{busy(button,false,'Save goal');}
});
function openDelete(workout){state.deleting=workout;$('#delete-description').textContent=`${workout.activity} · ${displayDate(workout.workout_date)} · ${workout.duration_minutes} min`;showError($('#delete-error'),'');showDialog($('#delete-dialog'));$('#cancel-delete').focus();}
$('#confirm-delete').addEventListener('click',async()=>{
  const button=$('#confirm-delete');if(button.disabled)return;busy(button,true,'Delete workout','Deleting…');
  try{await api(`/api/workouts/${state.deleting.id}`,'DELETE',{});$('#delete-dialog').close();notify('Workout deleted. Your totals are up to date.');await Promise.all([refresh(),loadHistory()]);}
  catch(error){showError($('#delete-error'),error.message);}
  finally{busy(button,false,'Delete workout');}
});
$('#filter-form').addEventListener('submit',event=>{event.preventDefault();showError($('#page-error'),'');loadHistory();});
$('#filter-form').addEventListener('reset',()=>{requestAnimationFrame(()=>{showError($('#page-error'),'');loadHistory();});});
$('#previous-week').addEventListener('click',()=>setWeek(addDays(state.week,-7)));$('#next-week').addEventListener('click',()=>setWeek(addDays(state.week,7)));$('#this-week').addEventListener('click',()=>setWeek(today()));$('#week-date').addEventListener('change',event=>{if(event.target.value)setWeek(event.target.value);});
window.addEventListener('hashchange',switchView);
setWeek(today());switchView();
