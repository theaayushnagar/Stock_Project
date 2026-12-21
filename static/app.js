function start(){
    const loading = document.getElementById("loading");
    const button = document.getElementById("btn");
    if(loading) loading.classList.remove("hidden");
    if(button){
        button.innerText = "Processing...";
        button.disabled = true;
    }
}

window.onload = function(){
    const raw = document.getElementById("raw");
    if(!raw) return;

    const text = raw.innerText;
    const pe = get(text, "PE Ratio");
    const roe = get(text, "ROE");
    const peg = get(text, "PEG Ratio");
    const margin = get(text, "Net Margin");

    let score = 50;
    if(pe > 0 && pe < 25) score += 10;
    if(roe > 0.15) score += 20;
    if(peg > 0 && peg < 1) score += 15;
    if(margin > 0.1) score += 15;

    score = Math.max(0, Math.min(100, score));
    animateScore(score);
    animateNumber("pe", pe);
    animateNumber("roe", roe);
    animateNumber("peg", peg);
    animateNumber("margin", margin);
};

function get(text, key){
    const line = text.split("\n").find(item => item.startsWith(key + ":"));
    if(!line) return 0;

    const value = Number(line.slice(key.length + 1).trim().split(/\s+/)[0]);
    return Number.isFinite(value) ? value : 0;
}
function animateScore(score){
    const circle = document.getElementById("circle");
    const value = document.getElementById("score");
    if(!circle || !value) return;

    circle.style.strokeDashoffset = 314 - (314 * score / 100);
    let current = 0;
    const timer = setInterval(() => {
        current += 1;
        value.innerText = Math.min(current, score);
        if(current >= score) clearInterval(timer);
    }, 12);
}

function animateNumber(id, target){
    const element = document.getElementById(id);
    if(!element) return;

    if(!Number.isFinite(target)){
        element.innerText = "N/A";
        return;
    }

    const durationSteps = 40;
    let step = 0;
    const timer = setInterval(() => {
        step += 1;
        const value = target * Math.min(step / durationSteps, 1);
        element.innerText = value.toFixed(2);
        if(step >= durationSteps) clearInterval(timer);
    }, 20);
}
