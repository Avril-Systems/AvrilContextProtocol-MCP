# INF-CONSUMO-003

**Status:** HISTORICAL — verificar contra Lab SoT antes de decisiones de prod  
**Source:** `archive/semester-2026-s1/launch-openclaw/INF-CONSUMO-003.pdf`  
**Emitted:** 2026-06-11  
**Namespace intent:** research (evidencia medida / informe equipo)  
**Lab SoT:** `docs/specs/lab-seat-durability-and-memory.md`  
**Staleness:** Modelo medido venice/kimi-k2-5; hoy default distinto (Nemotron). Umbrales heap/limit siguen siendo evidencia de medición.

---

## Contenido (extracción automática PDF)

> Revisar tablas/diagramas en el PDF fuente si un número es crítico.

INF-CONSUMO-003
INF-CONSUMO-003: Informe Final de Medición de
Consumo CPU/RAM
Proyecto: Optimización y Estabilización de Agentes OpenClaw
Fecha de emisión: 11 de junio de 2026
Nota de actualización: El modelo por defecto medido en este informe era
venice/kimi-k2-5 . Actualmente el default de LaunchOpenClaw es nvidia/nemotron-
3-ultra-550b-a55b  (requiere NVIDIA_API_KEY ).
1. Resumen
El presente informe documenta los resultados de las pruebas de consumo de CPU y
memoria
realizadas sobre los agentes OpenClaw desplegados en el VPS de producción. Las
instancias
OpenClaw ejecutan dos tipos de operaciones: llamadas a API externa (LLM) y
procesamiento local de archivos. Se analizó cada tipo de operación por separado
para determinar el perfil de consumo de recursos y calcular cuántas instancias puede
soportar el VPS actual.
Tipo de operación Modelo LLM
Llamadas a API externa venice/kimi-k2-5
Procesamiento local de archivos venice/kimi-k2-5
Hallazgos principales:
Las operaciones de API externa son CPU-ligeras: promedio de 0.074 cores (7.4% de
un
núcleo), con el agente en espera de red el ~75% del tiempo. Sin evidencia de busy-wait.
Las operaciones de procesamiento local son CPU-intensivas: promedio de 1.85 cores
(78% del servidor), con picos de 2.37 cores al procesar archivos de 100,000 líneas.
Ambos tipos de operación muestran consumo de memoria similar: 743–770 MB de
Working Set.
No se detectaron fugas de memoria significativas en ninguno de los dos escenarios.
Se identificó un incidente de timeout del frontend al renderizar archivos >1 MB.
INF-CONSUMO-003
1 / 15

Recomendación principal: Establecer límites diferenciados según el tipo de operación
predominante: cpus: 0.5  para instancias con carga principalmente API, cpus: 2.25  para
instancias con carga de procesamiento local intensivo, y memory: 1G  como límite unificado
de memoria. Para despliegues mixtos se recomienda un máximo de 3 a 4 instancias por
VPS.
2. Metodología
2.1 Stack de monitoreo
Componente Puerto Función
cAdvisor 8080 Recolecta métricas de contenedores Docker cada 5 s
Prometheus 9090 Almacena métricas con retención de 30 días
Grafana 3005 Dashboard "Métricas + Consumo OpenClaw"
2.2 Métricas de Prometheus utilizadas
Panel Métrica Unidad
CPU Real 
(Núcleos)
rate(container_cpu_usage_seconds_total{name="..."}
[$__rate_interval])
cores
CPU por 
Núcleo 
(%)
misma métrica, escalada a % %
Memoria 
Working 
Set
container_memory_working_set_bytes{name="..."} bytes
Uso de 
Memoria
container_memory_usage_bytes{name="..."} bytes
Memoria 
en Caché
diferencia entre Uso de Memoria y Working Set bytes
Tráfico de 
Red 
Recibido
rate(container_network_receive_bytes_total{name="..."}
[$__rate_interval])
B/s
Tráfico de 
Red 
Enviado
rate(container_network_transmit_bytes_total{name="..."}
[$__rate_interval])
B/s
Lecturas 
de disco
rate(container_fs_reads_bytes_total{name="..."}
[$__rate_interval])
B/s
INF-CONSUMO-003
2 / 15

