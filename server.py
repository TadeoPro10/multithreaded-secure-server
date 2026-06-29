import socket
import threading
import psutil
import logging
import ctypes
import os
import subprocess
import hashlib  
from database import MyDatabase

# --- CONFIGURACIÓN DE LOGS ---
logging.basicConfig(
    filename='acceso.log', 
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s', 
    datefmt='%Y-%m-%d %H:%M:%S'
)

# --- ESTILOS Y CONFIGURACIÓN ---
VERDE, AZUL, ROJO, AMARILLO, CYAN, RESET, BLANCO_B = "\033[0,32m", "\033[0,34m", "\033[0,31m", "\033[1,33m", "\033[0,36m", "\033[0,0m", "\033[1,37m"

# HASH de la contraseña "Tics2026"
HASH_PASSWORD_CORRECTO = "b8f4fba0c8a5bc7ba0fec41e8d3b83ecbf3c2caa5602f3303b11c8c9a43b2ab3"

# --- FIREWALL: LISTA BLANCA DE IPs AUTORIZADAS ---
IPS_PERMITIDAS = ["20.3.40.14", "192.168.1.72", "20.3.40.18"] 

db = MyDatabase()
db_lock = threading.Lock()
lock_contador = threading.Lock()
clientes_activos = 0

def imprimir_tabla_datos():
    with db_lock:
        datos = db._read()
    print(f"\n{AZUL}┌" + "─"*25 + "┬" + "─"*25 + "┐")
    print(f"│ {BLANCO_B}{'LLAVE':^23} {AZUL}│ {BLANCO_B}{'VALOR':^23} {AZUL}│")
    print("├" + "─"*25 + "┼" + "─"*25 + "┤")
    if not datos:
        print(f"│ {ROJO}{'BBDD VACÍA':^49} {AZUL}│")
    else:
        for llave, valor in datos.items():
            print(f"│ {AMARILLO}{str(llave)[:20]:^23} {AZUL}│ {VERDE}{str(valor)[:20]:^23} {AZUL}│")
    print("└" + "─"*25 + "┴" + "─"*25 + "┘" + RESET + "\n")

