# STRESS-TEST-openclaw-infra

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/STRESS TEST EN INFRAESTRUCTURA OPENCLAW.pdf`  
**Emitted:** 2026-06-23  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/specs/lab-vps-capacity.md`  
**Staleness:** VPS 158.220.98.133; comparar con fleet Contabo actual.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

INFORME DE RENDIMIENTO TÉCNICO: STRESS TEST EN
INFRAESTRUCTURA OPENCLAW
METADATOS DEL EXPERIMENTO
Fecha de Ejecución: 23 de junio de 2026
Servidor VPS de Destino: 158.220.98.133 (Ubuntu, Orquestación Docker Compose)
Stack de Observabilidad Activo: Grafana Dashboard (Puerto 3005) + Prometheus +
cAdvisor + node_exporter
1. RESUMEN EJECUTIVO
Este informe técnico detalla la metodología, ejecución y resultados del análisis de estrés y rendimiento realizado sobre la
infraestructura contenerizada de OpenClaw dentro de la plataforma Avril. El objetivo principal de este benchmark fue
evaluar el comportamiento dinámico, la tasa de éxito y la eficiencia en el consumo de recursos locales (CPU, memoria
RAM working set, operaciones de entrada/salida de disco y rendimiento de red) de tres instancias independientes de
OpenClaw bajo un esquema de carga progresiva y concurrencia.
Las pruebas se diseñaron para mapear la capacidad operativa del servidor VPS ante pipelines de agentes complejos
(CEO interconectado con subagentes especializados). Los hallazgos revelan vectores cruciales sobre los límites de
concurrencia, degradación de rendimiento por contención de archivos de sesión y diferencias radicales en la resiliencia
algorítmica de los modelos de lenguaje utilizados (minimax-m2.7  frente a nemotron-3-super-120b-a12b ).
2. CONTEXTO Y CONFIGURACIÓN DEL ENTORNO
La infraestructura de pruebas se desplegó utilizando Docker Compose en un servidor VPS dedicado. Cada una de las tres
instancias principales de OpenClaw se configuró con un rol troncal de CEO corporativo acompañado de dos
departamentos o subagentes operativos (analisis  y redaccion ) encargados de ejecutar tareas locales intensivas y
razonamiento en cadena.
Tabla 1: Parámetros del Entorno de Pruebas y Arquitectura de Instancias
Parámetro / Componente Configuración Técnica Implementada
VPS de Destino 158.220.98.133 (Arquitectura basada en Linux Ubuntu)
Stack de Observabilidad Grafana + Prometheus + cAdvisor (Métricas de contenedores) + node_exporter (Host)
Instancia A (stress-oc-A) Contenedor principal orquestado con el modelo nvidia/minimaxai/minimax-m2.7
Instancia B (stress-oc-B) Contenedor principal orquestado con el modelo nvidia/minimaxai/minimax-m2.7
Instancia C (stress-oc-C) Contenedor principal orquestado con el modelo nvidia/nemotron-3-super-120b-
a12b
Subagentes por Instancia 2 Departamentos Activos: analisis  (Analyst) y redaccion  (Writer)
Ventana de Contexto (A y 
B)
196.6k contexto asignados
Ventana de Contexto (C) 262.1k contexto asignados (Modelo expandido Nemotron)
2.1. EJECUCIÓN DE API Y PROVISIONAMIENTO

Para el despliegue de los clusters, se realizaron peticiones POST al endpoint de gestión de compañías. La respuesta del
sistema confirmó la creación exitosa de las instancias y la generación de sus tokens maestros.
Instancia A (stress-oc-A) Comando:
Respuesta:
Instancia B (stress-oc-B) Comando:
curl -s -X POST http://158.220.98.133:3000/api/companies \
  -H "Content-Type: application/json" \
  -d '{
    "companyId": "stress-oc-A",
    "telegramToken": "8929199159:AAEK7PuMxVM05X_gpDMzvANdo2ETgy5wCPw",
    "plandeempresa": "Agente de pruebas para medicion de consumo de recursos locales. Instancia 