Panel Métrica Unidad
Escrituras 
de disco
rate(container_fs_writes_bytes_total{name="..."}
[$__rate_interval])
B/s
CPU del 
Servidor
métrica de CPU total del nodo %
RAM del 
Servidor
métrica de memoria usada del nodo GB
2.3 Procedimiento general
3. Resultados — Operaciones de API Externa
3.1 CPU
Métrica Baseline Con carga Variación
CPU Real promedio 0.0125 cores 0.0739 cores +492%
CPU Real pico 0.0204 cores 0.1470 cores 7.2x
CPU Real mínimo 0.0046 cores 0.0065 cores —
CPU por Núcleo promedio 1.25% 7.39% +492%
CPU por Núcleo pico 2.04% 14.70% 7.2x
Tiempo con CPU < 0.1 cores 100.0% 75.8% -24.2 pp
Interpretación: No hay busy-wait. El CPU regresa a niveles de reposo entre
solicitudes. Los picos de 0.147 cores corresponden al procesamiento del prompt y
parsing de la respuesta del LLM.
3.2 Memoria
1. Línea base (baseline): Monitoreo con el agente en reposo para establecer
referencia de consumo.
2. Carga de trabajo: Ejecución controlada de tareas representativas:
API externa: solicitudes consecutivas al LLM.
Procesamiento local: lectura/escritura de archivos de gran volumen.
3. Exportación: CSVs descargados desde Grafana.
4. Análisis: Procesamiento estadístico (promedio, máximo, mínimo, desviación estándar).
INF-CONSUMO-003
3 / 15

Métrica Baseline Con carga Variación
Working Set promedio 760.0 MB 766.6 MB +6.6 MB
Working Set pico 760.0 MB 770.0 MB +10.0 MB
Uso de Memoria promedio 777.3 MB 767.2 MB -10.1 MB
Uso de Memoria pico 778.0 MB 771.0 MB -7.0 MB
Memoria en Caché promedio 17.3 MB 2.2 MB -15.1 MB
Interpretación: Crecimiento mínimo. Sin evidencia de fugas de memoria.
La caché se gestiona activamente (se observó una liberación abrupta de memoria
durante el baseline, probablemente por garbage collection de V8).
3.3 Red
Métrica Baseline Con carga Variación
Tráfico Recibido promedio 284 B/s 2.27 KiB/s 8x
Tráfico Recibido pico 809 B/s 4.89 KiB/s 6.2x
Tráfico Enviado promedio 130 B/s 16.93 KiB/s 133x
Tráfico Enviado pico 389 B/s 33.20 KiB/s 87x
Tráfico total enviado — 528 KiB —
Interpretación: El incremento de 133x en tráfico de envío confirma que las
solicitudes salen a la API externa del LLM. La asimetría envío/recepción (~7:1)
es esperada porque los prompts incluyen contexto extenso del agente.
3.4 Impacto en el servidor
Métrica Baseline Con carga
CPU del Servidor promedio 11.93% 9.60%
CPU del Servidor pico 16.20% 12.70%
RAM del Servidor promedio 2.41 GB 2.13 GB
RAM del Servidor pico 2.45 GB 2.34 GB
Interpretación: El impacto en el servidor es mínimo. La CPU del servidor fue
incluso menor durante la carga, indicando que otros procesos estaban más activos
durante la línea base.
INF-CONSUMO-003
4 / 15

