#!/usr/bin/env python3
import sys
import json
import struct
import subprocess
import os
import configparser
import shutil # Para eliminar carpetas de forma segura

# --- Funciones de Comunicación (Estándar y Robustas) ---
def get_message():
    raw_length = sys.stdin.buffer.read(4)
    if not raw_length: sys.exit(0)
    message_length = struct.unpack('@I', raw_length)[0]
    message = sys.stdin.buffer.read(message_length).decode('utf-8')
    return json.loads(message)

def send_message(message_content):
    encoded = json.dumps(message_content).encode('utf-8')
    sys.stdout.buffer.write(struct.pack('@I', len(encoded)))
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()

# --- Núcleo de la Lógica de Perfiles ---

PROFILES_INI_PATH = os.path.expanduser("~/.mozilla/firefox/profiles.ini")
PROFILES_DIR = os.path.dirname(PROFILES_INI_PATH)

def get_profile_data():
    """Lee profiles.ini y devuelve una lista de objetos, cada uno con nombre y ruta absoluta."""
    profiles_dir = os.path.expanduser("~/.mozilla/firefox")
    if not os.path.isdir(profiles_dir): return []

    profiles = []
    for item_name in os.listdir(profiles_dir):
        item_path = os.path.join(profiles_dir, item_name)
        # Un perfil de Firefox válido siempre tiene un archivo 'prefs.js' dentro.
        # Esta es la forma más segura de identificar una carpeta de perfil.
        prefs_file_path = os.path.join(item_path, 'prefs.js')
        
        if os.path.isdir(item_path) and os.path.exists(prefs_file_path):
            # Ahora necesitamos un "nombre amigable".
            # A menudo, el nombre está después del punto en la carpeta. Ej: v8dgjcy7.jesus -> jesus
            # Si no hay punto, usamos el nombre completo de la carpeta.
            parts = item_name.split('.', 1)
            friendly_name = parts[1] if len(parts) > 1 else item_name
            
            profiles.append({
                "name": friendly_name,
                "path": item_path # La ruta absoluta que necesitamos para lanzar
            })
            
    return profiles

def launch_profile(profile_path):
    """Lanza una nueva instancia de Firefox de forma aislada y robusta."""
    env = os.environ.copy()
    env["_MOZ_NO_REMOTE"] = "1"
    command = ["firefox", "--profile", profile_path, "--new-instance"]
    subprocess.Popen(command, env=env)

def create_profile(profile_name):
    """Usa el propio comando de Firefox para crear un perfil de forma segura."""
    try:
        # Usamos capture_output para evitar que el comando imprima en nuestra consola
        subprocess.run(["firefox", "--create-profile", profile_name], check=True, capture_output=True)
        return {"status": "success"}
    except Exception as e:
        return {"error": f"Error al crear el perfil: {e}"}

def rename_profile(old_name, new_name):
    """Edita directamente profiles.ini para renombrar un perfil."""
    config = configparser.ConfigParser(strict=False)
    config.read(PROFILES_INI_PATH)
    # Validar que el nuevo nombre no esté en uso
    for s in config.sections():
        if config.has_option(s, "Name") and config.get(s, "Name") == new_name:
            return {"error": f"El nombre '{new_name}' ya está en uso."}
    # Encontrar y renombrar
    for section in config.sections():
        if config.has_option(section, "Name") and config.get(section, "Name") == old_name:
            config.set(section, "Name", new_name)
            with open(PROFILES_INI_PATH, 'w') as f:
                config.write(f)
            return {"status": "success"}
    return {"error": f"No se encontró el perfil '{old_name}'."}

def delete_profile(profile_name, profile_path):
    """Elimina un perfil del .ini y BORRA PERMANENTEMENTE su carpeta de datos."""
    config = configparser.ConfigParser(strict=False)
    config.read(PROFILES_INI_PATH)
    section_to_remove = None
    for section in config.sections():
        if config.has_option(section, "Name") and config.get(section, "Name") == profile_name:
            section_to_remove = section
            break
    if section_to_remove:
        config.remove_section(section_to_remove)
        with open(PROFILES_INI_PATH, 'w') as f:
            config.write(f)
        # ¡Acción destructiva! Elimina el árbol de directorios del perfil.
        if os.path.exists(profile_path):
            shutil.rmtree(profile_path)
        return {"status": "success"}
    return {"error": f"No se encontró el perfil '{profile_name}'."}

# --- Bucle Principal del Servidor ---
def main():
    while True:
        try:
            msg = get_message()
            cmd = msg.get("command")
            response = {}
            if cmd == "list_profiles": response = get_profile_data()
            elif cmd == "launch_profile": launch_profile(msg.get("path")); continue
            elif cmd == "create_profile": response = create_profile(msg.get("name"))
            elif cmd == "rename_profile": response = rename_profile(msg.get("oldName"), msg.get("newName"))
            elif cmd == "delete_profile": response = delete_profile(msg.get("name"), msg.get("path"))
            else: response = {"error": "Comando desconocido"}
            send_message(response)
        except Exception as e:
            send_message({"error": str(e)})

if __name__ == "__main__":
    main()