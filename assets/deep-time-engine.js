/* Shared DEEP TIME calculation core. Scenario arithmetic only; never evidence of historical operation. */
(function(root){
  "use strict";
  const finite=n=>Number.isFinite(Number(n))?Number(n):0;
  function total(values){return Object.values(values||{}).reduce((s,v)=>s+finite(v),0);}
  function scaleBalance(process, productKg){
    const scale=Math.max(0,finite(productKg));
    const inputs=Object.fromEntries(Object.entries(process.inputs_kg_per_kg_product||{}).map(([k,v])=>[k,finite(v)*scale]));
    const outputs=Object.fromEntries(Object.entries(process.outputs_kg_per_kg_product||{}).map(([k,v])=>[k,finite(v)*scale]));
    const inputKg=total(inputs),outputKg=total(outputs);
    return {inputs,outputs,inputKg,outputKg,differenceKg:inputKg-outputKg,balanced:Math.abs(inputKg-outputKg)<=Math.max(.003*scale,.001)};
  }
  function tonneKilometres(massKg,distanceKm){return Math.max(0,finite(massKg))/1000*Math.max(0,finite(distanceKm));}
  function minimumTrips(massKg,payloadKg){const p=finite(payloadKg);return p>0?Math.ceil(Math.max(0,finite(massKg))/p):null;}
  function evidenceClass(value){return ["documented-observation","established-science","attributed-proposal","modelled-scenario","unresolved"].includes(value)?value:"unclassified";}
  root.DeepTimeEngine=Object.freeze({total,scaleBalance,tonneKilometres,minimumTrips,evidenceClass,version:"1.0.0"});
})(typeof window!=="undefined"?window:this);
