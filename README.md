# Multithreaded Secure Server (SHA-256)

Este proyecto implementa un servidor multihilos seguro y de alto rendimiento, diseñado para gestionar múltiples conexiones simultáneas e independientes mediante sockets TCP. Es completamente compatible con clientes de terminal avanzados como **Termius**.

## ⚙️ Arquitectura del Proyecto

El código está organizado en los siguientes módulos independientes:
* **`server.py`**: El núcleo del proyecto. Gestiona el socket del servidor, la escucha de puertos y la asignación de hilos independientes por cada cliente conectado.
* **`database.py`**: Administra el almacenamiento persistente o la verificación de registros de las conexiones.
* **`generador.py`**: Encargado de la lógica criptográfica, procesamiento de hashes SHA-256 y/o generación de tokens de seguridad.

## 🔒 Características de Seguridad y Concurrencia
* **Manejo Multihilos:** Capacidad para atender múltiples terminales activas de manera concurrente sin bloquear el flujo principal.
* **Integridad SHA-256:** Implementación de hashing robusto para validar credenciales o asegurar la integridad de los datos transmitidos.
* **Compatibilidad remota:** Optimizado para interactuar de forma nativa con entornos SSH/TCP desde Termius.

## 🚀 Instalación y Uso

1. Clona este repositorio en tu máquina local:
   ```bash
   git clone [https://github.com/TadeoPro10/multithreaded-secure-server.git](https://github.com/TadeoPro10/multithreaded-secure-server.git)
