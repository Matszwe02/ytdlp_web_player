// Thanks to https://github.com/lopiacode/audio-visualizer

var visualizerActive = false;
var visualizerPaused = false;

function enableVisualizer(player)
{
    if (visualizerActive) return;
    if (player.paused)
    {
        setTimeout(() => {
            enableVisualizer(player);
        }, 500);
        return;
    }
    if (visualizerActive) return;
    visualizerActive = true;
    setUpAudioContext();
    var poster = container.querySelector('.audio-overlay');
    var visBody = document.createElement('div');
    var visContainer = document.createElement('div');
    var visOverlay = document.createElement('div');
    var visIcon = document.createElement('div');
    visOverlay.classList.add('vis-overlay');
    visContainer.classList.add('vis-container');
    visIcon.innerHTML = '<img src="/favicon.svg"></img>';
    visContainer.appendChild(visBody);
    visOverlay.appendChild(visIcon);
    poster.appendChild(visContainer);
    poster.appendChild(visOverlay);
    const analyser = audioContext.createAnalyser();
    audioSource.connect(analyser);
    analyser.fftSize = 64;
    analyser.smoothingTimeConstant = 0.2;
    const bufferLength = analyser.frequencyBinCount;

    let dataArray = new Uint8Array(bufferLength);
    let elements = [];
    for(let i = 0; i < bufferLength * 2; i++)
    {
        const element = document.createElement('span');
        elements.push(element);
        visBody.appendChild(element);
    }

    const update = () => {
        if (!visualizerActive) return;
        setTimeout(() => {
            requestAnimationFrame(update);
        }, 30);
        analyser.getByteFrequencyData(dataArray);
        for (let i = 0; i < bufferLength; i++)
        {
            let item = dataArray[i];
            item = item > 150 ? item / 2 : item;
            item = Math.pow(item, 0.7) + 25;
            elements[i].style.transform = `rotateZ(${i * (180 / bufferLength)}deg) translate(-50%, ${item}px)`;
            elements[i + bufferLength].style.transform = `rotateZ(${i * (-180 / bufferLength)}deg) translate(-50%, ${item}px)`;
        }
    };
    update();

    const bass = audioContext.createAnalyser();
    audioSource.connect(bass);
    bass.fftSize = 2048;
    bass.smoothingTimeConstant = 0;
    const spectrum = new Float32Array(bass.frequencyBinCount);
    const power = (from, to) => 10 * Math.log10(1e-12 + spectrum.slice(from, to).reduce((sum, db) => sum + 10 ** (db / 10), 0));
    const clamp = x => Math.min(Math.max(x, 0), 1);
    let history = [], peak = -Infinity, deep = -Infinity, total = -Infinity, pulse = 0, last = 0;
    const pulsate = now => {
        if (!visualizerActive) return;
        requestAnimationFrame(pulsate);
        bass.getFloatFrequencyData(spectrum);
        const dt = (now - last) / 1000;
        last = now;
        const levels = [power(2, 6), power(6, 9)];
        peak = Math.max(levels[0], peak - dt / 2);
        deep = Math.max(power(1, 5), deep - 3 * dt);
        total = Math.max(power(1, 32), total - 3 * dt);
        history = history.filter(entry => now - entry[0] < 310);
        const prev = history.filter(entry => now - entry[0] > 30);
        history.push([now, ...levels]);
        const [bj, kj] = levels.map((level, i) => Math.max(level - Math.max(...prev.map(entry => entry[i + 1])), 0));
        const amount = prev.length ? clamp(0.06 * bj + 0.04 * kj + 0.05) * clamp((levels[0] - peak + 21) / 10.5) * clamp((deep - total + 24) / 4) : 0;
        pulse = Math.max(pulse * Math.exp(-dt / 0.15), amount);
        visContainer.style.zoom = visOverlay.style.zoom = (1 + 0.1 * pulse) * poster.clientWidth / 500;
        poster.style.scale = 1.01 + 0.01 * pulse;
    };
    requestAnimationFrame(pulsate);
}


function disableVisualizer(player)
{
    if (!visualizerActive) return;
    visualizerActive = false;
    container.querySelector('.vis-container').remove();
    container.querySelector('.vis-overlay').remove();
    container.querySelector('.audio-overlay').style.scale = 1.01;
}


function pauseVisualizer(player)
{
    disableVisualizer(player);
    visualizerPaused = true;
}


function resumeVisualizer(player)
{
    if (visualizerPaused)
    {
        enableVisualizer(player);
    }
    visualizerPaused = false;
}
