import { $, api, bindForm, clearErrors, closeModal, report, showError, values } from './core.js';

export function setupAuth(onSession) {
  let previousState=null;
  function choose(register) {
    $('#login-form').hidden=register;$('#register-form').hidden=!register;
    $('#login-tab').setAttribute('aria-pressed',String(!register));$('#register-tab').setAttribute('aria-pressed',String(register));
    $('#auth-title').textContent=register?'Find your campus rhythm.':'Welcome back.';
  }
  $('#login-tab').addEventListener('click',()=>choose(false));$('#register-tab').addEventListener('click',()=>choose(true));
  for(const action of ['login','register'])bindForm(action+'-form',async form=>{
    const result=await api('/auth/'+action,'POST',values(form));form.reset();await onSession(result);
  });
  bindForm('verify-form',async form=>{const result=await api('/auth/verify','POST',values(form));form.reset();await onSession(result,true);});
  $('#resend-code').addEventListener('click',async()=>{
    const button=$('#resend-code');button.disabled=true;
    try{const result=await api('/auth/resend','POST',{});await onSession(result);}
    catch(error){report($('#verify-form'),error);}finally{button.disabled=false;}
  });
  async function logout(){const result=await api('/auth/logout','POST',{});await onSession(result);}
  for(const id of ['logout','verification-signout'])$('#'+id).addEventListener('click',()=>logout().catch(error=>showError($('#page-error'),error.message)));
  return {render(session){
    const verified=Boolean(session.user?.verified);
    $('#loading-screen').hidden=true;$('#auth-shell').hidden=verified;$('#student-shell').hidden=!verified;
    $('#auth-forms').hidden=Boolean(session.user)&&!verified;$('#verification-card').hidden=!session.user||verified;
    $('#auth-demo-note').hidden=session.mail_mode!=='preview';
    if(session.user&&!verified){
      $('#verification-email').textContent=session.user.email;
      $('#demo-inbox-help').hidden=session.mail_mode!=='preview';
      $('#demo-inbox-command').textContent=`python -m flask --app src.app mail-preview --email ${session.user.email}`;
      const message=session.delivery==='unavailable'?'Delivery is unavailable. Try Resend code in a moment.':session.mail_mode==='preview'?'Local demo: no email was sent. Read the code from the private local demo inbox.':'Check your school inbox. If you need another code, choose Resend code.';
      showError($('#delivery-note'),message);
    }
    const state=verified?'verified':session.user?'pending':'anonymous';
    if(previousState!==null&&previousState!==state)$(verified?'#main':session.user?'#verification-code':$('#login-form').hidden?'#register-name':'#login-email').focus();
    previousState=state;
    if(!session.user){$('#login-form').reset();$('#register-form').reset();clearErrors($('#login-form'));clearErrors($('#register-form'));}
  }};
}
