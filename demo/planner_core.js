"use strict";
const CAT={"core":{"version":"1.0","deps":[],"conflicts":[]},"movement":{"version":"1.0","deps":["core"],"conflicts":[]},"hud":{"version":"1.0","deps":["core"],"conflicts":[]},"save":{"version":"1.0","deps":["core"],"conflicts":[]},"inventory":{"version":"1.0","deps":["core","hud","save"],"conflicts":[]},"qa":{"version":"1.0","deps":["core"],"conflicts":[]},"realtime_mode":{"version":"1.0","deps":["core","movement"],"conflicts":["turn_mode"]},"turn_mode":{"version":"1.0","deps":["core"],"conflicts":["realtime_mode"]},"fictional_autoplay":{"version":"1.0","deps":["core","hud","qa"],"conflicts":[]},"asset_preview":{"version":"1.0","deps":["core","qa"],"conflicts":[]},"race_game":{"version":"1.0","deps":["movement","hud","qa"],"conflicts":[]}};
const GENRES={"RPG":["movement","inventory","save","qa"],"IDLE_RPG":["inventory","save","fictional_autoplay","qa"],"RACING":["race_game","realtime_mode","save"],"TURN_BASED":["turn_mode","hud","save","qa"],"ASSET_ONLY":["asset_preview"]};
function preview(genre,addons){
 if(!Object.hasOwn(GENRES,genre)||!Array.isArray(addons)||new Set(addons).size!==addons.length||addons.some(x=>typeof x!=="string"||!Object.hasOwn(CAT,x)))throw Error("Invalid request");
 const order=[];function visit(x){if(order.includes(x))return;CAT[x].deps.forEach(visit);order.push(x);}
 [...GENRES[genre],...addons].forEach(visit);
 const pairs=new Set();for(const x of order)for(const y of CAT[x].conflicts)if(order.includes(y))pairs.add([x,y].sort().join("|"));
 return {order,conflicts:[...pairs].sort().map(x=>x.split("|")),dispatch_allowed:false};
}
if(typeof module!=="undefined")module.exports={preview};
