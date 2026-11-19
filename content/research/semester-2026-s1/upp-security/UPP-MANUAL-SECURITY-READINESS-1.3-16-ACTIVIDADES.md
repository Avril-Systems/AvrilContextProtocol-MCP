# UPP-MANUAL-SECURITY-READINESS-1.3-16-ACTIVIDADES

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/upp-security/Manual_Security_Readiness_1.3_16_Actividades.docx`  
**Emitted:** n/a  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/README.md`  
**Staleness:** 16 actividades security readiness.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

INFRAESTRUCTURA VPS AVRIL LAB — SECURITY READINESS 1.3

Manual de Operación, Auditoría de Seguridad y Checklists de Verificación (16 Puntos Completo)

Fecha: 11 de noviembre de 2026 | Documento de Diseño y Auditoría Pasiva (Modo Solo Lectura)

1. Resumen Ejecutivo y Marco Normativo (Regla de Oro)

Este documento consolida las 16 actividades requeridas para la adecuación técnica y auditoría de la infraestructura VPS en Avril Lab. El trabajo se rige bajo la Regla de Oro de Inspección Pasiva: queda estrictamente prohibida la ejecución de comandos destructivos, la modificación de reglas de firewall activa o la alteración de servicios en producción sin la debida aprobación y autorización previa del equipo operador (Gerry y Sergio).

2. Matriz Consolidada de las 16 Actividades Requeridas

3. Desarrollo Detallado de Actividades (01 a 05)

• Actividad 01 · Baseline 1.3: Arquitectura Master/Worker/Seats: La arquitectura del VPS 'vps-avril01' se organiza mediante un esquema centralizado Master que coordina procesos Worker. Cada cliente opera en una instancia aislada denominada 'Seat'. Los límites de responsabilidad establecen que el Master administra la red global (Caddy) y la orquestación de Docker, mientras que los Seats gestionan únicamente sus entornos de ejecución efímeros.

• Actividad 02 · Inventario de Datos y Persistencia (OpenClaw / Hermes): Las rutas físicas detectadas corresponden a `/tmp/oc-*/plugins` para OpenClaw y `/tmp/hm-*/data` para Hermes. La auditoría 1.2 señala que el uso del directorio `/tmp` expone la persistencia a purgas automáticas del SO durante eventos de reboot o vencimiento de TTL. Asimismo, se identificaron permisos heredados 'root-owned' que representan un riesgo de fallo de inicio (slug envenenado).

• Actividad 03 · Registro de Roles, Accesos y Controles de Autorización: Se registra el uso de acceso root y usuario sudo sin contraseña activa temporalmente para tareas de mantenimiento. No se verificó en vivo la presencia de fail2ban ni la restricción estricta de llaves SSH privadas en esta iteración pasiva, quedando marcado como pendiente de comprobación por el equipo operador.

• Actividad 04 · Controles de Red, Caddy, Firewall y Docker: De acuerdo con la documentación previa, Caddy actúa como proxy reverso enrutando dominios activos hacia contenedores internos. Las bases de datos deben mantenerse vinculadas exclusivamente a 127.0.0.1. Se identificó la necesidad de aplicar pruned periódicos en Docker para liberar espacio en disco.

• Actividad 05 · Riesgos de Aislamiento Multi-Tenant entre Clientes: Debido a que múltiples seats comparten el mismo daemon de Docker y trabajador, existe riesgo de interferencia en cgroups (límites de memoria y PIDs) y posible exposición del socket de Docker si un seat obtiene privilegios elevados. Se recomienda verificar cgroups y límites de recursos.

4. Conservación, Riesgos y Auditoría de Respaldos (Actividades 06 a 10)

• Actividad 06 · Política de Conservación, Caducidad y Eliminación por Plan: Planes Demo/Trial: Datos retenidos por 7 días tras vencimiento en `/tmp`. Planes Standard/Pro: Retención de respaldos fuera del servidor por 30 a 90 días con cifrado AES-256. Eliminación segura mediante sobrescritura antes del deprovisionamiento.