def manejar_cliente(client_socket, addr):
    global clientes_activos
    ip_cliente = addr[0]

    # --- CONTROL DE ACCESO PERIMETRAL: FIREWALL LÓGICO ---
    if ip_cliente not in IPS_PERMITIDAS:
        logging.critical(f"FIREWALL: Conexión RECHAZADA desde la IP no autorizada: {ip_cliente}")
        print(f"{ROJO}[!] FIREWALL: Bloqueada conexión sospechosa desde {ip_cliente}{RESET}")
        
        try:
            client_socket.send(f"{ROJO}ERROR 403: Acceso denegado por políticas de Firewall de Red.\r\n{RESET}".encode('utf-8'))
        except:
            pass
        client_socket.close()
        return 

    # Si pasa el Firewall, se registra el evento en el log
    logging.info(f"CONEXIÓN ENTRANTE (PERMITIDA POR FIREWALL): Desde {addr}")
    
    # --- FASE 1: LOGIN SEGURO CON HASH ---
    client_socket.send(f"{CYAN}--- SERVIDOR TICS (ENCRYPTED) ---\r\nPASSWORD: {RESET}".encode())
    
    intentos, autenticado, buffer_auth = 0, False, ""
    while intentos < 3:
        try:
            raw_data = client_socket.recv(1024)
            if not raw_data: break
            buffer_auth += raw_data.decode('utf-8', errors='ignore')
            
            if "\n" in buffer_auth or "\r" in buffer_auth:
                pwd_ingresada = buffer_auth.strip()
                buffer_auth = ""

                # Verificación mediante Hash SHA-256
                hash_intento = hashlib.sha256(pwd_ingresada.encode()).hexdigest()

                if hash_intento == HASH_PASSWORD_CORRECTO:
                    autenticado = True
                    logging.info(f"LOGIN EXITOSO: {addr}")
                    client_socket.send(f"\r\n{VERDE}[OK] Acceso Concedido.{RESET}\r\n> ".encode())
                    break
                else:
                    intentos += 1
                    logging.warning(f"LOGIN FALLIDO: Intento {intentos} desde {addr}")
                    client_socket.send(f"\r\n{ROJO}[ERROR] Clave incorrecta. Intentos: {3-intentos}\r\nPASSWORD: {RESET}".encode())
        except: break

    # === RESPUESTA AUTOMÁTICA A INCIDENTES: ALERTA DE INTRUSO EN PANTALLA ===
    if not autenticado:
        ip_intruso = addr[0]
        # 1. Registro forense en el Log
        logging.critical(f"MITIGACIÓN: Intruso bloqueado tras 3 intentos fallidos desde la IP: {ip_intruso}")
        print(f"{ROJO}[!] ALERTA CRÍTICA: Intruso expulsado desde {ip_intruso}{RESET}")
        
        # 2. Comando PowerShell para disparar la interfaz visual nativa de Windows
        mensaje_alerta = f"Ataque de fuerza bruta detectado de forma automatica.\\n\\nIP del Intruso: {ip_intruso}\\n\\nEl socket de red ha sido destruido por seguridad."
        ps_cmd = f"powershell -Command \"Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.Interaction]::MsgBox('{mensaje_alerta}', 'Critical,OKOnly', 'SISTEMA DE MITIGACIÓN TICS')\""
        
        # Se ejecuta de forma asíncrona para no congelar hilos principales del servidor
        subprocess.Popen(ps_cmd, shell=True)
        
        # 3. Cierre definitivo de la conexión
        client_socket.close()
        return

    # --- FASE 2: TERMINAL DE CONTROL ---
    with lock_contador: clientes_activos += 1
    buffer = ""
    
    while True:
        try:
            raw_data = client_socket.recv(1024)
            if not raw_data: break
            buffer += raw_data.decode('utf-8', errors='ignore')
            
            if "\n" in buffer or "\r" in buffer:
                partes_buffer = buffer.replace('\r', '\n').split('\n')
                linea = partes_buffer[0].strip()
                buffer = "\n".join(partes_buffer[1:])

                if not linea: continue
                
                logging.info(f"COMANDO: {addr} -> '{linea}'")
                
                parts = linea.split(maxsplit=2)
                cmd = parts[0].upper()
                respuesta = ""

                if cmd == "EXIT": break
                
                elif cmd == "BLOQUEAR":
                    ctypes.windll.user32.LockWorkStation()
                    respuesta = "INFO: Estación de trabajo bloqueada."
                
                elif cmd == "OFF":
                    os.system("shutdown /s /t 60")
                    respuesta = "AVISO: Apagado programado en 60 segundos."
                
                elif cmd == "ALERTA" and len(parts) >= 2:
                    mensaje = linea[7:].strip()
                    ps_cmd = f"powershell -Command \"Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.Interaction]::MsgBox('{mensaje}', 'OKOnly', 'Alerta Remota TICS')\""
                    subprocess.Popen(ps_cmd, shell=True)
                    respuesta = f"INFO: Alerta enviada: {mensaje}"

                elif cmd == "STATS":
                    with db_lock: total_llaves = len(db._read())
                    cpu = psutil.cpu_percent(interval=0.1)
                    ram = psutil.virtual_memory().percent
                    respuesta = (f"\r\n[ STATS ]\r\n"
                                 f" 👤 Usuarios: {clientes_activos}\r\n"
                                 f" 📂 Registros: {total_llaves}\r\n"
                                 f" ⚙️ CPU: {cpu}%\r\n"
                                 f" 🧠 RAM: {ram}%")

                elif cmd == "SET" and len(parts) == 3:
                    with db_lock: respuesta = db.guardar(parts[1], parts[2])
                    imprimir_tabla_datos()
                
                elif cmd == "GET" and len(parts) == 2:
                    with db_lock: respuesta = db.obtener(parts[1])
                
                else:
                    respuesta = f"ERROR: Comando no reconocido o incompleto."

                client_socket.send(f"{respuesta}\r\n\r\n> ".encode('utf-8'))

        except Exception as e:
            logging.error(f"Error con {addr}: {e}")
            break

    with lock_contador: clientes_activos -= 1
    client_socket.close()
    logging.info(f"DESCONEXIÓN: {addr}")

# --- ARRANQUE ---
HOST, PORT = '0.0.0.0', 5000
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

try:
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"{CYAN}[*] SERVIDOR DE SEGURIDAD TOTAL INICIADO EN PUERTO {PORT}{RESET}")
    imprimir_tabla_datos()

    while True:
        client, addr = server.accept()
        threading.Thread(target=manejar_cliente, args=(client, addr)).start()

except KeyboardInterrupt:
    print(f"\n{ROJO}[!] Apagando servidor...{RESET}")
finally:
    server.close()