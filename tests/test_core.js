const fs=require('fs'),vm=require('vm'),assert=require('assert'),C=require('../demo/core.js');
let ctx={window:{}};vm.runInNewContext(fs.readFileSync(__dirname+'/../demo/model.js','utf8'),ctx);const model=ctx.window.CFA_MODEL;
let total=0;function test(name,fn){fn();total++;console.log('PASS '+name)}
const base={id:'c',name:'Synthetic',type:1,age:24,photos:3,ster:1,vacc:3,purpose:'Food',target:1200,secured:200,reviewed:true};
test('valid probabilities on 120 varied fresh inputs',()=>{for(let i=0;i<120;i++){const p=C.predict({...base,type:i%2+1,age:i,photos:i%21,ster:i%3+1,vacc:(i+1)%3+1},model);assert(p>=0&&p<=1)}});
test('bad predictions rejected',()=>{for(const field of ['type','age','photos','ster','vacc'])for(const value of [-1,9999,NaN,''])assert.throws(()=>C.predict({...base,[field]:value},model))});
test('bad budgets rejected',()=>{assert.throws(()=>C.validateCase({...base,secured:2000}));assert.throws(()=>C.validateCase({...base,target:-1}));assert.throws(()=>C.validateCase({...base,target:201.5}))});
test('money conservation and duplicate prevention in 100 scenarios',()=>{for(let i=0;i<100;i++){let state={cases:[{...base,target:200+200*(i+1)}],ledger:[]};let r=C.transact(state,'c','T'+i);assert.equal(r.transaction.gross,r.transaction.support+r.transaction.remainder);assert.equal(r.state.cases[0].secured,state.cases[0].secured+200);assert.equal(state.ledger.length,0);assert.throws(()=>C.transact(r.state,'c','T'+i));assert.equal(r.state.ledger.length,1)}});
test('unreviewed and insufficient cases blocked',()=>{for(const c of [{...base,reviewed:false},{...base,target:399}])assert.throws(()=>C.transact({cases:[c],ledger:[]},'c','token'))});
test('invalid ID blocked',()=>assert.throws(()=>C.transact({cases:[base],ledger:[]},'missing','T')));
test('economics preserves scenario',()=>{let a=C.economics(1000,5,20);assert.equal(a.gross,250);assert.equal(a.support,100);assert.equal(a.net,130);assert.equal(a.unit,20);assert.equal(C.economics(0,0,10).unit,null)});
console.log('PASS '+total+' named tests (multiple data points in each)');
