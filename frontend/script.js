const API_BASE = 'http://127.0.0.1:5000';
let currentRole = 'student';
let currentSection = 'browse';
let currentStudentId = 1;
let eventsData = [];

function switchRole(role) {
    currentRole = role;
    document.getElementById('student-btn').classList.toggle('active', role === 'student');
    document.getElementById('admin-btn').classList.toggle('active', role === 'admin');
    document.getElementById('role-label').textContent = `${role.charAt(0).toUpperCase() + role.slice(1)} Portal`;
    document.querySelectorAll('.admin-only').forEach(btn => btn.style.display = role === 'admin' ? 'block' : 'none');
    document.getElementById('student-select').style.display = role === 'student' ? 'block' : 'none';
    loadSection(role === 'admin' ? 'dashboard' : 'browse'); // Default section per role
}

async function apiCall(endpoint, method = 'GET', body = null) {
    const options = { method };
    if (body) { options.headers = { 'Content-Type': 'application/json' }; options.body = JSON.stringify(body); }
    const response = await fetch(`${API_BASE}/${endpoint}`, options);
    if (!response.ok) throw new Error('API error');
    return await response.json();
}

async function markAttendanceForReg(eventId) {  // Use event_id to find reg_id or pass reg_id from API
    // Assume we fetch reg_id; for simplicity, alert or implement full
    const regs = await apiCall(`my_registrations/${currentStudentId}`);
    const reg = regs.find(r => r.id === eventId);  // Use event.id as proxy
    if (reg) {
        try {
            await apiCall('mark_attendance', 'POST', {registration_id: reg.reg_id || 1});  // Assume reg_id from extended API
            alert('Attendance marked!');
            loadMyRegistrations(currentStudentId);
        } catch (e) { alert(e); }
    }
}

async function addFeedbackForReg(eventId) {
    const rating = prompt('Rating (1-5):');
    if (rating) {
        const regs = await apiCall(`my_registrations/${currentStudentId}`);
        const reg = regs.find(r => r.id === eventId);
        if (reg) {
            await apiCall('add_feedback', 'POST', {registration_id: reg.reg_id || 1, rating: parseInt(rating)});
            alert('Feedback submitted!');
            loadMyRegistrations(currentStudentId);
        }
    }
}

async function loadStudents() {
    const students = await apiCall('students');
    const select = document.getElementById('student-select');
    select.innerHTML = '<option>Select Student</option>' + students.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
}

function setStudentId(id) {
    currentStudentId = parseInt(id);
    if (currentSection === 'my-events' || currentSection === 'profile') {
        loadSection(currentSection);
    }
}

function loadSection(section) {
    document.querySelectorAll('#content section').forEach(s => s.style.display = 'none');
    document.getElementById(section).style.display = 'block';
    document.querySelectorAll('.sidebar button').forEach(b => b.classList.remove('active'));
    document.querySelector(`.sidebar button[onclick="loadSection('${section}')"]`)?.classList.add('active');
    currentSection = section;
    if (section === 'browse' || section === 'dashboard') loadEvents();
    if (section === 'my-events') loadMyRegistrations(currentStudentId);
    if (section === 'profile') loadParticipationReport(currentStudentId);
    if (section === 'dashboard') loadDashboard();
    if (section === 'events') loadEventsAdmin();
    if (section === 'students') loadStudentsAdmin();
}

async function loadEvents() {
    eventsData = await apiCall('events');
    renderEvents(eventsData, currentRole === 'admin');
    if (currentRole === 'student') loadFilters();
}

function renderEvents(events, isAdmin = false) {
    const list = document.getElementById(isAdmin ? 'events-list-admin' : 'events-list');
    list.innerHTML = events.map(event => `
        <div class="card event-card">
            <div><img src="https://via.placeholder.com/60?text=${event.type}" alt="${event.type}"></div>
            <div class="event-info">
                <h3>${event.name}</h3>
                <p>${event.description}</p>
                <p>${event.date} | ${event.time} | ${event.location}</p>
                <div class="progress"><div class="progress-bar" style="width: ${(event.reg_count / event.capacity * 100)}%"></div></div>
                <p>${event.reg_count}/${event.capacity}</p>
                ${isAdmin ? `
                    <button onclick="editEvent(${event.id})" class="btn-secondary">Edit Event</button>
                    <button onclick="viewRegistrations(${event.id})" class="btn-secondary">View Registrations (${event.reg_count})</button>
                ` : `
                    <button onclick="registerStudent(${currentStudentId}, ${event.id})" class="btn-primary">Register</button>
                `}
            </div>
        </div>
    `).join('');
}

