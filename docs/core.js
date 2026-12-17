/* Standalone model inference and integer-cent simulated transaction rules. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.CFA=factory()})(typeof window!=='undefined'?window:this,function(){
"use strict";
function number(x,min,max){if(x===''||x===null||!Number.isFinite(Number(x))||Number(x)<min||Number(x)>max)throw new Error('Input outside allowed range');return Number(x)}
function integer(x,min,max){let v=number(x,min,max);if(!Number.isInteger(v))throw new Error('Integer required');return v}
function features(c,model){let type=integer(c.type,1,2),age=number(c.age,0,120),photos=integer(c.photos,0,20),s=integer(c.ster,1,3),v=integer(c.vacc,1,3);let cat=type===2?1:0,a=Math.log1p(age)/Math.log(121),ph=photos/20;let z=[cat,a,ph,+(s===1),+(s===3),+(v===1),+(v===3)];if(model.selected==='M1')z.push(a*a,ph*ph,cat*a,cat*ph,a*ph);if(z.length!==model.coef.length)throw new Error('Model mismatch');return z}
function predict(c,model){let x=features(c,model),logit=x.reduce((s,v,i)=>s+v*model.coef[i],model.intercept);return 1/(1+Math.exp(-Math.max(-50,Math.min(50,logit))))}
function cents(s){return Math.round(number(s,0,100000)*100)}
function validateCase(c){if(!c.id||!c.name||c.name.length>48||!['Food','Daily care','Veterinary fund'].includes(c.purpose)||!Number.isSafeInteger(c.target)||!Number.isSafeInteger(c.secured)||c.target<200||c.target>10000000||c.secured<0||c.secured>c.target)throw new Error('Check case title, purpose and amounts');return c}
function eligible(c){return !!c.reviewed&&c.target-c.secured>=200}
function transact(state,caseId,id){if(!id)throw new Error('Transaction ID required');if(state.ledger.some(t=>t.id===id))throw new Error('Duplicate transaction blocked');const c=state.cases.find(c=>c.id===caseId);if(!c||!eligible(c))throw new Error('Case is unreviewed or lacks a $2 gap');let t={id,caseId,name:c.name,gross:500,support:200,remainder:300,mode:'SIMULATED',timestamp:new Date().toISOString()};let after={...state,cases:state.cases.map(p=>p.id===caseId?{...p,secured:p.secured+200}:p),ledger:[...state.ledger,t]};return {state:after,transaction:t}}
function economics(users,rate,ops){let u=integer(users,0,1000000),r=number(rate,0,100),c=number(ops,0,1000000),gross=u*r/100*5,support=gross*.4;return{gross,support,ops:c,net:gross-support-c,unit:u?c*1000/u:null}}
return{features,predict,cents,validateCase,eligible,transact,economics};
});
