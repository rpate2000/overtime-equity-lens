'use strict';
const $=id=>document.getElementById(id), keys=['period','team','shift','basis','policy'];
const groups=['Fixed schedule','Flexible schedule'], shifts=['Day','Evening','Overnight'];
const num=x=>x.toLocaleString('en-US',{maximumFractionDigits:2}), pct=x=>(x*100).toFixed(2)+'%', pp=x=>((x<0?'−':'+')+Math.abs(x*100).toFixed(2)+' pp');
const chosen=()=>Object.fromEntries(keys.map(k=>[k,$(k).value]));
function calculate(c){
 const times=c.period==='all'?['early','late']:[c.period], ts=c.team==='all'?[0,1,2,3,4]:[+c.team], ss=c.shift==='all'?[0,1,2]:[+c.shift], raw=groups.map(()=>[0,0]), scenario=[0,0], standard=[0,0], pairs=[];
 for(const j of ss){
   const group=groups.map((_,g)=>{let e=0,a=0;for(const time of times)for(const t of ts){const c=LENS.rows[time][t][g][j];e+=c[0];a+=c[1];}return {e,a};});
   const e=group.reduce((s,g)=>s+g.e,0), a=group.reduce((s,g)=>s+g.a,0), policy=Number(c.policy);
   for(const [i,g] of group.entries()){g.expected=g.a*(1-policy)+g.e*a/e*policy;g.rate=g.expected/g.e;raw[i][0]+=g.e;raw[i][1]+=g.a;scenario[i]+=g.expected;standard[i]+=g.rate*e;}
   pairs.push({shift:shifts[j],group});
 }
 const eligible=raw[0][0]+raw[1][0], total=raw[0][1]+raw[1][1], rawrates=raw.map(([e,a])=>a/e), rates=groups.map((_,i)=>c.basis==='raw'?scenario[i]/raw[i][0]:standard[i]/eligible);
 return {eligible,total,gap:rates[1]-rates[0],rawgap:rawrates[1]-rawrates[0],pairs,rates};
}
let last=null;
function render(key){
 const c=chosen(), result=calculate(c);
 const scope=['period','team','shift'].includes(key), label=key ? $(key)?.parentNode?.firstChild?.textContent?.trim() : '';
 const msg=key==='reset'?'Baseline restored · weeks 53–104, all teams/shifts; common shift mix and 50% equalization.':
 key?((scope?'Scope filter':key==='basis'?'Comparison basis':'Policy')+' · '+label+': '+$(key).selectedOptions[0].textContent+'. Compared with previous view.'):'Baseline · weeks 53–104, all teams/shifts; common shift mix and 50% equalization.';
 $('status').textContent=msg;
 const data=[['Eligible hours','eligible',num],['Observed award hours','total',num],['Observed raw gap','rawgap',pp],['Scenario gap','gap',pp]];
 $('values').replaceChildren(...data.map(([label,k,f])=>{const l=document.createElement('li');const b=document.createElement('strong');b.textContent=label;const v=f(result[k]),before=last&&f(last[k]);l.append(b,key&&last?(before===v?v+' · unchanged':before+' → '+v):v);return l;}));
 const h=58+result.pairs.length*59, x=r=>91+r*265;
 $('figure').innerHTML='<svg viewBox="0 0 390 '+h+'" role="img" aria-label="Paired award rates from zero to one hundred percent; exact results follow in the evidence table.">'+
 [0,.25,.5,.75,1].map(p=>'<path d="M'+x(p)+' 27V'+(h-14)+'" stroke="#c7bfde"/><text x="'+x(p)+'" y="20" fill="#493b71" text-anchor="middle" font-size="11">'+p*100+'%</text>').join('')+
 result.pairs.map(({shift,group},i)=>{const y=49+i*59,a=x(group[0].rate),b=x(group[1].rate);return '<text x="7" y="'+(y+4)+'" fill="#211a49" font-size="12">'+shift+'</text><g class="mark" data-shift="'+shift+'" data-fixed="'+group[0].rate.toFixed(10)+'" data-flexible="'+group[1].rate.toFixed(10)+'"><line x1="'+a+'" x2="'+b+'" y1="'+y+'" y2="'+y+'" stroke="#62607d" stroke-width="3"/><circle cx="'+a+'" cy="'+(y+3)+'" r="5" fill="#3d3b89"/><rect x="'+(b-5)+'" y="'+(y-8)+'" width="10" height="10" fill="#a75912"/><text x="'+a+'" y="'+(y+23)+'" text-anchor="middle" fill="#3d3b89" font-size="11">'+pct(group[0].rate)+'</text><text x="'+b+'" y="'+(y-13)+'" text-anchor="middle" fill="#8c4409" font-size="11">'+pct(group[1].rate)+'</text></g>';}).join('')+'</svg>';
 $('records').innerHTML=result.pairs.map(({shift,group})=>group.map((g,i)=>'<tr><th scope="row">'+shift+'</th><td>'+groups[i]+'</td><td>'+num(g.e)+'</td><td>'+num(g.a)+'</td><td>'+num(g.expected)+'</td><td>'+pct(g.rate)+'</td></tr>').join('')).join('');
 last=result;
}
for(const k of keys)$(k).addEventListener('change',()=>render(k));
$('controls').addEventListener('reset',()=>setTimeout(()=>render('reset'),0));
$('csv').onclick=()=>{const c=chosen(),s=calculate(c);
 const rows=['shift,schedule,eligible_hours,observed_award_hours,scenario_award_hours,scenario_rate,weeks,team,shift_filter,comparison_basis,equalization,overall_scenario_gap_pp'];
 for(const p of s.pairs)p.group.forEach((g,i)=>rows.push([p.shift,groups[i],g.e,g.a,g.expected.toFixed(10),g.rate.toFixed(10),c.period,c.team,c.shift,c.basis,c.policy,(s.gap*100).toFixed(10)].join(',')));
 const u=URL.createObjectURL(new Blob([rows.join('\n')+'\n'],{type:'text/csv'})),a=document.createElement('a');a.href=u;a.download='overtime-evidence.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),500);
};
render();