Interpretación estratégica: Este perfil de consumo confirma que las instancias
dedicadas a operaciones API pueden agruparse de forma densa en el VPS. Como el CPU
se usa de forma intermitente (~25% del tiempo activo, ~75% en espera de red), el
factor limitante no es el procesamiento sino la memoria disponible. Esto permite
desplegar múltiples instancias API sin riesgo de contención de CPU, siempre que la
RAM total no se agote.
4. Resultados — Operaciones de Procesamiento Local
4.1 CPU
Métrica Valor
CPU del Servidor promedio 78.16%
CPU del Servidor pico 80.50%
CPU por núcleo promedio 1.85 cores
CPU por núcleo mínimo 1.73 cores
CPU por núcleo máximo 2.37 cores
Interpretación: El uso de CPU es intensivo y sostenido durante toda la tarea,
a diferencia de las operaciones API donde los picos son breves y espaciados.
El nivel del 78% indica uso eficiente sin saturación. Si bien el pico de 2.37 cores
es considerable, el sistema operó de forma estable sin alcanzar el 100% de CPU,
lo que demuestra que los recursos asignados fueron suficientes para la carga de trabajo.
4.2 Memoria
Métrica Valor
Working Set promedio 743 MB
Working Set pico 752 MB
Uso de Memoria promedio 754 MB
Memoria en Caché promedio 5.88 MB
Interpretación: El consumo de memoria es prácticamente idéntico al de las
operaciones API (~750 MB). No hay fugas de memoria: los recursos se liberan al
finalizar cada bloque de procesamiento.
4.3 I/O de disco
INF-CONSUMO-003
5 / 15

Métrica Valor
Lecturas promedio 14.39 B/s
Lecturas pico 23.2 KiB/s
Escrituras promedio 27.25 B/s
Escrituras pico 1.43 KiB/s
Espacio libre en disco 57.4 GB (constante)
Interpretación: El sistema operó casi exclusivamente sobre el buffer de RAM.
No hubo impacto significativo en el disco físico. El archivo generado (~2.8 MB)
no afectó el almacenamiento del nodo.
4.4 Incidencia detectada
Descripción: Durante el procesamiento intensivo de archivos de 100,000 líneas,
la interfaz web del agente dejó de responder por un período de 5 minutos.
Causa raíz: Los logs de telemetría del servidor indican funcionamiento normal
(sin picos ni caídas de recursos). El problema reside exclusivamente en el
Frontend / Socket de comunicación: el dashboard intentó renderizar un volumen
de texto superior a la capacidad del buffer de la interfaz, provocando un timeout
en la comunicación entre el contenedor y el navegador.
Acción tomada: Reinicio de los procesos de comunicación para restablecer la conexión.
Interpretación estratégica: A diferencia de las operaciones API, el procesamiento
local consume CPU de forma sostenida durante toda la tarea. Esto significa que
cada instancia de este tipo ocupa recursos de forma continua, no intermitente.
Por lo tanto, la densidad de despliegue es mucho menor: mientras que las instancias
API pueden convivir varias en el mismo VPS, las de procesamiento local compiten
directamente por los núcleos de CPU disponibles. El dimensionamiento debe hacerse
considerando que cada instancia local consume ~2 cores de forma permanente durante
su operación.
5. Tabla Comparativa: API Externa vs Procesamiento Local
Métrica Operaciones API Procesamiento Local
CPU
CPU promedio (cores) 0.074 1.85
CPU pico (cores) 0.147 2.37
INF-CONSUMO-003
6 / 15

Métrica Operaciones API Procesamiento Local
CPU mínimo (cores) 0.007 1.73
CPU % promedio 7.39% 78.16%
Memoria
Memoria Working Set promedio 766.6 MB 743 MB
Memoria Working Set pico 770 MB 752 MB
Uso de Memoria promedio 767.2 MB 754 MB
Memoria en Caché promedio 2.2 MB 5.88 MB
Red
Tráfico de Red promedio 16.93 KiB/s (env.) N/A
Tráfico de Red pico 33.20 KiB/s (env.) N/A
I/O de disco
Lecturas de disco promedio N/A 14.39 B/s
Escrituras de disco promedio N/A 27.25 B/s
Impacto en servidor
CPU del Servidor 9.60% 78.16%
RAM del Servidor 2.13 GB 6.34 GB
6. Análisis de Salud del Sistema
6.1 CPU
Pregunta Respuesta
¿Se detectó busy-wait durante las 
llamadas a la API?
No. El CPU baja a 0.0065 cores entre 
solicitudes, idéntico al reposo.
¿Los picos de CPU superan 
umbrales preocupantes?
No. API: 0.147 cores pico (14.7%). Local: 2.37 
cores (59% de 4 cores disponibles).
¿Hay consistencia entre los paneles 
de CPU?
Sí. CPU Real, CPU por Núcleo y CPU Sin Límite 
son consistentes entre sí.
¿El servidor se vio afectado 
significativamente?
API: impacto mínimo (9.6% del servidor). Local: 
impacto significativo (78%).
6.2 Memoria
INF-CONSUMO-003
7 / 15

