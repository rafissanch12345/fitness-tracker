import { $, api, bindForm, button, closeModal, confirmAction, el, empty, notify, option, showModal, values, weekText } from './core.js';

export function setupGoals(ctx) {
  $('#dashboard-goal').addEventListener('click',()=>{
    $('#personal-goal-form').reset();$('#personal-goal-target').value=ctx.store.summary?.target_minutes||'';$('#personal-goal-week').textContent=weekText(ctx.week);showModal('personal-goal-dialog');
  });
  bindForm('personal-goal-form',async form=>{const input=values(form);await api(`/goals/${ctx.week}`,'PUT',{target_minutes:input.target_minutes===''?null:Number(input.target_minutes)});closeModal('personal-goal-dialog');notify('Your personal weekly goal is saved.');await ctx.refresh();});
  ctx.openSharedGoal=partnerId=>{
    if(!ctx.store.partners.length){location.hash='invitations';notify('Accept a partner invitation before proposing a shared goal.');return;}
    const form=$('#shared-goal-form');form.reset();const select=$('#shared-goal-partner');select.replaceChildren();
    ctx.store.partners.forEach(partner=>option(select,partner.id,partner.display_name));if(partnerId)select.value=partnerId;
    $('#shared-goal-week').value=ctx.week;showModal('shared-goal-dialog');
  };
  $('#add-shared-goal').addEventListener('click',()=>ctx.openSharedGoal());
  bindForm('shared-goal-form',async form=>{
    const input=values(form);await api('/shared-goals','POST',{title:input.title,week:input.week,partner_id:input.partner_id?Number(input.partner_id):null,target_minutes:input.target_minutes===''?null:Number(input.target_minutes)});
    closeModal('shared-goal-dialog');notify('Goal proposed. Progress stays private until your partner accepts.');await ctx.refresh();
  });
  async function respond(id,action){await api(`/shared-goals/${id}/respond`,'POST',{action});notify(action==='accept'?'Shared goal accepted. Your weekly totals are now shared with this partner.':action==='decline'?'Goal proposal declined.':'Goal archived. Weekly progress is no longer shared.');await ctx.refresh();}
  function render(){
    const host=$('#shared-goals-list');host.replaceChildren();
    if(!ctx.store.shared.length)empty(host,'A small win, together.','Connect with a partner, then propose a goal you both agree on.');
    ctx.store.shared.forEach(goal=>{
      const card=el('article','card shared-goal-card'),heading=el('div','card-heading');heading.append(el('span','eyebrow',`WITH ${goal.partner.display_name.toUpperCase()}`),el('span','status-pill '+goal.status,goal.status==='active'?'Active':goal.status==='pending'?'Pending acceptance':goal.status[0].toUpperCase()+goal.status.slice(1)));card.append(heading,el('h2','',goal.title),el('p','muted',weekText(goal.week_start)));
      if(goal.status==='active'){
        card.append(el('p','shared-total',`${goal.minutes.toLocaleString()} / ${goal.target_minutes.toLocaleString()} min`));
        const progress=el('progress');progress.max=100;progress.value=Math.min(100,goal.progress_percent);progress.setAttribute('aria-label',goal.title+' progress');card.append(progress,el('p','muted',`${goal.progress_percent}% · You: ${goal.my_minutes} min · ${goal.partner.display_name}: ${goal.partner_minutes} min`));
      } else card.append(el('p','goal-target-note',`${goal.target_minutes.toLocaleString()} combined minutes`));
      const actions=el('div','inline-actions');
      if(goal.status==='pending'&&!goal.created_by_me){
        card.append(el('p','privacy-copy','Accepting shares each person’s total logged workout minutes for this week. Individual workout details stay private.'));
        actions.append(button('Accept & share totals',()=>confirmAction('Accept and share weekly totals?',`You and ${goal.partner.display_name} will see each other’s total logged minutes for ${weekText(goal.week_start)}. Either of you can archive the goal to stop sharing.`,'Accept & share',()=>respond(goal.id,'accept')),'primary',`goal-${goal.id}-accept`),button('Decline',()=>respond(goal.id,'decline'),'text-button'));
      }else if(goal.status==='pending')actions.append(el('span','muted','Waiting for your partner’s acceptance.'));
      if(['pending','active'].includes(goal.status))actions.append(button(goal.status==='pending'&&goal.created_by_me?'Cancel proposal':'Archive',()=>confirmAction('Archive this shared goal?','This stops sharing weekly progress for both members. Your private workouts remain unchanged.','Archive goal',()=>respond(goal.id,'archive')),'text-button',`goal-${goal.id}-archive`));
      card.append(actions);host.append(card);
    });
  }
  return {render};
}
