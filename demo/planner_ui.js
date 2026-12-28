"use strict";
const g=document.getElementById("genre"),a=document.getElementById("addon"),o=document.getElementById("plan-output");
document.getElementById("plan-button").addEventListener("click",()=>{
 try{const r=preview(g.value,a.value?[a.value]:[]);o.textContent=(r.conflicts.length?"HOLD - conflict / 충돌":"PLAN PREVIEW - approval required / 승인 전")+
 "\n"+r.order.join(" → ")+"\n"+(r.conflicts.length?r.conflicts.map(x=>x.join(" vs ")).join("; "):"No declared conflict")+
 "\nNo engine execution, installs, model call, or project write.";
 }catch(e){o.textContent="HOLD - invalid request";}
});