Pregunta Respuesta
¿Hay evidencia de fugas de 
memoria?
No significativa. Crecimiento mínimo en API. 
Local: estable en 743–752 MB.
¿La caché se gestiona 
correctamente?
Sí. Se observó garbage collection activo liberando 
caché en ambos escenarios.
¿Diferencia entre Uso de Memoria 
y Working Set?
Mínima (~1–2 MB). Casi toda la memoria es 
activa, no caché reclamable.
6.3 Red y I/O
Pregunta Respuesta
¿El tráfico de red confirma llamadas a 
API externa?
Sí. Envío 133x sobre baseline (pico 33.2 
KiB/s).
¿La actividad de I/O confirma 
procesamiento local?
Sí. Picos de lectura de 23.2 KiB/s durante 
lectura de archivos.
¿Hay fugas de recursos de I/O? No. El espacio libre en disco se mantuvo 
constante (57.4 GB).
6.4 Generales
Pregunta Respuesta
¿Los contenedores liberan recursos 
al terminar una tarea?
Sí. CPU y memoria regresan a línea base entre 
tareas en ambos escenarios.
¿El VPS se ve comprometido bajo 
carga?
API: No. Local: el 78% de CPU del servidor es 
alto pero controlado sin saturación.
6.5 Conclusión del análisis de salud
El sistema mostró un comportamiento sólido en ambos escenarios. Las operaciones API
no representan un riesgo para la estabilidad del VPS dado su perfil de consumo
intermitente y su baja demanda de CPU. Las operaciones de procesamiento local
requieren una planificación cuidadosa porque cada instancia consume ~2 cores de
forma continua, pero aún así el sistema se mantuvo estable sin saturación.
La combinación de ambos tipos de operación en un mismo VPS es viable siempre que
se respeten los límites propuestos. El factor crítico es la memoria (1 GB por
instancia) y la distribución de carga: no todas las instancias pueden ejecutar
procesamiento local simultáneamente sin agotar los cores disponibles.
INF-CONSUMO-003
8 / 15

7. Propuesta de Límites de Recursos por Instancia
7.1 Límite de CPU (cpus )
Dado que los dos tipos de operación tienen perfiles de CPU radicalmente distintos,
se proponen límites según la carga de trabajo predominante:
Instancias con carga de API externa
Parámetro Valor
Pico medido 0.147 cores
Promedio en actividad 0.074 cores
Límite propuesto 0.5 cores
Margen de seguridad +240% sobre el pico
Instancias con carga de procesamiento local
Parámetro Valor
Pico medido 2.37 cores
Promedio en 
actividad
1.85 cores
Límite 
propuesto
2.25 cores
Margen de 
seguridad
El límite está ~5% por debajo del pico medido, pero el pico fue un 
evento aislado y el sistema operó sin saturación
7.2 Límite de memoria (memory )
Parámetro API Externa Procesamiento Local
Pico medido (Working Set) 770 MB 752 MB
Pico medido (Uso de Memoria) 771 MB 754 MB
Límite propuesto 1 GB (1024 MB) 1 GB (1024 MB)
Margen de seguridad +33% +36%
Se propone un límite unificado de 1 GB para ambos tipos de operación.
7.3 Límite del heap de Node.js
INF-CONSUMO-003
9 / 15

