"use strict";
const $ = id => document.getElementById(id);
function el(tag,text,cls="") {
  const n=document.createElement(tag);
  n.textContent=text;
  n.className=cls;
  return n;
}
function choice(label,on,click) {
  const b=el("button",label);
  b.setAttribute("aria-pressed",on);
  b.onclick=click;
  return b;
}
const isModel=!new URLSearchParams(location.search).has("rules");
const lab=isModel?modelLab:rulesLab;
const labels=["V1 (Original)", "V2 (Revised)"];
const rows=lab.flatMap(g=>g.cases);
const meaning={support:"Yes, the claim is supported.",challenge:"No, challenge the claim.",review:"Unsure. Ask a human."};
$("mode").textContent=isModel?"QWEN3 8B / RECORDED LOCALLY":"OFFLINE / LITERAL RULES";
$("experiment").textContent=isModel?"THE FULL TEST / 48 LOCAL MODEL RESPONSES":"SEPARATE TEST / NO LANGUAGE MODEL";
$("explain").textContent=(isModel?"Qwen3 answered the same 24 fictional cases twice, once per instruction set. ":"This simulator follows the first matching phrase literally. It does not run Qwen3. ")+"A pass needs the right decision and the right source. Select a colored bar to see the evidence.";
$("switch").href=isModel?"?rules":"index.html";
$("switch").textContent=isModel?"Try the separate rule simulator →":"Return to the Qwen3 results →";
$("tour").hidden=!isModel;
$("sandbox").hidden=isModel;
const trials=modelLab.find(g=>g.key==="challenger").cases;
if(isModel) for(const [index,c] of [trials[0],trials[2]].entries()) {
  const box=el("div","","story");
  box.append(el("small",index?"TEST B / COMPANY UPDATE":"TEST A / COMPANY UPDATE"),
    el("p","“"+c.evidence.join(" ")+"”"),
    el("strong",index?"Expected: Yes. A paid contract began.":"Expected: No. All twelve pilots were unpaid."));
  c.outputs.forEach((out,i)=>{
    const answer=el("div","",out.passed?"ok":"bad");
    answer.append(el("strong",labels[i]),el("span",meaning[out.action]||out.action),
      el("b",out.passed?"Pass":"Fail"));
    box.append(answer);
  });
  const link=el("button","See the sentences Qwen3 cited ↓");
  link.onclick=()=>{jump(c);$("skill").scrollIntoView();};
  box.append(link);
  $("examples").append(box);
}
const failures=rows.filter(c=>!c.outputs[1].passed);
const count=(cases,i)=>cases.filter(c=>c.outputs[i].passed).length;
function summary() {
  const a=count(rows,0), b=count(rows,1);
  $("headline").textContent=labels[1]+" passed "+b+" of "+rows.length+" tests";
  $("scores").append(el("small",labels[0]),el("b",a+" / "+rows.length),el("span","→"),el("small",labels[1]),el("b",b+" / "+rows.length));
  for (const row of rows) {
    const button=el("button","",row.status);
    button.title=row.name+" · "+row.status;
    button.setAttribute("aria-label",button.title);
    button.onclick=()=>jump(row);
    $("strip").append(button);
  }
  for(const status of ["Improved","Stable","Regressed","Unresolved"])
    $("legend").append(el("span",rows.filter(r=>r.status===status).length+" "+status.toLowerCase(),status));
  $("gate").textContent=labels[1]+" failed "+failures.length+" tests. Review before adoption.";
}
function jump(row) {
  const group=lab.find(g=>g.cases.includes(row));
  render(group,row);
  if(innerWidth<810) $("skill").scrollIntoView();
}
function render(g,row) {
  $("skills").replaceChildren(...lab.map(group=>{
    const b=choice(group.title,group===g,()=>jump(group.cases[0]));
    b.append(el("span",count(group.cases,0)+" → "+count(group.cases,1)));
    return b;
  }));
  $("failures").onclick=()=>jump(failures[(failures.indexOf(row)+1)%failures.length]);
  $("failures").disabled=!failures.length;
  $("code").textContent="SKILL 0"+(lab.indexOf(g)+1)+" / "+g.sha.slice(0,8);
  $("file").href="skills/"+g.key+"/SKILL.md";
  $("skill").textContent=g.title;
  $("mission").textContent=g.mission;
  $("cases").replaceChildren(...g.cases.map((c,i)=>{
    const b=choice("0"+(i+1)+"  "+c.name,c===row,()=>render(g,c));
    b.className=c.status;
    return b;
  }));
  $("name").textContent=row.name;
  $("status").textContent=$("status").className=row.status;
  $("evidence").replaceChildren(...row.evidence.map((line,i)=>{
    const n=el("div","");
    n.append(el("small","S"+(i+1)),el("span",line));return n;
  }));
  $("comparison").replaceChildren(...row.outputs.map((out,i)=>{
    const panel=el("article","",out.passed?"ok":"bad");
    const head=el("div","","spread");
    head.append(el("small",labels[i]),el("strong",out.passed?"✓ Pass":"× Fail"));
    panel.append(head,el("h3",out.action),el("p",out.line?"S"+out.line+" · "+row.evidence[out.line-1]:"No citation"));
    panel.append(el("small",["action","line"].map((k,j)=>(out.checks[k]?"✓ ":"× ")+(j?"Citation":"Decision")).join("   ")));
    return panel;
  }));
  $("expected").textContent="REVIEW KEY / "+row.expected.action.toUpperCase()+" · S"+row.expected.line;
  $("reason").textContent=row.reason;
  $("change").textContent=g.change+(isModel?" Qwen3 received these cues as guidance, not as mandatory rules.":" The first matching phrase wins.");
  $("policies").replaceChildren(...[g.policies.Original,g.policies.Candidate].map((rules,i)=>{
    const box=el("div","");
    box.append(el("small",labels[i]),...rules.map(([term,action])=>el("div",term+" → "+action)));
    return box;
  }));
  $("phrase").value=({resolution:"credit was reversed",brief:"new plant",challenger:"evaluating a pilot"})[g.key]||"";
  $("action").replaceChildren(...[...new Set([...g.cases.map(c=>c.expected.action),"review"])].map(a=>el("option",a)));
  if(g.key==="resolution") $("action").value="refund";
  $("trial").replaceChildren();
  $("run").onclick=()=>{
    const term=$("phrase").value.trim().toLowerCase();
    if(!term) { $("trial").textContent="Enter a phrase first."; return; }
    const rules=[[term,$("action").value],...g.policies.Candidate];
    const trials=g.cases.map(c=>{
      let decision="review", ref=0;
      for(const [cue,action] of rules) {
        const line=c.evidence.findIndex(s=>s.toLowerCase().includes(cue));
        if(line>=0) { decision=action; ref=line+1; break; }
      }
      const pass=decision===c.expected.action && ref===c.expected.line;
      const label=pass?(c.outputs[1].passed?"Pass":"Fixed"):(c.outputs[1].passed?"Regression":"Fail");
      return el("p",label+" · "+c.name+" → "+decision+" / S"+ref,pass?"ok":"bad");
    });
    $("trial").replaceChildren(...trials);
  };
}
$("export").onclick=()=>{
  const a=el("a","");
  const engine=isModel?"qwen3-8b":"rules";
  a.download=engine+"-replay.json";
  a.href=URL.createObjectURL(new Blob([JSON.stringify({engine,groups:lab},null,2)],{type:"application/json"}));
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
summary();
if(isModel) render(lab.find(g=>g.key==="challenger"),trials[0]);
else render(lab[0],lab[0].cases[0]);