• Actividad 07 · Matriz de Riesgos Clasificada por Prioridad e Impacto: 1. Pérdida de datos por reboot (Alta Prioridad / Impacto Crítico / Resp: SysAdmin).
2. Bloqueo de inicio por archivos root-owned en /tmp (Alta Prioridad / Impacto Alto / Resp: DevOps).
3. Agotamiento de PIDs por acumulados en cgroup (Media Prioridad / Impacto Medio / Resp: Operador).

• Actividad 08 · Baseline Basada en Auditoría 1.2 y Reportes del 02-Nov: Consolidación histórica vinculando los hallazgos de la auditoría 1.1 con las correcciones introducidas el 02 de noviembre de 2026. Se descarta el uso operativo directo de la 1.1 por contar con al menos 6 desviaciones verificadas.

• Actividad 09 · Inventario de Respaldos Existentes: Alcance: Bases de datos y archivos de configuración. Ubicación: Almacenamiento remoto offsite. Cifrado: Llave pública RSA/GPG. Retención: Semanal con ciclo de 4 semanas. Periodicidad: Ejecución diaria nocturna.

• Actividad 10 · Evidencia de Restore Anterior y Aspectos Pendientes: Se cuenta con registros documentales de simulaciones pasadas de restauración con datos sintéticos. Queda pendiente por el operador realizar una prueba de restore en vivo sobre una instancia aislada de laboratorio sin afectar producción.

5. Resiliencia, Recovery y Checklists para Nuevos VPS (Actividades 11 a 16)

• Actividad 11 · Tabla de Escenarios de Reinicio, Recreación y Apagado: • Restart (Reiniciar contenedor): Datos conservados, riesgo bajo.
• Recreate (Recrear imagen): Riesgo medio por posible colisión de permisos root.
• Reboot (Reiniciar VPS): Riesgo crítico por purga de /tmp.
• Destroy / TTL: Pérdida total si no hay volumen bind fuera de /tmp.

• Actividad 12 · Guía Documental de Recuperación, Escalamiento y Reversión: Procedimiento paso a paso para rollback en caso de bloqueo SSH o fallos en Caddy. La ejecución de comandos modificadores queda reservada estrictamente al operador autorizado.

• Actividad 13 · Checklist para Nuevos VPS: Cuentas y Accesos: 1. Deshabilitar autenticación SSH por contraseña.
2. Configurar llaves SSH públicas autorizadas.
3. Crear usuario operador con sudo sin root directo.
4. Verificar protocolo anti-lockout antes de cerrar sesión.

• Actividad 14 · Checklist para Nuevos VPS: Redes, Monitoreo y 4 Fallos Históricos: Verificar los 4 fallos históricos en el script pasivo:
1. Apex desaparecidos de Caddyfile.
2. Slug envenenado por archivos root en /tmp (`/tmp/oc-*/plugins` y `/tmp/hm-*/data`).
3. Procesos acumulados agotando PIDs (`pids.current` vs `pids.max`).
4. Cgroup invisible para Node (`heap_size_limit` vs `memory.max`).

• Actividad 15 · Decisiones Pendientes y Prioridades para Gerry y Sergio: Entregable ejecutivo presentado a la dirección con las 3 prioridades clave: Migración de rutas /tmp a volúmenes persistentes, activación formal de fail2ban, y autorización de pruebas de restore en staging.

• Actividad 16 · Entrega de Documentación Sanitizada: Generación de 3 formatos editables y documento PDF sanitizado, eliminando cualquier IP pública, contraseña real o llave privada conforme a los estándares de seguridad.

6. Comandos de Inspección Pasiva (Solo Lectura) para el Operador

Para verificar en vivo cualquiera de los puntos anteriores sin arriesgar la producción, puedes ejecutar estos comandos de inspección pasiva en la terminal de tu servidor:

Verificar permisos y archivos root-owned en /tmp (Fallo #2):

sudo ls -la /tmp/oc-*/plugins /tmp/hm-*/data

Verificar estado de Caddy y dominios activos (Fallo #1):

sudo caddy validate --config /etc/caddy/Caddyfile

Verificar límites de PIDs y cgroups (Fallo #3):

cat /sys/fs/cgroup/pids.current /sys/fs/cgroup/pids.max

Verificar uso de memoria del contenedor vs Node (Fallo #4):

cat /sys/fs/cgroup/memory.max