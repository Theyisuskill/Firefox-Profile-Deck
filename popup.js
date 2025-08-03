const NATIVE_APP = "firefox_profile_switcher_host";

// DOM Elements
const profilesListDiv = document.getElementById('profiles-list');
const createBtn = document.getElementById('create-btn');
const dialog = document.getElementById('profile-dialog');
const dialogTitle = document.getElementById('dialog-title');
const profileForm = document.getElementById('profile-form');
const profileNameInput = document.getElementById('profile-name-input');
const profileOldNameInput = document.getElementById('profile-old-name-input');
const dialogCancelBtn = document.getElementById('dialog-cancel-btn');

// --- Event Listeners ---
document.addEventListener('DOMContentLoaded', loadProfiles);
createBtn.addEventListener('click', () => openDialog('create'));
dialogCancelBtn.addEventListener('click', () => dialog.close());
profileForm.addEventListener('submit', handleFormSubmit);
profilesListDiv.addEventListener('click', handleListClick); // Event Delegation

// --- Functions ---
function sendMessage(message) {
    try {
        const port = browser.runtime.connectNative(NATIVE_APP);
        port.postMessage(message);
        port.onMessage.addListener(response => {
            if (response && response.error) {
                alert(`Error: ${response.error}`);
            }
            // Siempre recargamos la lista para ver los cambios
            loadProfiles();
        });
    } catch (e) {
        alert("Error de conexión con el gestor de perfiles. Asegúrate de que está instalado.");
    }
}

function loadProfiles() {
    const port = browser.runtime.connectNative(NATIVE_APP);
    port.postMessage({ command: 'list_profiles' });
    port.onMessage.addListener(renderProfiles);
}

function renderProfiles(profiles) {
    profilesListDiv.innerHTML = '';
    if (!profiles || profiles.length === 0) {
        profilesListDiv.innerHTML = '<p style="padding: 10px; text-align: center;">No hay perfiles. ¡Crea uno nuevo!</p>';
        return;
    }
    profiles.forEach(profile => {
        const row = document.createElement('div');
        row.className = 'profile-row';
        row.innerHTML = `
            <span class="profile-name">${profile.name}</span>
            <div class="profile-actions">
                <button class="btn-primary open-btn" data-path="${profile.path}">Abrir</button>
                <button class="btn-secondary rename-btn" data-name="${profile.name}">Renombrar</button>
                <button class="btn-danger delete-btn" data-name="${profile.name}" data-path="${profile.path}">Eliminar</button>
            </div>
        `;
        profilesListDiv.appendChild(row);
    });
}

function handleListClick(e) {
    const target = e.target;
    if (target.classList.contains('open-btn')) {
        const port = browser.runtime.connectNative(NATIVE_APP);
        port.postMessage({ command: "launch_profile", path: target.dataset.path });
        window.close();
    } else if (target.classList.contains('rename-btn')) {
        openDialog('rename', target.dataset.name);
    } else if (target.classList.contains('delete-btn')) {
        if (confirm(`¿Estás SEGURO de eliminar el perfil "${target.dataset.name}"?\n\nTODOS SUS DATOS (contraseñas, marcadores, etc.) SE BORRARÁN PARA SIEMPRE.`)) {
            sendMessage({ command: 'delete_profile', name: target.dataset.name, path: target.dataset.path });
        }
    }
}

function handleFormSubmit(e) {
    e.preventDefault();
    const action = dialog.dataset.action;
    const newName = profileNameInput.value.trim();
    if (!newName) return;

    if (action === 'create') {
        sendMessage({ command: 'create_profile', name: newName });
    } else if (action === 'rename') {
        sendMessage({ command: 'rename_profile', oldName: profileOldNameInput.value, newName });
    }
    dialog.close();
}

function openDialog(action, name = '') {
    dialog.dataset.action = action;
    profileNameInput.value = name;
    profileOldNameInput.value = name;
    dialogTitle.textContent = action === 'create' ? 'Crear Nuevo Perfil' : 'Renombrar Perfil';
    dialog.showModal();
    profileNameInput.focus();
}