A.",
    "mainAgent": {
      "name": "Agente Principal A",
      "role": "ceo",
      "provider": "nvidia",
      "model": "nvidia/minimaxai/minimax-m2.7",
      "soul": "Eres un agente de pruebas encargado de ejecutar tareas locales intensivas. Coordinas 
a tus subagentes para resolver tareas de forma eficiente."
    },
    "departments": [
      { "name": "analisis", "role": "analyst", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" },
      { "name": "redaccion", "role": "writer", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" }
    ]
  }'
{"success":true,"companyId":"stress-oc-a","token":"stress-oc-a_master_token","url":"
[http://158.220.98.133:18891/#token=stress-oc-a_master_token]
(http://158.220.98.133:18891/#token=stress-oc-a_master_token)"}
curl -s -X POST http://158.220.98.133:3000/api/companies \
  -H "Content-Type: application/json" \
  -d '{
    "companyId": "stress-oc-B",
    "telegramToken": "8929199159:AAEK7PuMxVM05X_gpDMzvANdo2ETgy5wCPw",
    "plandeempresa": "Agente de pruebas para medicion de consumo de recursos locales. Instancia 
A.",
    "mainAgent": {
      "name": "Agente Principal A",
      "role": "ceo",
      "provider": "nvidia",
      "model": "nvidia/minimaxai/minimax-m2.7",
      "soul": "Eres un agente de pruebas encargado de ejecutar tareas locales intensivas. Coordinas 
a tus subagentes para resolver tareas de forma eficiente."
    },
    "departments": [
      { "name": "analisis", "role": "analyst", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" },
      { "name": "redaccion", "role": "writer", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" }

Respuesta:
Instancia C (stress-oc-C) Comando:
Respuesta:
3. CRONOLOGÍA DETALLADA DEL EXPERIMENTO
Para correlacionar las métricas de rendimiento extraídas de Grafana con los logs internos de las interacciones de los
agentes, se documentó con precisión cronológica cada hito del experimento. Las marcas de tiempo (timestamps) abarcan
un lapso consolidado de 3 horas.
Tabla 2: Línea de Tiempo y Registro de Eventos del Stress Test
Hora de 
Inicio
Hora de 
Finalización
Código de 
Fase
Descripción Completa del Evento / Hito Operativo
21:45:00 21:49:59 Fase 
Creación
Ejecución de comandos CURL para el aprovisionamiento y 
arranque de las 3 instancias.
    ]
  }'
{"success":true,"companyId":"stress-oc-b","token":"stress-oc-b_master_token","url":"
[http://158.220.98.133:18892/#token=stress-oc-b_master_token]
(http://158.220.98.133:18892/#token=stress-oc-b_master_token)"}
curl -s -X POST http://158.220.98.133:3000/api/companies \
  -H "Content-Type: application/json" \
  -d '{
    "companyId": "stress-oc-C",
    "telegramToken": "8929199159:AAEK7PuMxVM05X_gpDMzvANdo2ETgy5wCPw",
    "plandeempresa": "Agente de pruebas para medicion de consumo de recursos locales. Instancia 
A.",
    "mainAgent": {
      "name": "Agente Principal A",
      "role": "ceo",
      "provider": "nvidia",
      "model": "nvidia/minimaxai/minimax-m2.7",
      "soul": "Eres un agente de pruebas encargado de ejecutar tareas locales intensivas. Coordinas 
a tus subagentes para resolver tareas de forma eficiente."
    },
    "departments": [
      { "name": "analisis", "role": "analyst", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" },
      { "name": "redaccion", "role": "writer", "provider": "nvidia", "model": 
"nvidia/minimaxai/minimax-m2.7" }
    ]
  }'
{"success":true,"companyId":"stress-oc-c","token":"stress-oc-c_master_token","url":"
[http://158.220.98.133:18893/#token=stress-oc-c_master_token]
(http://158.220.98.133:18893/#token=stress-oc-c_master_token)"}

Hora de 
Inicio
Hora de 
Finalización
Código de 
Fase
Descripción Completa del Evento / Hito Operativo
21:50:00 22:00:59 Fase 
Baseline
Período de reposo absoluto (Idle). Instancias vivas en el runtime 
sin recibir prompts.
22:01:00 22:04:59 Fase 1A - N1 Carga Ligera en OC-A: Pregunta de texto corta e identificación 
corporativa.
22:05:00 22:05:59 Fase 1A - N2 Carga Media en OC-A: Resumen de texto largo con restricciones 
de longitud.
22:06:00 22:13:59 Fase 1A - N3 Carga Pesada en OC-A: Pipeline con subagentes (Coordinación 
Análisis + Redacción).
22:14:00 22:19:59 Fase 1A - N4 Carga Compleja en OC-A: Informe de consultoría estratégica y 
distribución presupuestaria.
22:21:00 22:23:59 Fase 1B - N1 Réplica de Carga Ligera (Nivel 1) ejecutada de forma aislada en 
Instancia OC-B.
22:24:00 22:24:59 Fase 1B - N2 Réplica de Carga Media (Nivel 2) ejecutada de forma aislada en 
Instancia OC-B.
22:25:00 22:31:59 Fase 1B - N3 Pipeline de subagentes en OC-B: Detección y autocorrección de 
error de tilde.
22:27:00 22:31:59 Fase 1B - N4 Intento de informe complejo en OC-B: Interrupción por bloqueo 
crítico de archivo de sesión.
22:34:00 22:34:59 Fase 1C - N1 Evaluación de inicialización ligera (Nivel 1) en Instancia OC-C 
(Nemotron).
22:35:00 22:35:59 Fase 1C - N2 Evaluación de capacidad de síntesis (Nivel 2) en Instancia OC-C 
(Nemotron).
22:36:00 22:38:59 Fase 1C - N3 Pipeline de subagentes en OC-C: Despliegue masivo y 
orquestación de 16 herramientas.
22:39:00 22:55:59 Fase 1C - N4 Tarea pesada en OC-C: Bloqueo infinito del orquestador (Timeout 
silencioso >16 min).
22:56:00 23:03:00 Fase 2 Concurrencia Máxima: Envío simultáneo de prompt de Nivel 4 a 
las 3 instancias vivas.
4. TIEMPOS DE CREACIÓN E INICIALIZACIÓN DE INSTANCIAS
Un parámetro crítico no evidente en el monitoreo pasivo es el costo computacional asociado al aprovisionamiento y
arranque en frío de las compañías de agentes en OpenClaw. La siguiente tabla documenta el tiempo de respuesta
interna del backend desde la recepción del payload POST /api/companies  hasta la disponibilidad de la instancia.
Tabla 3: Latencia de Inicialización del Runtime por Contenedor
Identificador de Instancia Tiempo de Creación Registrado
stress-oc-A (Minimax) 01:24.66 (84.66s)
stress-oc-B (Minimax) 00:31.61 (31.61s)
stress-oc-C (Nemotron) 00:36.83 (36.83s)

5. MÉTRICAS DE RENDIMIENTO GLOBAL Y ANÁLISIS DE CONSUMO (CSV
DATA)
Los datos de consumo de recursos se analizaron cruzando los archivos CSV extraídos directamente de los paneles de
Grafana de la infraestructura. Las métricas específicas a nivel contenedor representan el comportamiento mapeado en
oc-stress-oc-a , el cual absorbió el monitoreo granular de cAdvisor, mientras que las métricas del servidor reflejan el
impacto consolidado del VPS.
5.1 CPU Real y Rendimiento del Servidor
Mide el consumo real de ciclos de cómputo expresado en núcleos (cores) asignados al contenedor y el porcentaje global
de uso de la CPU del hardware host.
Tabla 4: Consumo Cuantitativo de CPU por Fase Operativa
Código de 
Fase
CPU Máxima 
Contenedor 
(Cores)
CPU Media 
Contenedor 
(Cores)
CPU Servidor 
Máxima (%)
CPU Servidor 
Media (%)
Estado de Carga del 
Servidor
Creación 1.150 0.540 61.4% 46.0% Alto estrés por 
inicialización múltiple
Baseline 
(Idle)
0.196 0.125 47.4% 22.1% Reposo operativo 
basal del sistema
1A - N1 0.575 0.243 43.6% 23.8% Carga monofásica 
ligera
1A - N2 0.233 0.200 23.2% 20.1% Carga controlada de 
síntesis
1A - N3 0.445 0.276 36.4% 25.0% Orquestación estándar 
de subagentes
1A - N4 0.892 0.430 54.3% 33.8% Operación intensiva 
monomodelo
1B - N1 0.351 0.203 39.4% 28.0% Réplica basal en 
Instancia B
1B - N2 0.114 0.098 24.0% 23.3% Consumo mínimo de la 
fase aislada
1B - N3 0.275 0.167 59.1% 46.6% Elevación por 
reintentos de excepción

Código de 
Fase
CPU Máxima 
Contenedor 
(Cores)
CPU Media 
Contenedor 
(Cores)
CPU Servidor 
Máxima (%)
CPU Servidor 
Media (%)
Estado de Carga del 
Servidor
1B - N4 0.230 0.132 59.1% 47.1% Bloqueo por Session 
Lock en host
1C - N1 0.080 0.073 25.5% 22.9% Máxima eficiencia 
monomodelo 
(Nemotron)
1C - N2 0.116 0.100 31.9% 28.5% Consumo lineal estable
1C - N3 0.176 0.114 52.0% 43.6% Alta ejecución interna 
de herramientas
1C - N4 0.271 0.103 55.4% 27.3% Desperdicio cíclico por 
bucle infinito
Fase 2 0.635 0.430 74.7% 41.9% Pico absoluto de 
estrés concurrente
5.2 Memoria RAM y Perfil de Working Set
El Working Set de memoria mapea la cantidad de memoria física RAM que el contenedor requiere de manera activa para
evitar fallos de página en el kernel.
Tabla 5: Comportamiento de la Memoria RAM del Contenedor y VPS

Código de 
Fase
RAM Máxima 
Contenedor (MB)
RAM Media 
Contenedor (MB)
RAM Servidor 
Máxima (GB)
Impacto y Comportamiento del 
Garbage Collector
Creación 637.0 354.4 4.14 GB Pico máximo de retención de 
RAM en el VPS
Baseline 
(Idle)
448.0 394.9 3.54 GB Línea base del sistema operativo
1A - N1 775.0 411.8 3.56 GB Incremento leve inicial (+17 MB)
1A - N2 829.0 716.2 3.60 GB Pico absoluto de memoria del 
experimento
1A - N3 582.0 471.7 3.45 GB Retención moderada por 
subagentes
1A - N4 662.0 532.4 3.47 GB Carga compleja sostenida sin 
fugas
1B - N1 470.0 469.3 3.42 GB Estabilización post-liberación
1B - N2 479.0 473.2 3.42 GB Variación marginal insignificante
1B - N3 525.0 477.0 3.56 GB Retención por manejo de 
excepciones de subagente
1B - N4 525.0 470.6 3.56 GB Memoria bloqueada; no se llamó 
a liberación
1C - N1 459.0 459.0 3.55 GB Nemotron en estado estable
1C - N2 522.0 506.5 3.51 GB Escalado lineal controlado
1C - N3 484.0 464.2 3.62 GB Alta eficiencia en asignación 
dinámica
1C - N4 536.0 476.1 3.59 GB RAM sostenida sin liberación por 
>16 minutos
Fase 2 593.0 506.5 3.06 GB RAM global reducida por 
Garbage Collection previo
5.3 Métricas de I/O de Disco y Tráfico de Red
Analiza la persistencia física en disco y el volumen de transferencia entrante (RX) y saliente (TX) del contenedor a través
de los sockets de red.
Tabla 6: Rendimiento de Red y Operaciones de Almacenamiento

Código de 
Fase
Lecturas de 
Disco Máx
Escrituras de 
Disco Máx
Red Recibida 
RX Máx (KiB/s)
Red Enviada 
TX Máx (KiB/s)
Comportamiento e 
Indicadores de Red
Creación 472 KiB/s 445 B/s 0.235 0.115 Escrituras de setup de 
sesión inicial
Baseline 84.4 KiB/s 0 B/s 1.470 40.500 TX elevado por latidos de 
salud (Heartbeat)
1A - N3 209 B/s 17.1 KiB/s 6.990 7.890 Tráfico de control CEO ↔ 
Subagentes
1A - N4 115 KiB/s 397 KiB/s 12.600 27.000 Transferencia masiva de 
tokens de contexto
1B - N1 3.05 KiB/s 24.2 KiB/s 6.520 21.500 Inyección anómala de 
contexto en arranque frío
Fase 2 Estable Estable 13.600 30.300 Pico máximo de tráfico de 
red recibido
6. ANÁLISIS INDIVIDUALIZADO POR INSTANCIA
6.1 Instancia OC-A (Modelo: nvidia/minimaxai/minimax-m2.7 )
Esta instancia se caracterizó por una excelente resiliencia lógica, logrando completar las tareas más densas, a costa de
un perfil de consumo de memoria y CPU elevado.
Tabla 7: Tiempos de Respuesta e Historial de Ejecución - OC-A
Nivel de Tarea Hora de 
Envío
Hora de 
Respuesta
Tiempo 
Total
Resultado Operativo Herramientas 
Usadas
N1 — Simple 22:01 22:04 ~2 min Completado Exitosamente 0
N2 — 
Resumen
22:05 22:06 ~1 min Completado Exitosamente 0
N3 — 
Subagentes
22:06 22:10 ~4 min Parcial: El pipeline finalizó pero 
no mostro el resultado
2
N4 — 
Complejo
22:14 22:19 ~5 min **Completado: pero con un fallo 
de Time Out
2
Análisis Específico: OC-A demostró solidez estructural al resolver la tarea de Nivel 4, rompiendo un falso bloqueo
reportado por el cliente. Su consumo de memoria física tocó el techo del test con 829 MB durante la fase de resumen
de texto (N2), indicando una carga agresiva en el procesamiento y ordenamiento de cadenas en memoria interna.

6.2 Instancia OC-B (Modelo: nvidia/minimaxai/minimax-m2.7 )
Esta instancia evidenció una respuesta ágil ante tareas estandarizadas, pero expuso la sensibilidad ante errores
sintácticos no sanitizados.
Tabla 8: Tiempos de Respuesta e Historial de Ejecución - OC-B
Nivel de Tarea Hora de 
Envío
Hora de 
Respuesta
Tiempo 
Total
Resultado Operativo Herramientas 
Usadas
N1 — Simple 22:21 22:23 ~2 min Completado Exitosamente 0
N2 — 
Resumen
22:24 22:24 <1 min Máxima Velocidad Monomodelo 0
N3 — 
Subagentes
22:24 22:31 ~7 min Parcial: Error de tilde corregido 
por reintento autónomo
2
N4 — 
Complejo
22:27 22:31 ~4 min Completado : pero con un fallo de 
Time Out
2
Análisis Específico: Destaca la capacidad de autorreparación del orquestador en el Nivel 3; al fallar la inicialización del
subagente por contener un carácter especial (tilde en "redacción"), el CEO capturó la excepción, reestructuró el
payload y ejecutó la composición final directamente. Sin embargo, en el Nivel 4, la contención en el sistema de
archivos del host bloqueó el descriptor de la sesión por más de 60,000 ms, provocando la caída de la subtarea.
6.3 Instancia OC-C (Modelo: nvidia/nemotron-3-super-120b-a12b )
La instancia C introdujo un modelo masivo de 120 millardos de parámetros. Los datos arrojaron una eficiencia de cómputo
superior en tareas lineales de baja interacción, pero un colapso en tareas de alta ramificación.
Tabla 9: Tiempos de Respuesta e Historial de Ejecución - OC-C
Nivel de Tarea Hora de 
Envío
Hora de 
Respuesta
Tiempo 
Total
Resultado Operativo Herramientas 
Usadas
N1 — Simple 22:34 22:34 <1 min Completado Exitosamente (Muy 
Directo)
0
N2 — 
Resumen
22:35 22:35 <1 min Completado Exitosamente 0
N3 — 
Subagentes
22:36 22:38 ~2 min Completado Exitosamente 
(Entrega Perfecta)
16
N4 — 
Complejo
22:39 >22:55 >16 min ❌  Fallo Crítico: Atrapado en 
bucle infinito (Yield Loop )
6
Análisis Específico: Nemotron exhibió un despliegue masivo en el Nivel 3, activando 16 herramientas internas de
coordinación simultánea, lo que resultó en la respuesta de subagentes más pulida, extensa y estructurada de todo el
test, consumiendo apenas 0.176 cores de CPU. No obstante, al enfrentarse al Nivel 4, el pipeline de subagentes entró
en un ciclo de suspensión perpetua (sessions_yield ), devorando el contexto sin arrojar una excepción explícita en el
log, lo que constituye un comportamiento anómalo grave (Fallo silencioso).
7. COMPARATIVA ESTRATÉGICA DE MODELOS DE LENGUAJE
El cruce de datos CSV y logs permite realizar un contraste directo entre la arquitectura de procesamiento optimizada de
minimax-m2.7  y la escala extendida de nemotron-120B .

Tabla 10: Matriz Comparativa de Modelos en el Runtime OpenClaw
Criterio de Rendimiento / 
Recurso
nvidia/minimaxai/minimax-m2.7 nvidia/nemotron-3-super-120b-a12b
Eficiencia de Cómputo (N1-
N2)
Moderada (~0.15 – 0.24 cores consumidos) Excelente (~0.07 – 0.11 cores 
consumidos)
Estabilidad Basal en Reposo 
(RAM)
Altamente optimizada (~395 MB – 448 MB) Perfil elevado pero estable (~459 MB)
Densidad Operativa 
(Subagentes N3)
Conservadora (Llamado lineal de 2 
herramientas)
Compleja y ramificada (16 
herramientas simultáneas)
Extensión de Ventana de 
Contexto
196,608 tokens disponibles 262,144 tokens disponibles 
(Superior)
Velocidad de Reacción en 
Tarea Simple
~2 minutos hasta la entrega de la cadena <1 minuto (Respuesta inmediata)
Tasa de Éxito en Tarea 
Compleja (N4)
75% (Exitoso con mitigación en Web UI) 0% (Incapacidad de resolución por 
Yield Loop)
Patrón Predominante de Fallo Contención de archivos físicos (Session 
file locked )
Bloqueo lógico infinito sin bandera de 
timeout
Comportamiento en 
Concurrencia (F2)
Resiliente (Completado vía caché de 
contexto)
Bloqueo inmediato del hilo de red 
corporativo
8. FASE 2: COMPORTAMIENTO BAJO CONCURRENCIA SIMULTÁNEA
A las 22:56 se inyectó de manera síncrona el prompt denso de consultoría (Nivel 4) en los tres agentes para estresar el
subsistema de hilos y procesamiento en paralelo del host.
Tabla 11: Resultados de Ejecución Concurrente Simultánea
ID de 
Instancia
Timestamp 
Envío
Timestamp 
Respuesta
Latencia 
Real
Diagnóstico Operativo de la Instancia
stress-oc-B 22:56 22:57 ~1 min Éxito Inmediato: Recuperó el contexto de 
sesión previo en caché
stress-oc-A 22:56 23:00 ~4 min Éxito Nominal: Computó toda la cadena de 
subagentes desde cero
stress-oc-C 22:56 N/A >7 min Fallo Total: Atrapado en loop de espera mutua 
sessions_yield
8.1 Contraste Cuantitativo: Carga Aislada vs. Concurrencia Conectada
El impacto acumulado de la Fase 2 forzó al servidor VPS a tocar su máximo histórico en consumo de procesamiento.
El uso de la CPU del servidor saltó a un 74.7%, una elevación neta de +13.3% sobre el pico más alto registrado en
tareas aisladas de la Fase 1. El tráfico de red del contenedor escaló de manera simétrica hasta alcanzar picos de 13.6
KiB/s en recepción (RX) y 30.3 KiB/s en transmisión (TX).
Un descubrimiento técnico de gran relevancia fue el comportamiento de la instancia OC-B: al recibir el mismo prompt
complejo que había procesado previamente, el motor de OpenClaw evitó la regeneración redundante de tokens a
través de sus subagentes y resolvió el deliverable en menos de 60 segundos utilizando la persistencia de memoria
local en caché, validando la efectividad del sistema de persistencia híbrida de la plataforma.

9. CATÁLOGO DE ERRORES Y DIAGNÓSTICO TÉCNICO DE ANOMALÍAS
Durante la ejecución del stress test se identificaron 6 comportamientos anómalos y fallos de infraestructura. A continuación
se expone su análisis forense de bajo nivel.
Tabla 12: Catálogo Exhaustivo de Fallos Registrados
Código 
de Error
Componente 
/ Fase
Excepción 
Detectada / 
Mensaje de Log
Diagnóstico Técnico y Mecanismo 
del Fallo
Severidad e Impacto
E-01 OC-A (N3) No retransmisión 
en chat
Pérdida de sincronía en el webhook de 
salida hacia los servidores de la API de 
Telegram. El backend procesó el token 
de cierre pero el hilo de transmisión 
expiró.
Baja: El entregable 
quedó consolidado y 
accesible en el 
frontend de la Web UI.
E-02 OC-A (N4) LLM request timed 
out
Falso positivo generado en la capa de 
transporte del cliente (Telegram App) 
por exceder el umbral de espera HTTP 
interno, a pesar de que el backend de 
OpenClaw seguía ejecutando el 
pipeline.
Nula: Error cosmético 
de visualización; la 
respuesta se guardó 
intacta.
E-03 OC-B (N3) Sub-agent 
'redacción' 
failed
Excepción en el ruteador de OpenClaw 
provocada por caracteres UTF-8 
extendidos (tilde gráfica). El parser 
falló al mapear el endpoint del 
subagente en el sistema de archivos.
Media: El CEO mitigó 
el error de forma 
autónoma con un retry 
de limpieza, retrasando 
el flujo 3 min.
E-04 OC-B (N4) session file 
locked (timeout 
60000ms)
Conflicto de exclusión mutua (Mutex). 
Un proceso zombi derivado del fallo E-
03 retuvo el descriptor de archivo de la 
sesión, bloqueando accesos de 
lectura/escritura concurrentes.
Alta: Interrupción 
definitiva de la sesión 
del agente. Tarea 
abortada.
E-05 OC-C (N4) Yield loop 
silencioso
Defecto de resiliencia en la 
orquestación del modelo Nemotron-
120B. El CEO entra en suspensión de 
estado esperando la entrega del Writer, 
Alta: Bloqueo 
permanente del flujo 
de agentes. Consumo 

Código 
de Error
Componente 
/ Fase
Excepción 
Detectada / 
Mensaje de Log
Diagnóstico Técnico y Mecanismo 
del Fallo
Severidad e Impacto
consumiendo ciclos de CPU mínimos 
sin disparar banderas de interrupción.
ciego de tiempo de 
ejecución.
E-06 OC-C (F2) sessions_yield 
Loop (Réplica)
Repetición exacta del patrón E-05 en 
entornos de concurrencia. El modelo 
satura el backend al inicializar 
subagentes sin contexto previo 
indexado, invalidando la llamada.
Alta: Inutilidad 
operativa de la 
instancia bajo cargas 
complejas distribuidas.
10. CONCLUSIONES Y RECOMENDACIONES ACCIONABLES
Conclusiones de Infraestructura y Rendimiento
Recomendaciones Técnicas de Mitigación
11. APÉNDICE — REGISTRO DE PROMPTS UTILIZADOS
A continuación se documentan los prompts exactos enviados a las instancias a través de Telegram para cada nivel de
prueba de estrés.
Nivel 1 — Tarea Simple (Carga Ligera)
Hola. Dime tu nombre, describe en una oración qué hace tu empresa y lista 3 palabras clave que te
definan.
Nivel 2 — Resumen de Texto (Carga Media)
1. Suficiencia de la Capacidad del Servidor: El VPS Ubuntu (158.220.98.133 ) demostró poseer un
dimensionamiento de hardware robusto y apto para producción. El pico de 74.7% de CPU en concurrencia masiva
confirma que el host puede alojar cómodamente las 3 instancias activas si se mitigan los cuellos de botella de
software.
2. Determinación del Modelo Óptimo: El modelo nvidia/minimaxai/minimax-m2.7  se consagra como la opción
idónea para tareas de producción intensiva que requieran pipelines multi-agente, exhibiendo una tasa de éxito
estructural del 75% en Fase 1 y consistencia adaptativa ante errores.
3. Inviabilidad Actual de Nemotron para Tareas Complejas: A pesar de su excelente economía de CPU en tareas
ligeras y su potencia descriptiva en el Nivel 3, el modelo nvidia/nemotron-3-super-120b-a12b  no es apto para
flujos corporativos profundos en OpenClaw debido a la ausencia de mecanismos internos para disolver bucles infinitos
de espera (Yield Loops ).
4. Costo Computacional del Aprovisionamiento: La fase de creación e inicialización en frío de contenedores es una
de las operaciones más agresivas para el hardware host, demandando hasta 1.150 cores de CPU y registrando el pico
de uso de memoria RAM del servidor de todo el experimento (4.14 GB).
R1 - Estandarización Estricta de Payloads ASCII (Mitigación E-03): Se debe prohibir el uso de caracteres
especiales, tildes o eñes en las cadenas de nombres de departamentos en el JSON de inicialización. Modificar el
campo a "name": "redaccion"  de forma mandatoria
R2 - Implementación de Timeouts Explícitos en Orquestación (Mitigación E-05 y E-06): Configurar en las
directivas del backend de OpenClaw un umbral de tiempo máximo de espera (Timeout de Orquestación) de 300
segundos para llamadas de subagentes en estado sessions_yield . Si expira, el CEO debe forzar la caída del hilo y
liberar el contexto.
R3 - Política de Pre-calentamiento de Instancias (Warm-up): Descartar arquitecturas basadas en destrucción y
recreación de contenedores bajo demanda. Dado el alto costo de arranque (4.14 GB RAM), se recomienda mantener
las instancias en estado estacionario (Idle), donde el consumo basal se congela en un promedio seguro de ~395 MB.

Resume el siguiente texto en un párrafo de máximo 5 oraciones, identificando las ideas principales:
'La inteligencia artificial está transformando industrias enteras a nivel global. Desde la
automatización de procesos en manufactura hasta el diagnóstico médico asistido por algoritmos, los
sistemas de IA están siendo adoptados a un ritmo sin precedentes. Sin embargo, este avance
tecnológico trae consigo desafíos importantes: desplazamiento laboral, sesgos algorítmicos,
privacidad de datos y concentración del poder tecnológico en pocas empresas. Los gobiernos de
distintos países están comenzando a regular estas tecnologías, aunque la velocidad de la regulación
sigue siendo mucho menor que la velocidad de la innovación. La clave para un futuro equilibrado
será encontrar marcos de gobernanza que permitan aprovechar los beneficios de la IA sin sacrificar
derechos fundamentales ni profundizar desigualdades existentes.
Nivel 3 — Coordinación de Subagentes (Carga Pesada)
Quiero que el departamento de análisis identifique los 3 principales riesgos de lanzar un producto
SaaS en México, y que el departamento de redacción convierta eso en un párrafo formal para un
informe ejecutivo.
Nivel 4 — Razonamiento + Informe Completo (Carga Compleja)
Actúa como consultor estratégico. Analiza este escenario: una startup mexicana de tecnología quiere
expandirse a 3 países de Latinoamérica en 18 meses con un presupuesto de $200,000 USD. El
departamento de análisis debe identificar los países más viables y estimar la distribución del
presupuesto. El departamento de redacción debe producir el informe final con secciones y
subtítulos.