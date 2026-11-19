# Runbook: OpenClaw observability (Grafana + Prometheus + cAdvisor)

**Status:** OPS REFERENCE — wiring for June 2026 measurements (INF-CONSUMO-003, STRESS TEST); verify host before reuse  
**Last verified:** 2026-11-19 (SSH inspection)  
**Upstream repo:** https://github.com/Manu-MRDev/monitoring-server  
**Related evidence:** `research/semester-2026-s1/launch/INF-CONSUMO-003.md`, `STRESS-TEST-openclaw-infra.md`  
**Lab pointer:** `Lab-Avril-Life/docs/references/openclaw-observability-stack.md`

---

## What this stack does

Single-host Docker Compose project `monitoring-server` on one VPS:

1. **cAdvisor** scrapes Docker container metrics (`container_*` series).
2. **node_exporter** exposes host CPU/RAM/disk.
3. **Prometheus** scrapes cAdvisor, node_exporter, and itself (retention **30d**).
4. **Grafana** queries Prometheus (`access: proxy`, URL `http://prometheus:9090` on the `monitoring` bridge).

INF-CONSUMO panels used PromQL on `container_memory_working_set_bytes`, `rate(container_cpu_usage_seconds_total…)`, etc. Analysis flow: baseline → load → **export CSV from Grafana**.

---

## VPS map (do not confuse SSH aliases)

| Fleet / ops name | IP | SSH alias (local) | Path on disk | Stack status (2026-11-19) |
|------------------|-----|-------------------|--------------|---------------------------|
| Legacy measurement host (June stress) | `158.220.98.133` | **`vps-avril02`** ⚠️ | `/root/monitoring-server/` | **Running** — grafana, prometheus, cadvisor, node_exporter |
| Master control plane | `109.199.99.188` | `vps-avril01` | `/home/gerry/apps/monitoring-server/` | **Stopped** (compose on disk, not in `docker ps`) |
| Worker farm / Enterprise seats | `13.140.138.74` | **`vps-avril0t`** (= JSON id `vps-avril02` in flota docs) | — | **No stack** |
| Fleet worker (9 seats) | `185.176.255.134` | `vps-avril03` (ProxyJump via master) | — | **No stack** |

⚠️ **`vps-avril02` in SSH config ≠ `vps-avril02` in `vps-servers.json`.** JSON/docs: worker `13.140.138.74`. SSH `vps-avril02`: legacy metrics host `158.220.98.133`.

STRESS TEST PDF host = **`158.220.98.133`**, not `13.140.138.74`.

---

## Credentials (never commit)

File **`.env`** next to `docker-compose.yml`:

```bash
GRAFANA_ADMIN_USER=...
GRAFANA_ADMIN_PASSWORD=...
```

- On **`158.220.98.133`:** `/root/monitoring-server/.env` (use `sudo`, user `gerry`).
- On **`109.199.99.188`:** `/home/gerry/apps/monitoring-server/.env`.

Do not copy passwords into git or MCP. Rotate if Grafana was ever exposed on `0.0.0.0:3005`.

---

## Port matrix

| Service | Container port | Typical host bind (git / legacy) | Notes |
|---------|----------------|-------------------------------------|--------|
| Grafana | 3000 | **3005** → `0.0.0.0` (legacy VPS) or `127.0.0.1:3005` (master clone) | UI + CSV export |
| Prometheus | 9090 | 9090 | UI `/-/healthy` |
| cAdvisor | 8080 | 8080 | Conflicts with Jitsi JVB on master if both use `127.0.0.1:8080` |
| node_exporter | 9100 | 9100 | Host metrics |

---

## Grafana ↔ Prometheus (datasource provisioning)

Path: `grafana/provisioning/datasources/datasource.yml`

```yaml
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: false
```

Grafana and Prometheus must share Docker network **`monitoring`** so hostname `prometheus` resolves.

---

## Prometheus scrape jobs

Path: `prometheus.yml` (mounted at `/etc/prometheus/prometheus.yml` in container).

```yaml
global:
  scrape_interval: 30s
  evaluation_interval: 30s

rule_files:
  - prometheus-alerts.yml

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets:
          - prometheus:9090

  - job_name: node_exporter
    static_configs:
      - targets:
          - node_exporter:9100

  - job_name: cadvisor
    static_configs:
      - targets:
          - cadvisor:8080
```

**Drift:** master clone used `scrape_interval: 15s` in June docs; running legacy host uses **30s**. Alerts live in `prometheus-alerts.yml` (`InstanceDown`, `HighCpuUsage`, `HighMemoryUsage`, `DiskSpaceLow`).

