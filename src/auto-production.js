const json=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}});
const templates=[
['revival','The Revival','Same sneakers. New chapter.','Before and after'],
['craft','Built for the Craft','Your craft deserves to be discovered.','Restorer recruitment'],
['culture','The Rotation','Every pair has a story.','Sneaker culture'],
['marketplace','Meet KIX','A new way to find sneaker restorers.','Company advertisement'],
['care','Know Your KIX','Give your rotation the care it deserves.','Educational'],
['community','For the Culture','Built for people who love sneakers.','Community engagement'],
['waitlist','Before the Drop','Get in before the drop.','Waitlist growth'],
['spotlight','Inside KIX','Discover the upcoming restoration marketplace.','App feature spotlight'],
['studio','The Details','The details make the difference.','Craftsmanship spotlight'],
['perspective','Second Life','Your favorite pair deserves a second life.','Company advertisement']];
export async function autoRoute(request,env,u){
const db=env.DB, path=u.pathname.split('/').pop(), day=new Date().toISOString().slice(0,10),now=new Date().toISOString();
try{
if(path==='jobs'&&request.method==='GET'){const r=await db.prepare('SELECT j.*,m.name AS source_name, a.views,a.saves,a.shares,a.clicks FROM auto_jobs j JOIN creative_memory m ON m.id=j.source_id LEFT JOIN auto_metrics a ON a.job_id=j.id ORDER BY j.created DESC,j.id LIMIT 300').all();return json({items:r.results,templates,cap:10,extraSpend:0})}
if(request.method!=='POST')return json({error:'Method not allowed'},405);
if(path==='batch'){
const rows=(await db.prepare("SELECT m.id,m.name,m.category FROM creative_memory m JOIN creative_storage s ON m.id=s.id WHERE s.state='stored' AND m.role='style' AND s.mime IN ('image/png','image/jpeg','image/webp') ORDER BY m.id").all()).results;
const used=new Set((await db.prepare('SELECT source_id,template FROM auto_jobs').all()).results.map(r=>r.source_id+':'+r.template));
const scores=(await db.prepare('SELECT j.template, SUM(a.saves+a.shares+a.clicks) AS engagement,SUM(a.views) AS views FROM auto_jobs j JOIN auto_metrics a ON a.job_id=j.id GROUP BY j.template').all()).results;
const score=t=>{const s=scores.find(x=>x.template===t[0]);return s&&s.views>=100?s.engagement/s.views:0};
const order=[...templates].sort((a,b)=>score(b)-score(a));const pending=[];
for(let round=0;round<3;round++)for(const t of order){const matches=rows.filter(r=>(r.category===t[3]||(['marketplace','perspective','culture','waitlist'].includes(t[0])&&r.category==='Unclassified'))&&!used.has(r.id+':'+t[0]));const row=matches[0];if(!row)continue;used.add(row.id+':'+t[0]);pending.push(db.prepare('INSERT OR IGNORE INTO auto_jobs(id,source_id,template,title,hook,created) VALUES(?,?,?,?,?,?)').bind(crypto.randomUUID(),row.id,t[0],t[1],t[2],now))}
const result=pending.length?await db.batch(pending):[];return json({queued:result.reduce((n,r)=>n+(r.meta.changes||0),0),requested:30,reason:'Only category-matched stored assets; no invented app captures.'})}
if(path==='claim'){
const lease=crypto.randomUUID();const job=await db.prepare("UPDATE auto_jobs SET state='rendering',lease=? WHERE id=(SELECT id FROM auto_jobs WHERE state='queued' ORDER BY created,id LIMIT 1) AND (SELECT COUNT(*) FROM auto_jobs WHERE lease LIKE ?)<10 RETURNING *").bind(day+':'+lease,day+':%').first();return json({job})}
const body=await request.json();if(!/^[-a-f0-9]{36}$/.test(body.id||''))return json({error:'Invalid job'},400);
if(path==='finish'){const job=await db.prepare("SELECT * FROM auto_jobs WHERE id=? AND state='rendering' AND lease=?").bind(body.id,body.lease||'').first();if(!job)return json({error:'Invalid lease'},409);
if(body.error){await db.prepare("UPDATE auto_jobs SET state='failed',error=? WHERE id=? AND lease=?").bind(String(body.error).slice(0,500),body.id,job.lease).run();return json({saved:true})}
const asset=await db.prepare("SELECT id FROM production_assets WHERE id=? AND mime='video/mp4' AND bytes>10000").bind(body.outputId||'').first();if(!asset)return json({error:'Missing MP4 output'},400);
await db.prepare("UPDATE auto_jobs SET state='review',output_id=?,error=NULL WHERE id=? AND lease=?").bind(asset.id,body.id,job.lease).run();return json({saved:true})}
if(path==='review'){if(!['approved','rejected'].includes(body.state)||body.state==='approved'&&body.confirm!==true)return json({error:'Review required'},400);const r=await db.prepare("UPDATE auto_jobs SET state=? WHERE id=? AND state='review'").bind(body.state,body.id).run();return json({saved:!!r.meta.changes})}
if(path==='metrics'){const v=['views','saves','shares','clicks'].map(k=>Math.max(0,Math.min(1000000000,Math.floor(Number(body[k])||0))));await db.prepare('INSERT INTO auto_metrics(job_id,views,saves,shares,clicks,updated) VALUES(?,?,?,?,?,?) ON CONFLICT(job_id) DO UPDATE SET views=excluded.views,saves=excluded.saves,shares=excluded.shares,clicks=excluded.clicks,updated=excluded.updated').bind(body.id,...v,now).run();return json({saved:true})}
return json({error:'Unknown route'},404)
}catch(e){return json({error:'Production request failed'},503)}
}