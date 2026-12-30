process.env.PG='db.html';const L=[{},{one:'jump',t:.42},{a:'droop',t:1.3},{a:'sleep',t:1.6}].map(q=>({...q,yaw:.15}));
require('./run.js')(async(p,W)=>{W('eyes.png',await p.evaluate(([r,S])=>go(r,S),[[['dot',L]],520]));W('eyes-s.png',await p.evaluate(([r,S])=>go(r,S),[[['dot',L]],150]))})
