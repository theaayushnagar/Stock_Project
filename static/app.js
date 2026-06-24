function start(){
    document.getElementById("loading").classList.remove("hidden");
    document.getElementById("btn").innerText="Processing...";
}

window.onload = function(){
    const raw = document.getElementById("raw");
    if(!raw) return;

    const text = raw.innerText;

    const pe = get(text,"PE Ratio");
    const roe = get(text,"ROE");
    const peg = get(text,"PEG Ratio");
    const margin = get(text,"Net Margin");

    // SCORE ENGINE
    let score = 50;
    if(pe>0 && pe<25) score+=10;
    if(roe>0.15) score+=20;
    if(peg>0 && peg<1) score+=15;
    if(margin>0.1) score+=15;

    score = Math.max(0,Math.min(100,score));

    animateScore(score);

    animateNumber("pe",pe);
    animateNumber("roe",roe);
    animateNumber("peg",peg);
    animateNumber("margin",margin);
};

function get(text,key){
    const m = text.match(new RegExp(key+": ([0-9.]+)"));
    return m ? parseFloat(m[1]) : 0;
}

/* SCORE RING */
function animateScore(score){
    const c = document.getElementById("circle");
    const t = document.getElementById("score");

    const offset = 314 - (314*score/100);
    c.style.strokeDashoffset = offset;

    let i=0;
    const x=setInterval(()=>{
        t.innerText=i;
        i++;
        if(i>score) clearInterval(x);
    },12);
}

/* NUMBER COUNTER */
function animateNumber(id,target){
    const el=document.getElementById(id);
    if(!el) return;

    let v=0;
    const step=Math.max(target/40,0.1);

    const x=setInterval(()=>{
        v+=step;
        if(v>=target){
            el.innerText=target.toFixed(2);
            clearInterval(x);
        }else{
            el.innerText=v.toFixed(2);
        }
    },20);
}