function startLoading(){
    document.getElementById("loading").classList.remove("hidden");
    document.getElementById("btn").innerText="Analyzing...";
}

/*
  Extract score from backend output (simple parser)
*/
window.onload=function(){
    const pre=document.querySelector("pre");
    if(!pre) return;

    const text=pre.innerText;
    const match=text.match(/Quality Score: ([0-9.]+)/);

    if(match){
        const score=parseFloat(match[1]);
        animateScore(score);
    }
};

function animateScore(score){
    const circle=document.getElementById("scoreCircle");
    const text=document.getElementById("scoreText");

    if(!circle||!text) return;

    let progress=314-(314*(score/100));
    circle.style.strokeDashoffset=progress;

    let current=0;
    const interval=setInterval(()=>{
        current++;
        text.innerText=current;
        if(current>=score) clearInterval(interval);
    },15);
}