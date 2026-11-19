# UPP-MANUAL-SECURITY-READINESS-1.2-AVRIL-LAB

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/upp-security/Manual_Security_Readiness_1.2_AvrilLab.docx`  
**Emitted:** n/a  
**Namespace intent:** research (entregable equipo S1 2026)  
**Lab SoT:** `docs/specs/README.md`  
**Staleness:** Formación UPP G2; no bloquea Contabo/Lab runtime.

---

## Contenido (extracción automática — revisar PDF/DOCX para tablas)

MANUAL OPERATIVO Y ESTRATÉGICO
SECURITY READINESS 1.2

Infraestructura VPS Avril Lab — Ciclo 2 (27–30 de octubre de 2026)

1. Introducción y Marco Operativo

Este manual define el procedimiento y los estándares técnicos para ejecutar el Ciclo 2 de adecuación en la infraestructura VPS de Avril Lab. El objetivo principal es preparar el entorno técnico para soportar clientes reales, tomando como punto de partida los hallazgos del informe VPS 1.1 y consolidando la arquitectura hacia la versión Security Readiness 1.2.

Límites Estrictos y Reglas de Seguridad (Regla de Oro)

ATENCIÓN: El presente trabajo es estrictamente de diseño, auditoría documental e investigación metodológica. Queda rotundamente prohibido:

Ejecutar comandos destructivos o modificadores directamente sobre el VPS o entorno de producción.

Modificar reglas de Firewall, configuraciones activas de SSH o Docker sin autorización escrita previa.

Publicar nombres de usuario, direcciones IP reales, claves privadas o rutas de producción en Trello o repositorios públicos.

2. Plan de Trabajo Detallado (Pasos a Realizar)

Paso 1: Matriz de Controles (Auditoría 1.1 a Readiness 1.2)

Se construirá una tabla analítica comparativa tomando como base el snapshot histórico del informe 1.1. Cada control debe clasificarse como: Verificado, No verificado o Pendiente, indicando la fecha de la última comprobación fehaciente y el nivel de riesgo.

Paso 2: Secuencia Segura de Refuerzo SSH

Diseñar teóricamente el protocolo de endurecimiento del servicio SSH. Debe incluir verificación previa de llaves públicas autorizadas, eliminación de autenticación por contraseña y un procedimiento anti-lockout (plan de rollback) para garantizar que el administrador no quede bloqueado del servidor.

Paso 3: Estrategia de Backup Offsite y Restauración

Definir qué volúmenes y bases de datos deben respaldarse fuera del servidor principal. Diseñar la simulación de restauración en un entorno aislado para comprobar la integridad de la información, utilizando únicamente datos sintéticos o anonimizados.

Paso 4: Análisis de Aislamiento Multi-Tenant (Seats / Docker)

Investigar la segregación técnica entre contenedores de distintos clientes. Evaluar la seguridad de las redes Docker, el acceso al socket del daemon, la gestión de secretos/variables de entorno y los límites explícitos de consumo de recursos (CPU y Memoria RAM).

Paso 5: Chequeos No Destructivos y Runbook de Incidentes

Desarrollar al menos 3 scripts o checklists de inspección pasiva (solo lectura) acompañados de su respectivo archivo README.md con resultados esperados. Adicionalmente, redactar un Runbook de respuesta rápida ante eventos o incidentes de seguridad.

3. Matriz de Entregables para Aceptación

4. Próximos Pasos y Handoff

Una vez completados los documentos de diseño y los scripts de prueba no destructivos, se realizará la entrega formal a Gerry y Sergio para su revisión. No se tomará ninguna acción técnica sobre la infraestructura de producción hasta contar con el visto bueno explícito de ambos responsables.