async function registerStudent(student_id, event_id) {
    if (!student_id) { alert('Select a student first'); return; }
    try {
        await apiCall('register_student', 'POST', { student_id, event_id });
        alert('Registered!');
        loadEvents();
    } catch (e) { alert(e.message); }
}

function filterEvents() {
    const query = document.getElementById('search').value.toLowerCase();
    const activeType = document.querySelector('.filters button.active')?.textContent || '';
    const filtered = eventsData.filter(e => 
        (e.name.toLowerCase().includes(query) || e.description.toLowerCase().includes(query)) &&
        (!activeType || e.type === activeType)
    );
    renderEvents(filtered);
}

async function loadFilters() {
    const types = [...new Set(eventsData.map(e => e.type))];
    const filters = document.getElementById('filters');
    filters.innerHTML = types.map(t => `<button onclick="toggleFilter('${t}')">${t}</button>`).join('');
}

function toggleFilter(type) {
    document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
    const btn = [...document.querySelectorAll('.filters button')].find(b => b.textContent === type);
    if (btn) btn.classList.add('active');
    filterEvents();
}

async function loadMyRegistrations(studentId) {
    const regs = await apiCall(`my_registrations/${studentId}`);
    document.getElementById('my-registrations').innerHTML = regs.map(e => `
        <div class="card">
            <h3>${e.name}</h3>
            <p>${e.date} | ${e.time}</p>
            <button onclick="markAttendanceForReg(${e.id})" class="btn-secondary">Mark Attendance</button>
            <button onclick="addFeedbackForReg(${e.id})" class="btn-secondary">Submit Feedback</button>
        </div>
    `).join('');
}

async function loadParticipationReport(studentId) {
    const report = await apiCall(`student_participation/${studentId}`);
    document.getElementById('participation-report').innerHTML = `<p>Events Attended: ${report.attended}</p>`;
}

async function loadDashboard() {
    loadStats();
    loadEventsAdmin(true);
    loadTypeDistribution();
}

async function loadStats() {
    const [totalEvents, totalRegs, avgAtt, upcoming] = await Promise.all([
        apiCall('total_events'),
        apiCall('total_registrations_all'),
        apiCall('average_attendance_all'),
        apiCall('upcoming_events')
    ]);
    const grid = document.getElementById('stats-grid');
    grid.innerHTML = `
        <div class="stat-card"><h4>Total Events</h4><p>${totalEvents.total}</p></div>
        <div class="stat-card"><h4>Total Registrations</h4><p>${totalRegs.total}</p></div>
        <div class="stat-card"><h4>Avg Attendance</h4><p>${avgAtt.average.toFixed(1)}%</p></div>
        <div class="stat-card"><h4>Upcoming Events</h4><p>${upcoming.count}</p></div>
    `;
}

async function loadEventsAdmin(isRecent = false) {
    const events = await apiCall('events');
    const list = isRecent ? document.getElementById('recent-events') : document.getElementById('events-list-admin');
    list.innerHTML = events.map(event => `
        <div class="card event-card">
            <h3>${event.name}</h3>
            <p>${event.description}</p>
            <div class="progress"><div class="progress-bar" style="width: ${(event.reg_count / event.capacity * 100)}%"></div></div>
            <p>${event.reg_count}/${event.capacity}</p>
            <button onclick="editEvent(${event.id})" class="btn-secondary">Edit Event</button>
            <button onclick="viewRegistrations(${event.id})" class="btn-secondary">View Registrations (${event.reg_count})</button>
        </div>
    `).join('');
}

async function loadStudentsAdmin() {
    const students = await apiCall('students');
    document.getElementById('students-list').innerHTML = students.map(s => `<div class="card"><h3>${s.name}</h3></div>`).join('');
}