Dashboard JSON in repo: **`dashboard-metrics.json`** (import in Grafana UI if volume has no saved dashboards).

---

## docker-compose.yml (canonical from GitHub)

Project name: `monitoring-server`. Volumes: `grafana-data`, `prometheus-data`.

```yaml
volumes:
  grafana-data:
  prometheus-data:

networks:
  monitoring:
    driver: bridge

services:
  grafana:
    image: grafana/grafana:13.0.1
    container_name: grafana
    restart: unless-stopped
    ports:
      - "3005:3000"
    environment:
      GF_SECURITY_ADMIN_USER: ${GRAFANA_ADMIN_USER}
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_ADMIN_PASSWORD}
      GF_USERS_ALLOW_SIGN_UP: "false"
    volumes:
      - grafana-data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning
    networks:
      - monitoring
    deploy:
      resources:
        limits:
          memory: 1G
    healthcheck:
      test: ["CMD", "wget", "-q", "-O-", "http://localhost:3000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  prometheus:
    image: prom/prometheus:v3.12.0
    container_name: prometheus
    restart: unless-stopped
    ports:
      - "9090:9090"
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --storage.tsdb.path=/prometheus
      - --storage.tsdb.retention.time=30d
      - --web.enable-lifecycle
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./prometheus-alerts.yml:/etc/prometheus/prometheus-alerts.yml:ro
      - prometheus-data:/prometheus
    networks:
      - monitoring
    deploy:
      resources:
        limits:
          memory: 512M
    healthcheck:
      test: ["CMD", "wget", "-q", "-O-", "http://localhost:9090/-/healthy"]
      interval: 30s
      timeout: 10s
      retries: 3

  node_exporter:
    image: quay.io/prometheus/node-exporter:v1.11.1
    container_name: node_exporter
    restart: unless-stopped
    ports:
      - "9100:9100"
    pid: host
    command:
      - --path.rootfs=/host
    volumes:
      - /:/host:ro,rslave
    networks:
      - monitoring
    deploy:
      resources:
        limits:
          memory: 128M
    healthcheck:
      test: ["CMD", "wget", "-q", "-O-", "http://localhost:9100/metrics"]
      interval: 30s
      timeout: 10s
      retries: 3

  cadvisor:
    image: ghcr.io/google/cadvisor:v0.57.0
    container_name: cadvisor
    restart: unless-stopped
    ports:
      - "8080:8080"
    command:
      - --disable_metrics=sched,tcp,udp,hugetlb,referenced_memory,cpu_topology,resctrl,memory_numa
      - --docker_only=true
      - --housekeeping_interval=30s
      - --store_container_labels=false
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:rw
      - /sys:/sys:ro
      - /var/lib/docker:/var/lib/docker:ro
    networks:
      - monitoring
    deploy:
      resources:
        limits:
          memory: 1G
    healthcheck:
      test: ["CMD", "wget", "-q", "-O-", "http://localhost:8080/healthz"]
      interval: 30s
      timeout: 10s
      retries: 3
```

**Hardening (recommended on master):** bind ports to `127.0.0.1` and reach via SSH tunnel:

```bash
ssh -L 3005:127.0.0.1:3005 -L 9090:127.0.0.1:9090 vps-avril01
```

---

## Deploy / lifecycle

```bash
git clone https://github.com/Manu-MRDev/monitoring-server.git
cd monitoring-server
cp .env.example .env   # if present; else create GRAFANA_* vars
docker compose up -d
docker compose ps
```

Backup tarball seen on master: `~/Backups/vps-avril02-rescue-2026-10-19/monitoring-server.tgz`.

---

## Multi-VPS (future / launcher-flujo-a-b note)

June stack was **single-host**. Spec `launcher-flujo-a-b.md` notes: central Prometheus on master could scrape **remote** `node_exporter` targets; that wiring is **not** in this compose — would need extra `scrape_configs` with worker IPs and firewall rules.

---

## MCP search hints

- `openclaw observability grafana prometheus cadvisor`
- `monitoring-server Manu-MRDev`
- `158.220.98.133 stress test grafana 3005`
- `container_memory_working_set_bytes INF-CONSUMO`

---

## Change log

| Date | Change |
|------|--------|
| 2026-11-19 | Initial runbook from GitHub + SSH verification (avril01, avril0t, legacy 158.220.98.133). Fills MCP gap after semester PDF ingest. |