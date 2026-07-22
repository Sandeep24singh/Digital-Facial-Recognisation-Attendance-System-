// ── Registration JS ────────────────────────────────────────────

let stream = null;
const video      = document.getElementById('video');
const btnStart   = document.getElementById('btnStart');
const btnStop    = document.getElementById('btnStop');
const btnCapture = document.getElementById('btnCapture');
const btnRegister= document.getElementById('btnRegister');
const btnClear   = document.getElementById('btnClear');
const camPlaceholder = document.getElementById('camPlaceholder');
const captureCount   = document.getElementById('captureCount');
const thumbGrid      = document.getElementById('thumbGrid');
const regResult      = document.getElementById('regResult');
const progressWrap   = document.getElementById('regProgress');
const progressFill   = document.getElementById('progressFill');
const progressMsg    = document.getElementById('progressMsg');
const studentSelect  = document.getElementById('studentSelect');
const selectedInfo   = document.getElementById('selectedInfo');

let capturedFrames = [];

// ── Load Students ──────────────────────────────────

async function loadStudents() {
  const res  = await fetch('/api/students');
  const data = await res.json();
  data.filter(s => s.role !== 'admin').forEach(s => {
    const opt = document.createElement('option');
    opt.value       = s.id;
    opt.textContent = `${s.name} (${s.roll_number})`;
    opt.dataset.reg = s.face_registered;
    studentSelect.appendChild(opt);
  });
}

studentSelect.addEventListener('change', () => {
  const opt = studentSelect.selectedOptions[0];
  if (!opt.value) { selectedInfo.style.display = 'none'; return; }
  const isReg = opt.dataset.reg === '1';
  selectedInfo.style.display = 'block';
  selectedInfo.innerHTML = `<strong>${opt.textContent}</strong><br>
    Face status: ${isReg ? '<span style="color:var(--green)">✅ Registered</span>' : '<span style="color:var(--yellow)">⚠️ Not registered</span>'}
    ${isReg ? '<br><small style="color:var(--text-muted)">Re-registering will update samples and retrain the model.</small>' : ''}`;
});

// ── Camera ──────────────────────────────────────────

btnStart.addEventListener('click', async () => {
  if (!studentSelect.value) { alert('Please select a student first.'); return; }
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode:'user', width:640, height:480 } });
    video.srcObject = stream;
    camPlaceholder.style.display = 'none';
    btnStart.disabled   = true;
    btnStop.disabled    = false;
    btnCapture.disabled = false;
  } catch(e) {
    alert('Camera error: ' + e.message);
  }
});

btnStop.addEventListener('click', () => {
  if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }
  video.srcObject = null;
  camPlaceholder.style.display = 'flex';
  btnStart.disabled   = false;
  btnStop.disabled    = true;
  btnCapture.disabled = true;
});

// ── Capture ──────────────────────────────────────────

btnCapture.addEventListener('click', capturePhoto);

function capturePhoto() {
  if (!stream || capturedFrames.length >= 12) return;
  const canvas = document.createElement('canvas');
  canvas.width  = video.videoWidth  || 640;
  canvas.height = video.videoHeight || 480;
  canvas.getContext('2d').drawImage(video, 0, 0);
  const b64 = canvas.toDataURL('image/jpeg', 0.85);
  capturedFrames.push(b64);

  // Thumbnail
  const img = document.createElement('img');
  img.src = b64;
  thumbGrid.appendChild(img);

  updateCount();
}

function updateCount() {
  const n = capturedFrames.length;
  captureCount.textContent = `${n} / 8 captured`;
  btnRegister.disabled = n < 3;
}

// ── Clear ─────────────────────────────────────────────

btnClear.addEventListener('click', () => {
  capturedFrames = [];
  thumbGrid.innerHTML = '';
  updateCount();
  regResult.style.display = 'none';
});

// ── Register ──────────────────────────────────────────

btnRegister.addEventListener('click', async () => {
  const uid = studentSelect.value;
  if (!uid) { alert('Select a student first'); return; }
  if (capturedFrames.length < 3) { alert('Capture at least 3 photos'); return; }

  progressWrap.style.display = 'block';
  progressFill.style.width   = '20%';
  progressMsg.textContent    = 'Uploading samples...';
  btnRegister.disabled = true;

  try {
    const res = await fetch('/api/register_face', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ user_id: parseInt(uid), frames: capturedFrames })
    });
    progressFill.style.width = '70%';
    progressMsg.textContent  = 'Training model...';

    const data = await res.json();
    progressFill.style.width = '100%';

    if (res.ok) {
      progressMsg.textContent = `✅ Done! ${data.samples} samples saved, model retrained.`;
      showResult('✅ ' + data.message + ' — Model retrained successfully!', 'success');
      // Reset
      capturedFrames = [];
      thumbGrid.innerHTML = '';
      updateCount();
      loadStudents();
    } else {
      showResult('❌ ' + data.error, 'error');
    }
  } catch(e) {
    showResult('❌ Network error: ' + e.message, 'error');
  }
  setTimeout(() => {
    progressWrap.style.display = 'none';
    progressFill.style.width   = '0%';
  }, 3000);
  btnRegister.disabled = capturedFrames.length < 3;
});

function showResult(text, type) {
  regResult.textContent = text;
  regResult.className   = 'msg-bar ' + type;
  regResult.style.display = 'block';
}

// ── Init ─────────────────────────────────────────────

loadStudents();
updateCount();
