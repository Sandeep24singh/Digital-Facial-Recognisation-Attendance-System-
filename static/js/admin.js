// ── Admin JS ───────────────────────────────────────────────────

function switchTab(name) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  event.target.classList.add('active');
  if (name === 'students') loadStudents();
  if (name === 'records')  loadAllRecords();
  if (name === 'model')    { checkModel(); loadSummary(); }
}

// ── Students ──────────────────────────────────────

async function loadStudents() {
  const res  = await fetch('/api/students');
  const data = await res.json();
  const tbody = document.getElementById('studentsBody');
  if (!data.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No students found</td></tr>';
    return;
  }
  tbody.innerHTML = data.map(s => `
    <tr>
      <td>${s.id}</td>
      <td><strong>${s.name}</strong></td>
      <td><code>${s.roll_number}</code></td>
      <td>${s.email || '—'}</td>
      <td><span class="badge ${s.role === 'admin' ? 'already' : 'unknown'}">${s.role}</span></td>
      <td>${s.face_registered ? '<span class="badge marked">✅ Yes</span>' : '<span class="badge unknown">❌ No</span>'}</td>
      <td>
        ${s.role !== 'admin' ? `<button class="btn btn-sm" style="color:var(--red)" onclick="deleteStudent(${s.id},'${s.name}')">🗑</button>` : '—'}
      </td>
    </tr>
  `).join('');
}

async function addStudent() {
  const name  = document.getElementById('newName').value.trim();
  const roll  = document.getElementById('newRoll').value.trim();
  const email = document.getElementById('newEmail').value.trim();
  const msg   = document.getElementById('addMsg');
  if (!name || !roll) { showMsg(msg, 'Name and Roll Number are required', 'error'); return; }

  const res = await fetch('/api/students', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name, roll_number: roll, email})
  });
  const data = await res.json();
  if (res.ok) {
    showMsg(msg, `✅ Student "${name}" added (ID: ${data.id})`, 'success');
    document.getElementById('newName').value  = '';
    document.getElementById('newRoll').value  = '';
    document.getElementById('newEmail').value = '';
    loadStudents();
  } else {
    showMsg(msg, '❌ ' + data.error, 'error');
  }
}

async function deleteStudent(id, name) {
  if (!confirm(`Delete student "${name}" and all their attendance records?`)) return;
  await fetch('/api/students/' + id, { method:'DELETE' });
  loadStudents();
}

// ── Records ───────────────────────────────────────

async function loadAllRecords() {
  const res  = await fetch('/api/attendance/all?limit=300');
  const data = await res.json();
  const tbody = document.getElementById('recordsBody');
  if (!data.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No records found</td></tr>';
    return;
  }
  tbody.innerHTML = data.map(r => `
    <tr>
      <td>${r.name}</td>
      <td><code>${r.roll_number}</code></td>
      <td>${r.date}</td>
      <td>${r.time}</td>
      <td>${r.confidence}%</td>
      <td>${r.method}</td>
      <td><button class="btn btn-sm" style="color:var(--red)" onclick="deleteRecord(${r.id})">🗑</button></td>
    </tr>
  `).join('');
}

async function deleteRecord(id) {
  if (!confirm('Delete this attendance record?')) return;
  await fetch('/api/attendance/delete/' + id, { method:'DELETE' });
  loadAllRecords();
}

// ── Model ─────────────────────────────────────────

async function checkModel() {
  const res  = await fetch('/api/model/status');
  const data = await res.json();
  const box  = document.getElementById('modelInfo');
  if (!data.trained) {
    box.innerHTML = '<div style="color:var(--yellow)">⚠️ No model trained yet. Register students\' faces first.</div>';
    return;
  }
  const tags = data.classes.map(c => `<span class="class-tag">${c}</span>`).join('');
  box.innerHTML = `
    <div class="mi-row"><span>Status</span><span class="mi-val">✅ Trained</span></div>
    <div class="mi-row"><span>Algorithm</span><span class="mi-val">Random Forest (${data.n_estimators} trees)</span></div>
    <div class="mi-row"><span>Landmarks</span><span class="mi-val">MediaPipe FaceMesh (468×3)</span></div>
    <div class="mi-row"><span>Identities</span><span class="mi-val">${data.classes.length}</span></div>
    <div style="margin-top:10px"><div style="margin-bottom:6px;color:var(--text-muted);font-size:.8rem">REGISTERED ROLL NUMBERS</div>${tags}</div>
  `;
}

async function retrainModel() {
  const msg = document.getElementById('modelMsg');
  showMsg(msg, '⏳ Retraining...', 'success');
  const res  = await fetch('/api/model/retrain', { method:'POST' });
  const data = await res.json();
  showMsg(msg, '✅ ' + data.message, 'success');
  checkModel();
}

async function loadSummary() {
  const res   = await fetch('/api/attendance/all?limit=1000');
  const recs  = await res.json();
  const sres  = await fetch('/api/students');
  const stud  = await sres.json();

  const counts = {};
  recs.forEach(r => {
    counts[r.roll_number] = (counts[r.roll_number] || 0) + 1;
  });

  const rows = stud.filter(s => s.role !== 'admin').map(s => {
    const cnt = counts[s.roll_number] || 0;
    const pct = Math.min(100, Math.round(cnt / 30 * 100)); // assume 30 working days
    return `<tr>
      <td><strong>${s.name}</strong></td>
      <td><code>${s.roll_number}</code></td>
      <td>${cnt}</td>
      <td>
        <div style="display:flex;align-items:center;gap:8px">
          <div style="flex:1;background:var(--surface2);border-radius:4px;height:8px;overflow:hidden">
            <div style="width:${pct}%;background:var(--accent);height:100%"></div>
          </div>
          <span style="font-size:.8rem;color:var(--text-muted)">${pct}%</span>
        </div>
      </td>
    </tr>`;
  }).join('');

  document.getElementById('summaryTable').innerHTML = `
    <table class="attendance-table">
      <thead><tr><th>Name</th><th>Roll</th><th>Days Present</th><th>Attendance %</th></tr></thead>
      <tbody>${rows || '<tr><td colspan="4" class="empty-row">No data</td></tr>'}</tbody>
    </table>`;
}

// ── Helpers ────────────────────────────────────────

function showMsg(el, text, type) {
  el.textContent = text;
  el.className   = 'msg-bar ' + type;
  el.style.display = 'block';
  setTimeout(() => el.style.display = 'none', 5000);
}

// Init
loadStudents();