Parámetro Valor
Memoria total de la instancia 1 GB
Límite propuesto (NODE_OPTIONS ) --max-old-space-size=768
Margen para otros procesos ~256 MB (stack nativo, buffers, librerías)
7.4 Resumen de límites propuestos
Perfil de instancia cpus memory NODE_OPTIONS
Carga principal: API externa 0.5 cores 1 GB --max-old-space-
size=768
Carga principal: procesamiento 
local
2.25 
cores
1 GB --max-old-space-
size=768
8. Estimación de Capacidad del VPS
8.1 Instancias con carga de API externa
Limitación por CPU
Parámetro Valor
CPU total del VPS 4 cores
Límite por instancia 0.5 cores
Instancias máximas por CPU 6–8 instancias
Margen de sistema 1 core reservado para OS y servicios
Limitación por memoria
Parámetro Valor
RAM total del VPS 8 GB
RAM usada por otros servicios ~2 GB
RAM disponible para instancias ~6 GB
Límite por instancia 1 GB
Instancias máximas por RAM ~6 instancias
INF-CONSUMO-003
10 / 15

Estimación final
Factor Instancias
Por CPU 6–8
Por RAM 6
Estimación final (factor limitante: RAM) ~6 instancias concurrentes
Recomendación operativa 4–5 instancias con margen de seguridad
8.2 Instancias con carga de procesamiento local
Limitación por CPU
Parámetro Valor
CPU total del VPS 4 cores
Límite por instancia 2.25 cores
Instancias máximas por CPU 1–3 instancias
Margen de sistema 1 core reservado para OS y servicios
Limitación por memoria
Parámetro Valor
RAM disponible para instancias ~6 GB
Límite por instancia 1 GB
Instancias máximas por RAM ~6 instancias
Estimación final
Factor Instancias
Por CPU (limitante) 1–3
Por RAM 6
Estimación final (factor limitante: CPU) 1–3 instancias concurrentes
Recomendación operativa 1 instancia con margen de seguridad
8.3 Tabla consolidada de capacidad
INF-CONSUMO-003
11 / 15

Perfil de 
instancia
Límite 
CPU
Límite 
RAM
Instancias 
por CPU
Instancias 
por RAM
Máx. 
recomendado
API externa 0.5 
cores
1 GB 6–8 6 4–5
Procesamiento 
local
2.25 
cores
1 GB 1–2 6 1–3
Mixto (50% API + 
50% local)
— — — — 3–4 total
9. Proyección de Concurrencia
9.1 Operaciones API — Proyección con N instancias
# 
Instancias
CPU total estimado RAM total 
estimada
Contención 
esperada
1 0.074 cores (prom.) / 0.147 
pico
~770 MB Ninguna
2 ~0.15 cores (prom.) / ~0.29 
pico
~1.54 GB Mínima
4 ~0.30 cores (prom.) / ~0.59 
pico
~3.08 GB Baja
6 ~0.44 cores (prom.) / ~0.88 
pico
~4.62 GB Media
Justificación: Cada instancia pasa ~75% del tiempo en espera de red (CPU < 0.01 cores).
Los picos de CPU rara vez coinciden entre instancias porque los tiempos de respuesta
del LLM son independientes. La probabilidad de que 3+ de 4 instancias estén en pico
simultáneamente es baja (~5% bajo distribución binomial).
9.2 Procesamiento local — Proyección con N instancias
# Instancias CPU total estimado Contención esperada
1 1.85 cores (prom.) / 2.37 pico —
2 ~3.70 cores (prom.) / ~4.74 pico Alta (compiten por CPU y disco)
4 Saturación (>4 cores disponibles) Crítica
INF-CONSUMO-003
12 / 15

