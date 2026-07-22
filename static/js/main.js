// ── Dashboard JS ──────────────────────────────────────────────

let stream = null;
let autoTimer = null;
const video      = document.getElementById('video');
const overlay    = document.getElementById('overlay');
const btnStart   = document.getElementById('btnStart');
const btnStop    = document.getElementById('btnStop');
const btnCapture = document.getElementById('btnCapture');
const autoMode   = document.getElementById('autoMode');
const camStatus  = document.getElementById('camStatus');
const camPlaceholder = document.getElementById('camPlaceholder');
const recResult  = document.getElementById('recResult');
const modelBanner = document.getElementById('modelBanner');
const dateFilter  = document.getElementById('dateFilter');

// Set today's date
dateFilter.value = new Date().toISOString().split('T')[0];

// ── Stats ──────────────────────────────────────────

async function loadStats() {
  const res = await fetch('/api/attendance/stats');
  const data = await res.json();
  document.getElementById('stat-total').textContent   = data.total_students;
  document.getElementById('stat-today').textContent   = data.today_present;
  document.getElementById('stat-reg').textContent     = data.registered_faces;
  document.getElementById('stat-records').textContent = data.total_records;
}

// ── Model status ────────────────────────────────────

async function checkModelStatus() {
  const res  = await fetch('/api/model/status');
  const data = await res.json();
  if (!data.trained) {
    modelBanner.className = 'model-banner warn';
    modelBanner.textContent = '⚠️ No face model trained yet. Go to Register Face to add students first.';
  } else {
    modelBanner.className = 'model-banner ok';
    modelBanner.textContent = `✅ Model ready — ${data.classes.length} identities registered`;
  }
}

// ── Camera ──────────────────────────────────────────

btnStart.addEventListener('click', async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode:'user', width:640, height:480 } });
    video.srcObject = stream;
    camPlaceholder.style.display = 'none';
    btnStart.disabled   = true;
    btnStop.disabled    = false;
    btnCapture.disabled = false;
    camStatus.className = 'status-dot live';
  } catch(e) {
    alert('Camera access denied or unavailable: ' + e.message);
  }
});

btnStop.addEventListener('click', stopCamera);
function stopCamera() {
  if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }
  video.srcObject = null;
  camPlaceholder.style.display = 'flex';
  btnStart.disabled   = false;
  btnStop.disabled    = true;
  btnCapture.disabled = true;
  camStatus.className = 'status-dot';
  clearAutoMode();
}

// ── Auto mode ────────────────────────────────────────

autoMode.addEventListener('change', () => {
  if (autoMode.checked && stream) {
    autoTimer = setInterval(captureAndRecognize, 3000);
  } else {
    clearAutoMode();
  }
});
function clearAutoMode() {
  if (autoTimer) { clearInterval(autoTimer); autoTimer = null; }
  autoMode.checked = false;
}

btnCapture.addEventListener('click', captureAndRecognize);

// ── Capture & Recognize ─────────────────────────────

async function captureAndRecognize() {
  if (!stream) return;

  const canvas = document.createElement('canvas');
  canvas.width  = video.videoWidth  || 640;
  canvas.height = video.videoHeight || 480;
  canvas.getContext('2d').drawImage(video, 0, 0);
  const b64 = canvas.toDataURL('image/jpeg', 0.8);

  // Draw scanning overlay
  drawScanLine();

  try {
    const res  = await fetch('/api/recognize', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ image: b64 })
    });
    const data = await res.json();
    renderResults(data);
    drawBoxes(data.results, canvas.width, canvas.height);
    loadAttendance();
    loadStats();
  } catch(e) {
    showResult('<p style="color:var(--red)">⚠️ Recognition error</p>');
  }
}

function drawScanLine() {
  const ctx = overlay.getContext('2d');
  overlay.width  = video.clientWidth;
  overlay.height = video.clientHeight;
  ctx.clearRect(0, 0, overlay.width, overlay.height);
  ctx.strokeStyle = 'rgba(99,102,241,0.6)';
  ctx.lineWidth = 2;
  let y = 0;
  const animate = () => {
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    ctx.beginPath();
    ctx.moveTo(0, y); ctx.lineTo(overlay.width, y);
    ctx.stroke();
    y += 4;
    if (y < overlay.height) requestAnimationFrame(animate);
    else ctx.clearRect(0, 0, overlay.width, overlay.height);
  };
  animate();
}

function drawBoxes(results, srcW, srcH) {
  const ctx = overlay.getContext('2d');
  const scaleX = overlay.width  / srcW;
  const scaleY = overlay.height / srcH;
  results.forEach(r => {
    if (!r.box) return;
    const [x, y, w, h] = r.box;
    const color = r.label === 'Unknown' ? '#ef4444' : '#22c55e';
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.strokeRect(x*scaleX, y*scaleY, w*scaleX, h*scaleY);
    ctx.fillStyle = color;
    ctx.font = '13px Segoe UI';
    ctx.fillText(`${r.name || r.label} (${r.confidence}%)`, x*scaleX, y*scaleY - 6);
  });
}

function renderResults(data) {
  if (!data.results || data.results.length === 0) {
    showResult('<p style="color:var(--text-muted)">👤 No face detected</p>');
    return;
  }
  let html = '';
  data.results.forEach(r => {
    const badgeCls = r.status === 'marked' ? 'marked' : r.status === 'already_marked' ? 'already' : r.status === 'proxy_blocked' ? 'blocked' : 'unknown';
    const badgeTxt = r.status === 'marked' ? '✅ Marked' : r.status === 'already_marked' ? '🔵 Already Marked' : r.status === 'proxy_blocked' ? '🚫 Proxy Blocked' : '❓ Unknown';
    html += `<div class="rec-item">
      <div>
        <div class="rec-name">${r.name || r.label}</div>
        <div class="rec-roll">${r.label !== 'Unknown' ? r.label : ''} &nbsp; Conf: ${r.confidence}%</div>
      </div>
      <span class="badge ${badgeCls}">${badgeTxt}</span>
    </div>`;
  });
  if (!data.is_live) {
    html = `<div style="color:var(--yellow);margin-bottom:8px">⚠️ Liveness check failed (score: ${data.liveness_score}) — possible photo/screen detected</div>` + html;
  }
  showResult(html);
}

function showResult(html) {
  recResult.innerHTML = html;
  recResult.style.display = 'block';
}

// ── Attendance Table ─────────────────────────────────

async function loadAttendance() {
  const date = dateFilter.value || new Date().toISOString().split('T')[0];
  const res  = await fetch('/api/attendance?date=' + date);
  const rows = await res.json();
  const tbody = document.getElementById('attendanceBody');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No attendance records for this date</td></tr>';
    document.getElementById('tableFooter').textContent = '';
    return;
  }
  tbody.innerHTML = rows.map((r, i) => `
    <tr>
      <td>${i+1}</td>
      <td>${r.name}</td>
      <td><code>${r.roll_number}</code></td>
      <td>${r.time}</td>
      <td>${r.confidence}%</td>
      <td><span class="badge marked">✅ Present</span></td>
    </tr>
  `).join('');
  document.getElementById('tableFooter').textContent = `${rows.length} records for ${date}`;
}

dateFilter.addEventListener('change', loadAttendance);

// ── Init ─────────────────────────────────────────────

loadStats();
loadAttendance();
checkModelStatus();
