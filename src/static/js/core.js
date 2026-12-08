// Shared UI and request helpers. Verification codes and passwords are never persisted here.
export const $ = (selector, root=document) => root.querySelector(selector);
export const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
let csrf = $('meta[name="csrf-token"]').content;
export async function api(path, method='GET', payload) {
  let response;
  try {
    response = await fetch('/api'+path, {
      method, credentials:'same-origin',
      headers:payload===undefined?{}:{'Content-Type':'application/json','X-CSRF-Token':csrf},
      ...(payload===undefined?{}:{body:JSON.stringify(payload)})
    });
  } catch (_) { throw new Error('Could not reach the app. Check that it is running and try again.'); }
  if (response.status===204) return null;
  let result;
  try { result=await response.json(); } catch (_) { throw new Error('The server could not complete this request. Try again.'); }
  if (result.csrf_token) csrf=result.csrf_token;
  if (!response.ok) {
    const error=new Error(result.error?.message||'The request could not be completed.');
    error.fields=result.error?.fields||{};error.status=response.status;
    if(response.status===401&&!path.startsWith('/auth/')) document.dispatchEvent(new Event('session-expired'));
    throw error;
  }
  return result;
}
export function el(tag, className='', text) {
  const node=document.createElement(tag);if(className)node.className=className;
  if(text!==undefined)node.textContent=text;return node;
}
export function showError(node, message='') { node.textContent=message;node.hidden=!message; }
export function notify(message) { showError($('#notice'),message); }
export function clearErrors(form) {
  $$('.field-error',form).forEach(node=>node.textContent='');
  $$('[aria-invalid]',form).forEach(node=>node.removeAttribute('aria-invalid'));
  const banner=$('.error-banner',form);if(banner)showError(banner);
}
export function report(form,error) {
  clearErrors(form);const banner=$('.error-banner',form);if(banner)showError(banner,error.message);
  for(const [name,message] of Object.entries(error.fields||{})) {
    const label=$$('[data-error-for]',form).find(node=>node.dataset.errorFor===name);
    if(label)label.textContent=message;
    const input=form.elements.namedItem(name);
    if(input instanceof HTMLElement){input.setAttribute('aria-invalid','true');if(label){label.id=label.id||form.id+'-'+name+'-error';input.setAttribute('aria-describedby',label.id);}}
  }
  $('[aria-invalid="true"]',form)?.focus();
}
export function bindForm(id,callback) {
  const form=$('#'+id);
  form.addEventListener('submit',async event=>{
    event.preventDefault();const button=$('[type="submit"]',form);if(button.disabled)return;
    clearErrors(form);button.disabled=true;form.setAttribute('aria-busy','true');
    try { await callback(form); }
    catch(error){report(form,error);}
    finally {button.disabled=false;form.removeAttribute('aria-busy');}
  });
}
export function values(form) { return Object.fromEntries(new FormData(form)); }
export function showModal(id) {
  const dialog=$('#'+id);dialog._trigger=document.activeElement;dialog.showModal();
  const form=$('form',dialog);if(form)clearErrors(form);
}
export function closeModal(id) { $('#'+id).close(); }
$$('[data-close]').forEach(button=>button.addEventListener('click',()=>button.closest('dialog').close()));
$$('dialog').forEach(dialog=>dialog.addEventListener('close',()=>{
  if(dialog._trigger?.isConnected)dialog._trigger.focus();else $('#add-workout')?.focus();
}));
let confirmation=null;
export function confirmAction(title,description,label,callback) {
  $('#confirm-title').textContent=title;$('#confirm-description').textContent=description;
  $('#confirm-action').textContent=label;showError($('#confirm-error'));confirmation=callback;
  showModal('confirm-dialog');$('#confirm-cancel').focus();
}
$('#confirm-action').addEventListener('click',async()=>{
  const button=$('#confirm-action');if(button.disabled||!confirmation)return;button.disabled=true;
  try{await confirmation();closeModal('confirm-dialog');}
  catch(error){showError($('#confirm-error'),error.message);}
  finally{button.disabled=false;}
});
export const DAYS=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
export const ACTIVITIES=['Walking','Running','Strength','Yoga','Cycling','Swimming','Sports','Other'];
export const today=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;};
export function parseDate(text){const [y,m,d]=text.split('-').map(Number);return new Date(y,m-1,d,12);}
export function iso(value){return `${value.getFullYear()}-${String(value.getMonth()+1).padStart(2,'0')}-${String(value.getDate()).padStart(2,'0')}`;}
export function addDays(text,count){const d=parseDate(text);d.setDate(d.getDate()+count);return iso(d);}
export function weekStart(text){return addDays(text,-((parseDate(text).getDay()+6)%7));}
export function dateText(text,options={month:'short',day:'numeric',year:'numeric'}){return parseDate(text).toLocaleDateString('en-US',options);}
export function weekText(start){return `${dateText(start,{month:'short',day:'numeric'})} – ${dateText(addDays(start,6))}`;}
export function empty(host,title,description){host.replaceChildren();const node=el('div','empty-state');node.append(el('span','','↗'),el('h3','',title),el('p','',description));host.append(node);}
export function button(text,callback,className='secondary'){const node=el('button',className,text);node.type='button';node.addEventListener('click',async()=>{if(node.disabled)return;node.disabled=true;try{await callback();}catch(error){showError($('#page-error'),error.message);}finally{node.disabled=false;}});return node;}
export function initials(name){return name.trim().split(/\s+/).slice(0,2).map(part=>part[0]).join('').toUpperCase();}
export function option(select,value,text){const node=el('option','',text);node.value=value;select.append(node);}
