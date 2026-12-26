// skills/korean-patch/scripts/check.py의 줄글 검사를 화면에서 돌린다. 규칙은 build.py가 check.py에서 그대로 꺼내 온다.
// 글은 이 화면 안에서만 읽는다. 어디에도 보내지 않는다. tests/test_page_check.py가 파이썬과 답이 같은지 견준다.
function koreanCheck(R){
var STYLE=R.STYLE.map(function(x){return [x[0],new RegExp(x[1],'gm')]}),g=function(k){return new RegExp(R[k],'g')},
HER=new RegExp(R.HER),OWN=new RegExp(R.OWN),PLACED=g('PLACED'),BESIDE=g('BESIDE'),COPULA=g('COPULA'),RAISED=g('RAISED'),
HAN=/[가-힣]/,LAST=/[^가-힣ㄱ-ㅎㅏ-ㅣA-Za-z0-9_]+$/;
function all(rx,s){rx.lastIndex=0;var m,o=[];while((m=rx.exec(s))){o.push(m);if(!m[0])rx.lastIndex++}return o}
function raised(s){
 s=s.replace(/[가-힣]+(님|분|손님), /g,'').replace(/[가-힣]*(님|분|손님) ?(댁|의) /g,'');
 var o=all(COPULA,s).map(function(m){return [m[0],m[0]]});
 if(/께서|께선/.test(s))return o;
 all(PLACED,s).forEach(function(m){var before=s.slice(0,m.index+m[0].length);if(!all(/([가-힣]+)(?:은|는|이|가|도)(?= )/g,before).some(function(w){return HER.test(w[1])}))o.push([m[0],m[0]])});
 all(BESIDE,s).forEach(function(m){if(!HER.test(m[1]))o.push([m[0],m[0]])});
 all(RAISED,s).forEach(function(m){
  var near=s.slice(0,m.index).split(/[,.?!]|(?:고|(?<!에)서|면|데|니) /).pop().trim().split(/\s+/).filter(Boolean),who='';
  for(var i=near.length-1;i>=0;i--){var w=near[i];if(w.length>1&&'은는이가도'.indexOf(w.slice(-1))>=0&&w!=='정도'){who=w.slice(0,-1);break}}
  if(HER.test(who)||OWN.test(who)||!(who||m[1])||near.some(function(w){return '은는이가도을를의께서게'.indexOf(w.slice(-1))>=0&&HER.test(w.replace(/(께서는|에게|께서|은|는|이|가|도|을|를|의|께)$/,''))}))return;
  if(m[2]&&/시네요$/.test(m[0]))return;
  if(/세요$/.test(m[0])&&/^(?:들어가|들어오|나오|나가|지나|출발하|도착하|떨어지|꺼지|남으|차|싸)/.test(m[0]))return;
  if(m[1]||s[m.index+m[0].length]!=='?')o.push([(who?who+' ':'')+m[0],m[0]])});
 return o}
// 한 문장에서 찾은 것: [종류, 걸린 말, 줄을 그을 말]
function sentence(s,item){
 var t=s.replace(LAST,''),o=[],seen={};if(!HAN.test(t))return o;
 var c=(t.charCodeAt(t.length-1)-0xAC00)%28;
 if(!item&&t.length>=25&&/(^|[^.])[.][^가-힣ㄱ-ㅎㅏ-ㅣA-Za-z0-9_.]*$/.test(s.trim())&&/[가-힣]$/.test(t)&&R.ENDINGS.indexOf(t.slice(-1))<0&&c!==10&&c!==16&&t.slice(-1)!=='길')o.push(['설명하다 말고 끊김','',t.split(' ').pop()]);
 STYLE.forEach(function(r){all(r[1],s).forEach(function(m){var h=m[0].trim();if(!seen[r[0]+h]){seen[r[0]+h]=1;o.push([r[0],h,h])}})});
 if(!o.some(function(x){return x[0]==='물건을 높임'}))raised(s).forEach(function(x){if(!seen['높'+x[0]]){seen['높'+x[0]]=1;o.push(['물건을 높임',x[0],x[1]])}});
 if(t.length>90)o.push(['한숨에 읽기 김','','']);
 return o}
// 글 전체를 줄과 문장으로 나누어 본다
function text(raw){return raw.split('\n').map(function(line){
 var item=/^\s*([-*+]|\d+[.)]) +/.test(line),out=[],at=0;
 line.split(/(?<=[.?!])(?=\s)/).forEach(function(p){out.push({s:p,hits:sentence(p.trim(),item)})});return out})}
return {sentence:sentence,text:text}}
if(typeof module!=='undefined')module.exports=koreanCheck;
