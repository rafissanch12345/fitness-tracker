// The application shell coordinates independently scoped feature modules.
import { $, $$, addDays, api, captureFocus, restoreFocus, notify, showError, today, weekStart, weekText } from './core.js';
import { setupAuth } from './auth.js';
import { setupProfiles } from './profiles.js';
import { setupPartners } from './partners.js';
import { setupWorkouts } from './workouts.js';
import { setupGoals } from './goals.js';
import { renderDashboard } from './dashboard.js';

const emptyStore=()=>({profile:null,partners:[],requests:[],routines:[],workouts:[],summary:null,shared:[]});
const ctx={session:{user:null},epoch:0,week:weekStart(today()),store:emptyStore(),view:'dashboard'};
let refreshSequence=0;
ctx.run=async callback=>{showError($('#page-error'));try{await callback();}catch(error){showError($('#page-error'),error.message);}};
const profileFeature=setupProfiles(ctx),partnerFeature=setupPartners(ctx),workoutFeature=setupWorkouts(ctx),goalFeature=setupGoals(ctx);
const titles={dashboard:['Your week in motion.','Small efforts. Good company. A rhythm of your own.','Overview'],discover:['Find your workout people.','A shared interest. A time that works. Start with a hello.','Find partners'],invitations:['Good company starts here.','Accept a connection, or make the first move.','Invitations'],workouts:['Make showing up a habit.','Your routines, your log, and a little progress every week.','My workouts'],goals:['A little stronger, together.','Choose a shared target. Agree on it. Show up for each other.','Shared goals'],profile:['Let’s find your rhythm.','Tell your campus a little about yourself. You choose what to share.','My profile']};
function switchView(){
  const hash=location.hash.slice(1);ctx.view=Object.hasOwn(titles,hash)?hash:'dashboard';
  $$('[data-page]').forEach(view=>view.hidden=view.dataset.page!==ctx.view);
  $$('[data-view]').forEach(link=>{if(link.dataset.view===ctx.view)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
  const [title,subtitle,label]=titles[ctx.view];$('#page-title').textContent=title;$('#page-subtitle').textContent=subtitle;$('#breadcrumb').textContent='Your campus / '+label;
  $('#week-toolbar').hidden=!['dashboard','goals'].includes(ctx.view);$('#add-workout').hidden=!['dashboard','workouts'].includes(ctx.view);
  showError($('#page-error'));
  if(ctx.session.user?.verified&&ctx.view==='discover')ctx.run(()=>profileFeature.search());
}
function clearPrivateContent(){
  for(const selector of ['#recent-workouts','#history-workouts','#routines-list','#shared-goals-list','#incoming-requests','#outgoing-requests','#partner-list','#student-results','#availability-list'])$(selector).replaceChildren();
  for(const selector of ['#stat-minutes','#stat-count','#stat-days','#goal-percent'])$(selector).textContent='—';
  $('#weekly-chart').replaceChildren();$('#goal-detail').textContent='';$('#sidebar-name').textContent='';$('#profile-email').textContent='';$('#user-avatar').textContent='';$('#profile-form').reset();$('#notice').hidden=true;
  $$('dialog').forEach(dialog=>{if(dialog.open)dialog.close();dialog.querySelector('form')?.reset();});
  $('#goal-ring-label').textContent='';$('#goal-progress').value=0;$('#student-results-count').textContent='';$('#invite-count').textContent='';$('#community-heading').textContent='';$('#community-detail').textContent='';
}
ctx.refresh=async()=>{
  if(!ctx.session.user?.verified)return;
  const sequence=++refreshSequence,epoch=ctx.epoch,focus=captureFocus();
  const [profile,partners,requests,routines,workouts,summary,shared]=await Promise.all([
    api('/profile'),api('/partners'),api('/partner-requests'),api('/routines'),api('/workouts'),api('/summary?week='+ctx.week),api('/shared-goals')
  ]);
  if(sequence!==refreshSequence||epoch!==ctx.epoch)return;
  ctx.store={profile:profile.profile,partners:partners.partners,requests:requests.requests,routines:routines.routines,workouts:workouts.workouts,summary,shared:shared.goals};
  renderDashboard(summary);profileFeature.renderOwn();partnerFeature.render();goalFeature.render();await workoutFeature.render();
  if(ctx.view==='discover')await profileFeature.search();
  if(!document.activeElement?.getClientRects().length||document.activeElement===document.body)restoreFocus(focus);
};
function setWeek(value){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||value<'1900-01-01'||value>'9998-12-31')return;
  ctx.week=weekStart(value);$('#week-date').value=value;$('#week-label').textContent=weekText(ctx.week);ctx.run(ctx.refresh);
}
const authFeature=setupAuth(async(session,newAccount=false)=>{
  ctx.epoch++;ctx.session=session;ctx.store=emptyStore();clearPrivateContent();authFeature.render(session);
  $('#mode-badge').textContent=session.mail_mode==='preview'?'● Local demo':'● School community';
  $('#school-status').textContent=session.mail_mode==='preview'?'Email verified in local demo':'School email verified';
  if(session.user?.verified){
    if(newAccount)location.hash='profile';switchView();$('#week-date').value=today();ctx.week=weekStart(today());$('#week-label').textContent=weekText(ctx.week);
    await ctx.run(ctx.refresh);if(newAccount)notify('Welcome! Add your goals and availability. Turn on discovery when you’re ready.');
  }
});
$('#previous-week').addEventListener('click',()=>setWeek(addDays(ctx.week,-7)));$('#next-week').addEventListener('click',()=>setWeek(addDays(ctx.week,7)));$('#this-week').addEventListener('click',()=>setWeek(today()));$('#week-date').addEventListener('change',event=>setWeek(event.target.value));
// The skip link must focus the current screen without changing the route.
$('.skip').addEventListener('click',event=>{
  event.preventDefault();$(ctx.session.user?.verified?'#main':'#auth-main').focus();
});
window.addEventListener('hashchange',()=>{switchView();if(ctx.session.user?.verified)$('#main').focus();});
let restoring=false;
document.addEventListener('session-expired',()=>{if(restoring)return;restoring=true;bootstrap().finally(()=>restoring=false);});
async function bootstrap(){
  try{
    const session=await api('/auth/session');
    ctx.epoch++;ctx.session=session;ctx.store=emptyStore();clearPrivateContent();authFeature.render(session);
    $('#mode-badge').textContent=session.mail_mode==='preview'?'● Local demo':'● School community';$('#school-status').textContent=session.mail_mode==='preview'?'Email verified in local demo':'School email verified';
    switchView();$('#week-date').value=today();ctx.week=weekStart(today());$('#week-label').textContent=weekText(ctx.week);
    if(session.user?.verified)await ctx.refresh();
  }catch(error){$('#loading-screen').textContent=error.message+' Refresh this page to try again.';$('#loading-screen').hidden=false;}
}
bootstrap();