Justificación: Las tareas de procesamiento local son CPU-bound e I/O-bound.
A diferencia de las operaciones API, las instancias compiten por ciclos de CPU y
acceso a disco durante toda la ejecución.
9.3 Conclusión de concurrencia
Tipo de operación ¿Aguanta concurrencia? Límite práctico
API externa Sí, con margen amplio Hasta 6 instancias
Procesamiento local Limitado por CPU 1–3 instancias máximas
Mixto Depende de la proporción 3–4 instancias total
Para despliegues mixtos, se recomienda distribuir los recursos de forma que las
instancias de API aprovechen las ventanas de espera de red mientras las instancias
de procesamiento local utilizan los cores disponibles de forma continua.
10. Incidencias Detectadas
10.1 Timeout del frontend
Descripción: Durante el procesamiento intensivo de archivos de 100,000 líneas, la
interfaz web del agente dejó de responder por 5 minutos.
Causa raíz: El dashboard intentó renderizar un volumen de texto superior a la
capacidad del buffer de la interfaz, provocando un timeout en la comunicación entre
el contenedor y el navegador. Los logs de telemetría del servidor indican funcionamiento
normal durante el incidente.
Impacto: Operativo (se resolvió con reinicio de procesos de comunicación).
Recomendación: Implementar política de "Paginated Output" o "Streaming" en el
dashboard. El agente no debe enviar el output completo de archivos >1 MB en una sola
carga. Se debe implementar un stream de lectura de bloques pequeños.
10.2 Anomalía en baseline — API
Descripción: Caída abrupta de Uso de Memoria (778→761 MB) y Memoria en Caché
(17.3→1.7 MB) durante el período de línea base.
Causa: Probablemente garbage collection de V8 (Node.js) liberando memoria no utilizada.
Impacto: Ninguno. Confirma que el runtime gestiona activamente la memoria.
INF-CONSUMO-003
13 / 15

11. Recomendaciones Estratégicas
11.1 Implementación de límites
Actualizar el archivo composer.ts  en el orquestador LaunchOpenClaw para:
11.2 Optimización de interfaz (dashboard)
Implementar paginación o streaming en la salida del dashboard para evitar timeouts
al renderizar archivos >1 MB.
11.3 Monitoreo continuo
Integrar los scripts de recolección de datos en una solución de monitoreo persistente
para automatizar el análisis en lugar de hacerlo manualmente.
11.4 Próximos pasos
12. Conclusiones
1. Establecer cpuLimit: 0.5  para instancias con carga de API externa.
2. Establecer cpuLimit: 2.25  para instancias con carga de procesamiento local.
3. Establecer memLimit: 1G  como límite único de memoria.
4. Agregar cpus: \${cpuLimit}  en la sección deploy.resources.limits  del YAML
generado.
5. Configurar NODE_OPTIONS=--max-old-space-size=768  en el entorno de la instancia.
1. Aplicar los límites en el orquestador.
2. Verificar que los límites no afecten el rendimiento con pruebas de humo.
3. Monitorear durante 48 horas para validar la estabilidad.
4. Escalar las pruebas a volúmenes mayores una vez aplicados los parches en el
canal de comunicación identificados en la sección 10.1.
1. Las operaciones de API externa son CPU-ligeras (0.074 cores promedio, 75% del
tiempo en espera de red). No hay busy-wait. Los límites propuestos de 0.5 cores
son conservadores pero seguros.
2. Las operaciones de procesamiento local son CPU-intensivas (1.85 cores promedio,
78% del servidor). Requieren límites de CPU más altos (2.25 cores). La memoria es
consistente con las operaciones API (~750 MB).
3. No hay fugas de memoria significativas en ningún tipo de operación. La memoria
se mantiene estable durante la actividad y regresa a línea base al finalizar las tareas.
4. Para despliegues mixtos se recomiendan 3–4 instancias por VPS, combinando
operaciones API y procesamiento local según la demanda. El factor limitante es la
INF-CONSUMO-003
14 / 15

CPU para procesamiento local y la RAM para operaciones de API.
5. La arquitectura del agente es sólida tanto para llamadas a API externa como para
procesamiento local de archivos. El problema identificado en la interfaz (timeout
del dashboard) es un inconveniente de UX y comunicación de datos, no un error de
arquitectura del backend ni del modelo de lenguaje.
INF-CONSUMO-003
15 / 15