function toggleCreateForm(editData = null) {
    const form = document.getElementById('create-form');
    form.style.display = form.style.display === 'none' ? 'block' : 'none';
    if (editData) {
        document.getElementById('name').value = editData.name;
        document.getElementById('description').value = editData.description;
        document.getElementById('type').value = editData.type;
        document.getElementById('college_id').value = editData.college_id;
        document.getElementById('date').value = editData.date;
        document.getElementById('time').value = editData.time;
        document.getElementById('location').value = editData.location;
        document.getElementById('capacity').value = editData.capacity;
        form.querySelector('button').onclick = () => updateEvent(editData.id);
    } else {
        form.querySelectorAll('input').forEach(input => input.value = '');
        form.querySelector('button').onclick = createEvent;
    }
}

async function createEvent() {
    const body = {
        name: document.getElementById('name').value,
        description: document.getElementById('description').value,
        type: document.getElementById('type').value,
        college_id: parseInt(document.getElementById('college_id').value),
        date: document.getElementById('date').value,
        time: document.getElementById('time').value,
        location: document.getElementById('location').value,
        capacity: parseInt(document.getElementById('capacity').value)
    };
    try {
        await apiCall('create_event', 'POST', body);
        alert('Event created!');
        toggleCreateForm();
        loadDashboard();
    } catch (e) { alert(e); }
}

async function editEvent(id) {
    const events = await apiCall('events');
    const event = events.find(e => e.id === id);
    toggleCreateForm(event);
}

async function updateEvent(id) {
    const body = {
        id,
        name: document.getElementById('name').value,
        description: document.getElementById('description').value,
        type: document.getElementById('type').value,
        college_id: parseInt(document.getElementById('college_id').value),
        date: document.getElementById('date').value,
        time: document.getElementById('time').value,
        location: document.getElementById('location').value,
        capacity: parseInt(document.getElementById('capacity').value)
    };
    await apiCall('update_event', 'PUT', body);
    alert('Updated!');
    toggleCreateForm();
    loadDashboard();
}

async function viewRegistrations(event_id) {
    const regs = await apiCall(`registrations/${event_id}`);
    const view = document.getElementById('registrations-view');
    view.style.display = 'block';
    document.getElementById('all-regs-list').innerHTML = regs.map(s => `<div>${s.name}</div>`).join('') + `
        <h4>Add Registration</h4>
        <select id="add-student-select"></select>
        <button onclick="addRegistration(${event_id})" class="btn-primary">Add</button>
    `;
    const students = await apiCall('students');
    document.getElementById('add-student-select').innerHTML = students.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
}

async function addRegistration(event_id) {
    const student_id = parseInt(document.getElementById('add-student-select').value);
    await registerStudent(student_id, event_id);
    viewRegistrations(event_id);
}

async function loadAllRegistrations() {
    const totalRegs = await apiCall('total_registrations_all');
    alert(`Total Registrations: ${totalRegs.total}`);
}

async function generateReports() {
    const [popularity, topStudents] = await Promise.all([
        apiCall('event_popularity'),
        apiCall('top_active_students')
    ]);
    document.getElementById('reports-section').style.display = 'block';
    document.getElementById('reports-output').innerHTML = `
        <h4>Event Popularity</h4>
        ${popularity.map(p => `<p>${p[0]}: ${p[1]} regs</p>`).join('')}
        <h4>Top 3 Students</h4>
        ${topStudents.map(s => `<p>${s[0]}: ${s[1]} attended</p>`).join('')}
    `;
}

function loadTypeDistribution() {
    const ctx = document.getElementById('typeChart').getContext('2d');
    apiCall('event_types_distribution').then(data => {
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.map(d => d[0]),
                datasets: [{
                    data: data.map(d => d[1]),
                    backgroundColor: ['#6b48ff', '#a770ef', '#ff6b6b']
                }]
            }
        });
    });
}

// Placeholder for attendance/feedback (implement with API calls)
function markAttendanceForReg(regId) { alert(`Mark attendance for reg ${regId}`); }
function addFeedbackForReg(regId) { alert(`Add feedback for reg ${regId}`); }

document.addEventListener('DOMContentLoaded', () => {
    switchRole('student');
});