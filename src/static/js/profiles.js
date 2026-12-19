import { $, $$, ACTIVITIES, DAYS, api, bindForm, button, el, empty, initials, notify, option, values } from './core.js';

export function setupProfiles(ctx) {
  let slotNumber=0, page=1, total=0, searchSequence=0;
  ACTIVITIES.forEach(activity=>{
    option($('#student-activity'),activity,activity);
    const label=el('label','interest-option');const input=el('input');input.type='checkbox';input.name='interests';input.value=activity;
    label.append(input,el('span','',activity));$('#profile-interests').append(label);
  });
  function addSlot(slot={day:0,start:'09:00',end:'10:00'}) {
    if($$('.availability-row').length>=14)return;
    const id=++slotNumber,row=el('div','availability-row');
    for(const [key,labelText,type] of [['day','Day','select'],['start','From','time'],['end','To','time']]){
      const wrap=el('div'),label=el('label','',labelText);const input=el(type==='select'?'select':'input');
      input.id=`availability-${id}-${key}`;input.dataset.slotField=key;label.htmlFor=input.id;
      if(type==='select')DAYS.forEach((day,index)=>option(input,index,day));else input.type='time';input.value=slot[key];
      wrap.append(label,input);row.append(wrap);
    }
    const remove=button('×',()=>{
      const next=row.nextElementSibling,previous=row.previousElementSibling;row.remove();
      (next?.querySelector('select')||previous?.querySelector('select')||$('#add-availability')).focus();
    },'icon-button');remove.setAttribute('aria-label','Remove availability slot');row.append(remove);$('#availability-list').append(row);
  }
  $('#add-availability').addEventListener('click',()=>{addSlot();$('#availability-list .availability-row:last-child select')?.focus();});
  bindForm('profile-form',async form=>{
    const input=values(form),data=new FormData(form);
    const slots=$$('.availability-row',form).map(row=>({day:Number($('[data-slot-field="day"]',row).value),start:$('[data-slot-field="start"]',row).value,end:$('[data-slot-field="end"]',row).value}));
    await api('/profile','PUT',{display_name:input.display_name,program:input.program,bio:input.bio,fitness_goals:input.fitness_goals,experience:input.experience,interests:data.getAll('interests'),availability:slots,discoverable:$('#profile-discoverable').checked});
    notify('Profile saved. You control how you show up.');await ctx.refresh();
  });
  function renderOwn() {
    const profile=ctx.store.profile;if(!profile)return;
    const form=$('#profile-form');for(const key of ['display_name','program','bio','fitness_goals','experience'])form.elements.namedItem(key).value=profile[key];
    $$('input[name="interests"]',form).forEach(input=>input.checked=profile.interests.includes(input.value));
    $('#profile-discoverable').checked=profile.discoverable;
    $('#availability-list').replaceChildren();profile.availability.forEach(slot=>addSlot(slot));
    $('#profile-email').textContent=`${profile.email} · Your email is visible only to you.`;
    $('#profile-verified').textContent=ctx.session.mail_mode==='preview'?'Verified in demo':'School email verified';
    $('#sidebar-name').textContent=profile.display_name;$('#user-avatar').textContent=initials(profile.display_name);
  }
  function card(student) {
    const article=el('article','card student-card');
    const heading=el('div','student-card-heading');heading.append(el('span','student-avatar',initials(student.display_name)));
    const introduction=el('div');introduction.append(el('h2','',student.display_name),el('p','muted',student.program||'Cal State LA student'));heading.append(introduction);article.append(heading);
    if(student.bio)article.append(el('p','student-bio',student.bio));
    const chips=el('div','chips');student.interests.forEach(activity=>chips.append(el('span','chip',activity)));chips.append(el('span','chip subtle',student.experience));article.append(chips);
    if(student.fitness_goals){article.append(el('p','tiny-heading','WORKING TOWARD'),el('p','student-goal',student.fitness_goals));}
    const availability=el('details','student-availability');availability.append(el('summary','',`${student.availability.length} available time slot${student.availability.length===1?'':'s'} · Pacific`));
    const list=el('ul');student.availability.forEach(slot=>list.append(el('li','',`${DAYS[slot.day]} · ${slot.start}–${slot.end}`)));availability.append(list);article.append(availability);
    const relation=student.relationship.status;
    if(relation==='none')article.append(button('Invite to partner ↗',()=>ctx.openInvite(student),'primary full-width',`student-${student.id}-invite`));
    else if(relation==='incoming')article.append(button('Review incoming invitation',()=>{location.hash='invitations';},'secondary full-width'));
    else article.append(el('p','relationship-status',relation==='partner'?'✓ You’re workout partners':'↗ Invitation pending'));
    return article;
  }
  async function search(reset=false) {
    const sequence=++searchSequence,epoch=ctx.epoch;
    if(reset)page=1;const form=$('#student-search'),params=new URLSearchParams(new FormData(form));params.set('page',page);
    const result=await api('/students?'+params);if(sequence!==searchSequence||epoch!==ctx.epoch||!ctx.session.user?.verified)return;total=result.total;
    const host=$('#student-results');host.replaceChildren();result.students.forEach(student=>host.append(card(student)));
    if(!result.students.length)empty(host,'Your next partner is out there.','No opted-in profiles match yet. Try another name, activity, or day.');
    $('#student-results-count').textContent=`${total} matching student${total===1?'':'s'} · Email addresses and workout logs stay private.`;
    $('#students-prev').disabled=page===1;$('#students-next').disabled=page*result.page_size>=total;$('#students-page').textContent=`Page ${page}`;
  }
  $('#student-search').addEventListener('submit',event=>{event.preventDefault();ctx.run(()=>search(true));});
  $('#students-prev').addEventListener('click',()=>{if(page>1){page--;ctx.run(()=>search());}});
  $('#students-next').addEventListener('click',()=>{if(page*24<total){page++;ctx.run(()=>search());}});
  return {renderOwn,search};
}
