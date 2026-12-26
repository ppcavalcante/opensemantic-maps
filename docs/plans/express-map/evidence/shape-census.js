const ts=require(require('path').join(__dirname, '../../../../tools/oracle/javascript/node_modules/typescript'));
const fs=require('fs'),path=require('path');
const root=process.argv[2]; const skip=new Set(['node_modules','dist','build','test','tests','__tests__','enterprise','e2e','spec','fixtures','__mocks__','cypress']);
const REQ=new Set('body query params headers cookies url path ip ips get header method hostname protocol originalUrl baseUrl signedCookies host secure subdomains xhr accepts is on socket rawHeaders param'.split(' '));
const RES=new Set('send json status redirect sendFile render set setHeader end cookie download header type write attachment sendStatus locals clearCookie jsonp writeHead format location append vary getHeader headersSent statusCode links'.split(' '));
const ROUTE=new Set('get post put patch delete del all use head options param'.split(' '));
const C={}; const inc=(k)=>C[k]=(C[k]||0)+1; let files=0;
function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){ if(e.name.startsWith('.')||skip.has(e.name))continue; const p=path.join(d,e.name);
 if(e.isDirectory())walk(p); else if(/\.(ts|js|mjs|cjs|tsx)$/.test(e.name)&&!/\.d\.ts$/.test(e.name)&&!/\.(test|spec)\./.test(e.name)) one(p);}}
function paramOf(id){ // nearest enclosing function whose params bind name
 let n=id.parent; const name=id.text;
 while(n){ if(ts.isFunctionLike(n)&&n.parameters){ for(const p of n.parameters){ if(ts.isIdentifier(p.name)&&p.name.text===name) return [n,p]; } }
  n=n.parent;} return null;}
function one(f){ const src=fs.readFileSync(f,'utf8'); if(!/\b(req|res)\b/.test(src))return; files++;
 const sf=ts.createSourceFile(f,src,ts.ScriptTarget.Latest,true, f.endsWith('.ts')?ts.ScriptKind.TS:(f.endsWith('.tsx')?ts.ScriptKind.TSX:ts.ScriptKind.JS));
 const visit=(n)=>{
  if(ts.isPropertyAccessExpression(n)){
   const m=n.name.text; let e=n.expression; let kind=null, v=null;
   if(ts.isIdentifier(e)&&(e.text==='req'||e.text==='res')){v=e.text;}
   else if(ts.isCallExpression(e)&&ts.isPropertyAccessExpression(e.expression)&&ts.isIdentifier(e.expression.expression)&&e.expression.expression.text==='res'&&RES.has(m)){ inc('res-chain'); }
   if(v&&((v==='req'&&REQ.has(m))||(v==='res'&&RES.has(m)))){
    const r=paramOf(e);
    if(!r) kind='noparam';
    else{ const [fn,p]=r; const call=fn.parent;
     const inline= call&&ts.isCallExpression(call)&&call.arguments.includes(fn)&&ts.isPropertyAccessExpression(call.expression)&&ROUTE.has(call.expression.name.text);
     const wrapped= call&&ts.isCallExpression(call)&&call.arguments.includes(fn)&&!inline;
     const ty=p.type?(ts.isTypeReferenceNode(p.type)?p.type.typeName.getText(sf):'other'):null;
     kind=(inline?'inline-route':wrapped?('call:'+call.expression.getText(sf).slice(0,40).replace(/\s+/g,' ')):'standalone')+'|'+(ty===null?'untyped':ty);
    }
    inc(v+' '+kind); inc('TOTAL');
   }
  }
  ts.forEachChild(n,visit);}; visit(sf);}
walk(root); console.log('files',files); for(const [k,n] of Object.entries(C).sort((a,b)=>b[1]-a[1])) console.log(n,k);
