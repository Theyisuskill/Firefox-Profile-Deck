#!/usr/bin/env python3
import sys
import json
import struct
import subprocess
import os
import configparser

def get_message():
    raw_length = sys.stdin.buffer.read(4)
    if len(raw_length) == 0:
        sys.exit(0)
    message_length = struct.unpack('I', raw_length)[0]
    message = sys.stdin.buffer.read(message_length).decode('utf-8')
    return json.loads(message)

def send_message(message_content):
    encoded = json.dumps(message_content).encode('utf-8')
    sys.stdout.buffer.write(struct.pack('I', len(encoded)))
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()

def get_firefox_profiles():
    profiles_ini = os.path.expanduser("~/.mozilla/firefox/profiles.ini")
    if not os.path.exists(profiles_ini):
        return []
    
    config = configparser.ConfigParser(strict=False)
    config.read(profiles_ini)
    profiles = []
    
    for section in config.sections():
        if section.startswith("Profile"):
            name = config.get(section, "Name", fallback=None)
            path = config.get(section, "Path", fallback=None)
            is_relative = config.get(section, "IsRelative", fallback="1") == "1"
            
            if name and path:
                # Construir la ruta completa del perfil
                if is_relative:
                    full_path = os.path.join(os.path.expanduser("~/.mozilla/firefox"), path)
                else:
                    full_path = path
                
                profiles.append({
                    "name": name,
                    "path": full_path
                })
    
    return profiles

def launch_firefox_profile(profile_name):
    """
    Lanza Firefox con el perfil especificado por nombre.
    """
    env = os.environ.copy()
    env["_MOZ_NO_REMOTE"] = "1"
    
    command = [
        "firefox",
        "-P", profile_name,
        "--new-instance"
    ]
    
    subprocess.Popen(command, env=env)


def main():
    try:
        msg = get_message()
        cmd = msg.get("command")

        if cmd == "list_profiles":
            profiles = get_firefox_profiles()
            send_message(profiles)
        elif cmd == "launch_profile":
            profile_name = msg.get("name")
            if profile_name:
                launch_firefox_profile(profile_name)
                send_message({"status": "launched"})
            else:
                send_message({"error": "No se proporcionó nombre de perfil"})
        else:
            send_message({"error": f"Comando desconocido: {cmd}"})

    except Exception as e:
        send_message({"error": str(e)})

if __name__ == "__main__":
    main()

