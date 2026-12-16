import { $, addDays, api, bindForm, button, closeModal, confirmAction, dateText, el, empty, notify, option, showModal, today, values } from './core.js';

export function setupWorkouts(ctx) {
  let editingWorkout=null,editingRoutine=null,historySequence=0;
  function fillRoutineOptions(selected='') {
    const picker=$('#workout-routine');picker.replaceChildren();option(picker,'','No routine');
    ctx.store.routines.forEach(routine=>option(picker,routine.id,routine.name));picker.value=selected||'';
  }
  function applyRoutine(routine) {
    if(!routine)return;$('#workout-activity').value=routine.activity;$('#workout-duration').value=routine.duration_minutes;
  }
  function openWorkout(workout=null,routine=null) {
    editingWorkout=workout;const form=$('#workout-form');form.reset();fillRoutineOptions(workout?.routine_id||routine?.id);
    $('#workout-title').textContent=workout?'Edit workout':'Log a workout';$('#workout-date').value=workout?.workout_date||today();
    $('#workout-activity').value=workout?.activity||'';$('#workout-duration').value=workout?.duration_minutes||'';$('#workout-notes').value=workout?.notes||'';
    if(routine)applyRoutine(routine);showModal('workout-dialog');
  }
  $('#add-workout').addEventListener('click',()=>openWorkout());
  $('#workout-routine').addEventListener('change',event=>applyRoutine(ctx.store.routines.find(routine=>routine.id===Number(event.target.value))));
  bindForm('workout-form',async form=>{
    const input=values(form),routineId=input.routine_id?Number(input.routine_id):null;
    const payload={workout_date:input.workout_date,activity:input.activity,duration_minutes:input.duration_minutes===''?null:Number(input.duration_minutes),notes:input.notes};
    if(!editingWorkout||routineId!==editingWorkout.routine_id)payload.routine_id=routineId;
    await api(editingWorkout?`/workouts/${editingWorkout.id}`:'/workouts',editingWorkout?'PATCH':'POST',payload);
    closeModal('workout-dialog');notify(editingWorkout?'Workout updated.':'Workout saved. One more effort recorded.');await ctx.refresh();
  });
  function openRoutine(routine=null){
    editingRoutine=routine;const form=$('#routine-form');form.reset();$('#routine-title').textContent=routine?'Edit routine':'Create routine';
    for(const name of ['name','activity','duration_minutes','instructions'])form.elements.namedItem(name).value=routine?.[name]||'';
    showModal('routine-dialog');
  }
  $('#add-routine').addEventListener('click',()=>openRoutine());
  bindForm('routine-form',async form=>{
    const payload=values(form);payload.duration_minutes=payload.duration_minutes===''?null:Number(payload.duration_minutes);
    await api(editingRoutine?`/routines/${editingRoutine.id}`:'/routines',editingRoutine?'PATCH':'POST',payload);
    closeModal('routine-dialog');notify(editingRoutine?'Routine updated.':'Routine created. Your next session is ready.');await ctx.refresh();
  });
  function workoutRows(host,records,editable=false){
    host.replaceChildren();if(!records.length){empty(host,'A little movement belongs here.','Log a workout, or adjust your history filters.');return;}
    records.forEach(record=>{
      const row=el('div','workout-row');row.append(el('span','workout-icon','↗'));
      const main=el('div','workout-main');main.append(el('strong','',record.activity),el('p','workout-meta',dateText(record.workout_date)+(record.routine_name?' · '+record.routine_name:'')));
      if(editable&&record.notes)main.append(el('p','workout-notes',record.notes));row.append(main,el('span','workout-time',`${record.duration_minutes} min`));
      if(editable){const actions=el('div','row-actions');const edit=button('Edit',()=>openWorkout(record),'text-button');edit.dataset.focusKey=`workout-${record.id}-edit`;edit.setAttribute('aria-label',`Edit workout ${record.activity} on ${dateText(record.workout_date)}`);
        const remove=button('Delete',()=>confirmAction('Delete this workout?',`${record.activity} · ${dateText(record.workout_date)} · ${record.duration_minutes} min. Your personal and active shared-goal totals will update.`,'Delete workout',async()=>{await api(`/workouts/${record.id}`,'DELETE',{});notify('Workout deleted. Your totals are up to date.');await ctx.refresh();}),'text-button delete');remove.dataset.focusKey=`workout-${record.id}-delete`;remove.setAttribute('aria-label',`Delete workout ${record.activity} on ${dateText(record.workout_date)}`);actions.append(edit,remove);row.append(actions);}
      host.append(row);
    });
  }
  async function loadHistory(){
    const sequence=++historySequence,epoch=ctx.epoch;const params=new URLSearchParams(new FormData($('#filter-form')));
    const result=await api('/workouts?'+params);
    if(sequence!==historySequence||epoch!==ctx.epoch||!ctx.session.user?.verified)return;
    $('#history-count').textContent=`${result.workouts.length} workout${result.workouts.length===1?'':'s'}`;workoutRows($('#history-workouts'),result.workouts,true);
  }
  $('#filter-form').addEventListener('submit',event=>{event.preventDefault();ctx.run(loadHistory);});
  $('#filter-form').addEventListener('reset',()=>requestAnimationFrame(()=>ctx.run(loadHistory)));
  async function render(){
    const end=addDays(ctx.week,6);
    workoutRows($('#recent-workouts'),ctx.store.workouts.filter(record=>record.workout_date>=ctx.week&&record.workout_date<=end).slice(0,4));
    const host=$('#routines-list');host.replaceChildren();
    if(!ctx.store.routines.length)empty(host,'Build a routine you’ll return to.','Save an activity, planned duration, and exercise instructions for your next session.');
    ctx.store.routines.forEach(routine=>{
      const card=el('article','card routine-card');card.append(el('p','eyebrow',routine.activity),el('h3','',routine.name),el('p','routine-duration',`${routine.duration_minutes} planned minutes`));
      if(routine.instructions)card.append(el('p','routine-instructions',routine.instructions));
      const actions=el('div','inline-actions');actions.append(button('Log this routine',()=>openWorkout(null,routine),'primary',`routine-${routine.id}-log`),button('Edit',()=>openRoutine(routine),'text-button',`routine-${routine.id}-edit`),button('Delete',()=>confirmAction('Delete this routine?',`${routine.name} will be removed. Past workout logs keep their saved routine name and minutes.`,'Delete routine',async()=>{await api(`/routines/${routine.id}`,'DELETE',{});notify('Routine deleted. Past workout logs are preserved.');await ctx.refresh();}),'text-button delete',`routine-${routine.id}-delete`));card.append(actions);host.append(card);
    });
    await loadHistory();
  }
  return {render,loadHistory};
}
