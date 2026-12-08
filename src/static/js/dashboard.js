import { $, dateText } from './core.js';

export function renderDashboard(summary) {
  $('#stat-minutes').textContent=summary.minutes.toLocaleString();$('#stat-count').textContent=summary.count;$('#stat-days').textContent=summary.active_days;
  $('#goal-percent').textContent=summary.progress_percent===null?'—':`${summary.progress_percent}%`;
  $('#goal-ring-label').textContent=summary.target_minutes===null?'No goal set':'of your goal';
  $('#goal-detail').textContent=summary.target_minutes===null?'Set a personal target for your week.':`${summary.minutes.toLocaleString()} of ${summary.target_minutes.toLocaleString()} minutes`;
  $('#goal-progress').value=Math.min(100,summary.progress_percent||0);$('#dashboard-goal').textContent=summary.target_minutes===null?'Set personal goal':'Edit personal goal';
  const host=$('#weekly-chart');host.replaceChildren();const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 560 205');svg.setAttribute('role','img');svg.setAttribute('aria-label',summary.days.map(day=>`${dateText(day.date,{weekday:'long'})}: ${day.minutes} minutes`).join('; '));
  const ceiling=Math.max(30,Math.ceil(Math.max(...summary.days.map(day=>day.minutes))/30)*30);
  function part(type,attributes,text){const node=document.createElementNS(ns,type);for(const [key,value] of Object.entries(attributes))node.setAttribute(key,value);if(text!==undefined)node.textContent=text;svg.append(node);}
  for(let i=0;i<=3;i++){const y=162-i*45;part('line',{x1:37,x2:551,y1:y,y2:y,class:'chart-grid'});part('text',{x:29,y:y+4,'text-anchor':'end',class:'chart-axis'},String(Math.round(ceiling*i/3)));}
  summary.days.forEach((day,index)=>{const x=57+index*71,height=day.minutes/ceiling*135;part('rect',{x,y:162-Math.max(2,height),width:31,height:Math.max(2,height),rx:5,class:'chart-bar'});part('text',{x:x+15.5,y:190,'text-anchor':'middle',class:'chart-axis'},dateText(day.date,{weekday:'short'}));});host.append(svg);
}
