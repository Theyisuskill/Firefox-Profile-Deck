const NATIVE_APP = "firefox_profile_switcher_host";

// Elementos de la UI
const profilesListDiv = document.getElementById('profiles-list');
const manageProfilesBtn = document.getElementById('manage-profiles-btn');

// Al hacer clic en "Gestionar Perfiles", abre la página nativa de Firefox
manageProfilesBtn.addEventListener('click', () => {
    browser.tabs.create({
        url: "about:profiles"
    });
    window.close(); // Cierra el popup después de abrir la pestaña
});

// Al cargar el popup, inmediatamente carga la lista de perfiles
document.addEventListener('DOMContentLoaded', loadProfiles);

function loadProfiles() {
    profilesListDiv.innerHTML = '<div class="loading">Cargando perfiles...</div>';
    
    try {
        const port = browser.runtime.connectNative(NATIVE_APP);
        port.postMessage({ command: "list_profiles" });

        port.onMessage.addListener((response) => {
            profilesListDiv.innerHTML = ""; // Limpiar

            if (response && response.error) {
                profilesListDiv.innerHTML = `<div class="error">Error: ${response.error}</div>`;
                return;
            }

            if (Array.isArray(response) && response.length > 0) {
                response.forEach(profileData => {
                    const row = document.createElement('div');
                    row.className = 'profile-row';

                    const nameSpan = document.createElement('span');
                    nameSpan.className = 'profile-name';
                    nameSpan.textContent = profileData.name;
                    row.appendChild(nameSpan);

                    const launchBtn = document.createElement('button');
                    launchBtn.textContent = 'Abrir';
                    launchBtn.className = 'launch-btn';
                    launchBtn.addEventListener('click', () => {
                        launchProfile(profileData.name);
                    });
                    row.appendChild(launchBtn);

                    profilesListDiv.appendChild(row);
                });
            } else {
                profilesListDiv.innerHTML = '<div class="empty">No se encontraron perfiles.</div>';
            }
        });

        port.onDisconnect.addListener(() => {
            if (browser.runtime.lastError) {
                profilesListDiv.innerHTML = '<div class="error">Error de conexión con la app nativa.</div>';
            }
        });

    } catch (e) {
        profilesListDiv.innerHTML = '<div class="error">Error de conexión con la app nativa.</div>';
    }
}

function launchProfile(profileName) {
    const launchPort = browser.runtime.connectNative(NATIVE_APP);
    launchPort.postMessage({ command: "launch_profile", name: profileName });
    window.close();
}