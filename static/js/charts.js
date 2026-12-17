// Dashboard charts are populated only with values calculated from this student's SQLite records.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-counter]").forEach((counter) => {
    const target = Number(counter.dataset.counter) || 0;
    const duration = 900;
    const start = performance.now();
    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      counter.textContent = `${Math.round(target * eased)}%`;
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });

  const dataNode = document.getElementById("dashboard-data");
  if (!dataNode) return;

  let data;
  try { data = JSON.parse(dataNode.textContent); } catch (_) { return; }

  if (typeof Chart === "undefined") {
    // Offline fallback: draw simple native-canvas charts when the Chart.js CDN is unavailable.
    const colors = ["#7057c7", "#36aab1", "#5f7fd8", "#f0a957", "#8a72df", "#67c5b3", "#4e96b8"];
    const canvasFor = id => document.getElementById(id);
    const drawBars = (id, labels, values, horizontal = false) => {
      const canvas = canvasFor(id); if (!canvas || !values.length) return;
      const ctx = canvas.getContext("2d"), w = canvas.clientWidth || 500, h = canvas.clientHeight || 240, dpr = window.devicePixelRatio || 1;
      canvas.width = w * dpr; canvas.height = h * dpr; ctx.scale(dpr, dpr); ctx.clearRect(0, 0, w, h);
      const max = Math.max(100, ...values), pad = 28, gap = 12;
      values.forEach((v, i) => {
        if (horizontal) { const row = (h - pad * 2) / values.length, y = pad + i * row + 5; ctx.fillStyle = "#f0eff6"; ctx.fillRect(105, y, w - 125, Math.max(8, row - gap)); ctx.fillStyle = colors[i % colors.length]; ctx.fillRect(105, y, (w - 125) * v / max, Math.max(8, row - gap)); ctx.fillStyle = "#77778b"; ctx.font = "11px Arial"; ctx.textAlign = "right"; ctx.fillText(String(labels[i]).slice(0, 15), 98, y + row / 2 - 1); ctx.textAlign = "left"; ctx.fillText(`${v}%`, Math.min(w - 30, 110 + (w - 125) * v / max), y + row / 2 - 1); }
        else { const slot = (w - pad * 2) / values.length, bw = Math.min(42, slot - 10), bh = (h - 55) * v / max, x = pad + i * slot + (slot - bw) / 2; ctx.fillStyle = colors[1]; ctx.fillRect(x, h - 28 - bh, bw, bh); ctx.fillStyle = "#77778b"; ctx.font = "10px Arial"; ctx.textAlign = "center"; ctx.fillText(labels[i], x + bw / 2, h - 10); }
      });
    };
    const drawLine = (id, labels, values) => {
      const canvas = canvasFor(id); if (!canvas || !values.length) return;
      const ctx = canvas.getContext("2d"), w = canvas.clientWidth || 500, h = canvas.clientHeight || 240, dpr = window.devicePixelRatio || 1;
      canvas.width = w * dpr; canvas.height = h * dpr; ctx.scale(dpr, dpr); ctx.clearRect(0, 0, w, h);
      const left = 32, right = 12, top = 18, bottom = 30, plotW = w-left-right, plotH = h-top-bottom;
      [0,25,50,75,100].forEach(v => { const y = top + plotH * (1-v/100); ctx.strokeStyle="#efedf5"; ctx.beginPath(); ctx.moveTo(left,y); ctx.lineTo(w-right,y); ctx.stroke(); ctx.fillStyle="#88879a"; ctx.font="10px Arial"; ctx.fillText(v,4,y+3); });
      ctx.strokeStyle="#7057c7"; ctx.lineWidth=2.5; ctx.beginPath(); values.forEach((v,i)=>{const x=left+(values.length===1?plotW/2:plotW*i/(values.length-1)),y=top+plotH*(1-v/100); i?ctx.lineTo(x,y):ctx.moveTo(x,y);}); ctx.stroke();
      values.forEach((v,i)=>{const x=left+(values.length===1?plotW/2:plotW*i/(values.length-1)),y=top+plotH*(1-v/100); ctx.fillStyle="#7057c7"; ctx.beginPath(); ctx.arc(x,y,4,0,Math.PI*2); ctx.fill(); ctx.fillStyle="#77778b"; ctx.font="10px Arial"; ctx.textAlign="center"; ctx.fillText(labels[i],x,h-9);});
    };
    const drawDonut = (id, labels, values) => { const canvas=canvasFor(id); if(!canvas||!values.length)return; const ctx=canvas.getContext("2d"),w=canvas.clientWidth||400,h=canvas.clientHeight||240,dpr=window.devicePixelRatio||1; canvas.width=w*dpr;canvas.height=h*dpr;ctx.scale(dpr,dpr);let total=values.reduce((a,b)=>a+b,0)||1,start=-Math.PI/2;const cx=w/2,cy=h/2-10,r=Math.min(w,h)*.32;values.forEach((v,i)=>{const end=start+Math.PI*2*v/total;ctx.beginPath();ctx.strokeStyle=colors[i%colors.length];ctx.lineWidth=24;ctx.arc(cx,cy,r,start,end);ctx.stroke();start=end;});ctx.fillStyle="#77778b";ctx.font="12px Arial";ctx.textAlign="center";ctx.fillText("Topic scores",cx,h-12); };
    drawLine("performanceChart", data.trend?.labels || [], data.trend?.values || []);
    drawBars("subjectChart", data.subjects?.labels || [], data.subjects?.values || [], true);
    drawDonut("topicChart", data.topics?.labels || [], data.topics?.values || []);
    drawBars("activityChart", data.activity?.labels || [], data.activity?.values || []);
    return;
  }

  Chart.defaults.font.family = "Arial, sans-serif";
  Chart.defaults.color = "#647b86";
  Chart.defaults.plugins.legend.display = false;
  Chart.defaults.plugins.tooltip.backgroundColor = "#123344";
  Chart.defaults.plugins.tooltip.padding = 11;
  Chart.defaults.animation = { duration: 1100, easing: "easeOutQuart" };

  const palette = ["#7057c7", "#36aab1", "#5f7fd8", "#f0a957", "#8a72df", "#67c5b3", "#4e96b8"];
  const make = (id, config) => {
    const canvas = document.getElementById(id);
    if (canvas) new Chart(canvas, config);
  };
  const axes = {
    y: { beginAtZero: true, max: 100, ticks: { callback: value => `${value}%` }, grid: { color: "#e5eeee" } },
    x: { grid: { display: false } }
  };

  if (data.trend?.labels?.length) make("performanceChart", {
    type: "line",
    data: { labels: data.trend.labels, datasets: [{ label: "Score", data: data.trend.values, borderColor: "#7057c7", backgroundColor: "rgba(112,87,199,.14)", fill: true, tension: .35, pointRadius: 4, pointHoverRadius: 7, pointBackgroundColor: "#36aab1", pointBorderColor: "#fff", pointBorderWidth: 2 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { tooltip: { callbacks: { label: item => ` ${item.parsed.y}%` } } }, scales: axes }
  });

  if (data.subjects?.labels?.length) make("subjectChart", {
    type: "bar",
    data: { labels: data.subjects.labels, datasets: [{ data: data.subjects.values, backgroundColor: palette, borderRadius: 7, maxBarThickness: 38 }] },
    options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, scales: { x: axes.y, y: { grid: { display: false } } }, plugins: { tooltip: { callbacks: { label: item => ` ${item.parsed.x}% average` } } } }
  });

  if (data.topics?.labels?.length) make("topicChart", {
    type: "doughnut",
    data: { labels: data.topics.labels, datasets: [{ data: data.topics.values, backgroundColor: palette, borderWidth: 3, borderColor: "#fff", hoverOffset: 5 }] },
    options: { responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, padding: 14, boxWidth: 7 } }, tooltip: { callbacks: { label: item => ` ${item.label}: ${item.parsed}%` } } } }
  });

  if (data.activity?.labels) make("activityChart", {
    type: "bar",
    data: { labels: data.activity.labels, datasets: [{ label: "Learning actions", data: data.activity.values, backgroundColor: "rgba(54,170,177,.78)", borderRadius: 7, maxBarThickness: 42 }] },
    options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#e5eeee" } }, x: { grid: { display: false } } } }
  });
});
