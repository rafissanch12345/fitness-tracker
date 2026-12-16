import { $, api, bindForm, button, closeModal, confirmAction, el, empty, initials, notify, showModal, values } from './core.js';

export function setupPartners(ctx) {
  let recipient=null;
  ctx.openInvite=student=>{recipient=student;$('#invite-form').reset();$('#invite-recipient').textContent=`To ${student.display_name}`;showModal('invite-dialog');};
  bindForm('invite-form',async form=>{await api('/partner-requests','POST',{recipient_id:recipient.id,message:values(form).message});closeModal('invite-dialog');notify('Invitation sent. You can follow it in Invitations.');await ctx.refresh();});
  async function respond(id,action){await api(`/partner-requests/${id}/respond`,'POST',{action});notify(action==='accept'?'You’re now workout partners.':'Invitation declined.');await ctx.refresh();}
  function requestCard(request) {
    const card=el('div','request-card');card.append(el('span','student-avatar small',initials(request.student.display_name)));
    const main=el('div','request-main');main.append(el('strong','',request.student.display_name));
    if(request.message)main.append(el('p','',request.message));
    const details=el('details','student-availability');details.append(el('summary','','View student profile'));
    details.append(el('p','',request.student.program||'Cal State LA student'),el('p','',request.student.bio),el('p','',request.student.fitness_goals),el('p','',request.student.interests.join(' · ')));
    request.student.availability.forEach(slot=>details.append(el('p','',`${['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][slot.day]} · ${slot.start}–${slot.end} Pacific`)));main.append(details);
    const actions=el('div','inline-actions');
    if(request.status==='pending'&&request.direction==='incoming'){
      actions.append(button('Accept',()=>respond(request.id,'accept'),'primary'),button('Decline',()=>respond(request.id,'decline'),'secondary'));
    }else if(request.status==='pending')actions.append(el('span','status-pill','Pending'),button('Cancel',()=>confirmAction('Cancel this invitation?',`Your invitation to ${request.student.display_name} will be canceled.`,'Cancel invitation',async()=>{await api(`/partner-requests/${request.id}`,'DELETE',{});await ctx.refresh();}),'text-button',`request-${request.id}-cancel`));
    else actions.append(el('span','status-pill',request.status[0].toUpperCase()+request.status.slice(1)));
    main.append(actions);card.append(main);return card;
  }
  function render() {
    const requests=ctx.store.requests;
    const incoming=requests.filter(item=>item.direction==='incoming'&&item.status==='pending');
    const outgoing=requests.filter(item=>item.direction==='outgoing'&&item.status!=='accepted').slice(0,20);
    for(const [selector,list,title,description] of [['#incoming-requests',incoming,'Nothing waiting on you.','New partner invitations will appear here.'],['#outgoing-requests',outgoing,'Start with a hello.','Find a student and send your first partner invitation.']]){
      const host=$(selector);host.replaceChildren();if(!list.length)empty(host,title,description);else list.forEach(item=>host.append(requestCard(item)));
    }
    $('#invite-count').textContent=incoming.length;$('#invite-count').hidden=!incoming.length;
    const host=$('#partner-list');host.replaceChildren();
    if(!ctx.store.partners.length)empty(host,'Good company starts with a connection.','Accepted partner invitations will appear here.');
    ctx.store.partners.forEach(partner=>{
      const row=el('div','workout-row');row.append(el('span','student-avatar small',initials(partner.display_name)));
      const main=el('div','workout-main');main.append(el('strong','',partner.display_name),el('p','workout-meta',partner.program||'Workout partner'));row.append(main);
      row.append(button('Set a shared goal',()=>ctx.openSharedGoal(partner.id),'secondary',`partner-${partner.id}-goal`));
      row.append(button('End partnership',()=>confirmAction('End this partnership?',`Your connection with ${partner.display_name} will end. Pending and active shared goals will be archived, stopping progress sharing.`,'End partnership',async()=>{await api(`/partners/${partner.id}`,'DELETE',{});notify('Partnership ended. Shared-goal progress is no longer shared.');await ctx.refresh();}),'text-button',`partner-${partner.id}-end`));host.append(row);
    });
    $('#community-heading').textContent=ctx.store.partners.length?`${ctx.store.partners.length} partner${ctx.store.partners.length===1?'':'s'} in your corner.`:'Find your workout people.';
    $('#community-detail').textContent=ctx.store.partners.length?'Create a shared goal or find another student who fits your rhythm.':'Complete your profile, choose your availability, and discover students with similar interests.';
  }
  return {render};
}
