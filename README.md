# 💵 Lana — tus finanzas, claras

App personal de finanzas: captura rápida de gastos, presupuestos por categoría, plan de pago de deudas (bola de nieve vs avalancha) y metas de ahorro. Pensada para usarse desde el celular, en pesos y en español.

**Stack:** FastAPI + SQLAlchemy · React + Vite · SQLite (o Postgres) · un solo servicio en Railway.

---

## Correr en local

Backend (puerto 8000):

```bash
cd backend
pip install -r requirements.txt
python -m app.migrate          # crea/actualiza el esquema (alembic upgrade head)
APP_PASSWORD=miclave API_TOKEN=mitoken uvicorn app.main:app --reload
```

Pruebas: `pip install -r requirements-dev.txt` y luego `pytest` dentro de `backend/`.

Frontend con hot-reload (puerto 5173, proxy a /api):

```bash
cd frontend
npm install
npm run dev
```

O el paquete completo como en producción: `npm run build` en `frontend/` y luego solo el backend — FastAPI sirve el build automáticamente.

## Variables de entorno

| Variable | Qué es | Default |
|---|---|---|
| `APP_PASSWORD` | Contraseña para entrar a la app | `cambiame` ⚠️ |
| `SECRET_KEY` | Llave para firmar los JWT (mínimo 32 caracteres) | insegura ⚠️ |
| `API_TOKEN` | Token para el atajo de iOS (header `X-Api-Token`). Vacío = endpoint deshabilitado | vacío |
| `TOKEN_DAYS` | Días que dura la sesión | `30` |
| `DATABASE_URL` | Conexión a BD. Déjala vacía para SQLite | `sqlite:///./data/lana.db` |
| `PORT` | Puerto (Railway lo inyecta solo) | `8000` |
| `APP_TIMEZONE` | Zona horaria para decidir qué día es "hoy" (fechas de movimientos, vencimientos, atajos) | `America/Mexico_City` |

Genera valores seguros con: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`

## Deploy en Railway

1. Sube el repo a GitHub y crea un servicio nuevo en Railway desde ese repo. Railway detecta el `Dockerfile` solo.
2. En **Variables**, define `APP_PASSWORD`, `SECRET_KEY` y `API_TOKEN`.
3. **Para que el SQLite persista entre deploys:** agrega un volumen al servicio con mount path `/app/data`. Sin volumen, cada deploy borra los datos.
   - Alternativa: crea un Postgres en Railway y referencia `DATABASE_URL=${{Postgres.DATABASE_URL}}` en las variables del servicio; no necesitas volumen.
4. Genera el dominio público en **Settings → Networking**.

## 🗄 Migraciones (Alembic)

El esquema lo maneja Alembic (`backend/migrations/`). Al arrancar, el contenedor corre `python -m app.migrate`, que equivale a `alembic upgrade head` con un extra: si encuentra una BD con tablas pero sin la tabla `alembic_version` (creada antes de Alembic con `create_all`), primero la marca como `0001` (el esquema base) **sin modificar nada**, y luego aplica solo lo nuevo.

### Primer deploy con Alembic sobre el Postgres de producción

1. **Respaldo** (con `pg_dump` instalado en tu máquina). En Railway abre el servicio Postgres → *Variables* → copia `DATABASE_PUBLIC_URL`:
   ```bash
   pg_dump "postgresql://…DATABASE_PUBLIC_URL…" -Fc -f lana-respaldo.dump
   ```
2. **Deploy**: sube la rama a `main` (o haz *Redeploy*). En los logs del deploy debe aparecer:
   ```
   BD existente sin Alembic: marcando como 0001 (no se modifica nada)
   INFO [alembic.runtime.migration] Running upgrade 0001 -> 0002, ...
   ```
3. **Verifica** en Postgres → *Data* → *Query*: `SELECT version_num FROM alembic_version;` debe dar la última revisión.

Si prefieres hacerlo a mano antes del deploy (desde `backend/`, con las dependencias instaladas):
```bash
DATABASE_URL="postgresql://…DATABASE_PUBLIC_URL…" alembic stamp 0001
DATABASE_URL="postgresql://…DATABASE_PUBLIC_URL…" alembic upgrade head
```

Si algo sale mal, restaura el respaldo: `pg_restore --clean --no-owner -d "postgresql://…" lana-respaldo.dump`. En Postgres cada migración corre en una transacción: si falla, no deja cambios a medias y el contenedor no arranca.

### Cambios futuros al esquema
Edita `app/models.py` y genera la migración desde `backend/`: `alembic revision --autogenerate -m "lo que cambió"`. Revísala antes de subirla. `tests/test_migrations.py` falla si los modelos y las migraciones no coinciden.

## 📱 Instalarla como app (PWA)

En el iPhone: abre tu dominio en **Safari** → botón **Compartir** → **Agregar a pantalla de inicio**. Queda con su ícono, pantalla completa y sin barra del navegador. La sesión dura 30 días.

## ⚡ Atajo de iOS (registrar gastos sin abrir la app)

La app expone endpoints especiales para Atajos autenticados con el header `X-Api-Token` (tu `API_TOKEN`):

| Endpoint | Método | Para qué |
|---|---|---|
| `/api/shortcuts/transaction` | POST | Registrar gasto/ingreso |
| `/api/shortcuts/summary` | GET | Resumen del día y del mes |
| `/api/shortcuts/categories` | GET | Nombres de categorías (para armar menús) |
| `/api/shortcuts/upcoming?days=7` | GET | Pagos de tarjetas y préstamos de la semana (y lo vencido) |

### Atajo "Registrar gasto" paso a paso

En la app **Atajos** crea un atajo nuevo con estas acciones:

1. **Solicitar entrada** → tipo *Número* → pregunta "¿Cuánto gastaste?"
2. **Seleccionar del menú** → opciones: `Comida`, `Súper`, `Gasolina`, `Casa`, `Entretenimiento`… (las que uses; consulta `/api/shortcuts/categories`)
3. **Obtener contenido de URL**:
   - URL: `https://TU-DOMINIO/api/shortcuts/transaction`
   - Método: `POST`
   - Encabezados: `X-Api-Token` = tu `API_TOKEN`
   - Cuerpo de la solicitud (JSON):
     - `amount` → Número → la *Entrada proporcionada* del paso 1
     - `category` → Texto → el *Elemento del menú* del paso 2
4. **Obtener valor del diccionario** → clave `message`
5. **Mostrar notificación** (o **Leer texto en voz alta** para que Siri te conteste)

Ponlo como widget en la pantalla de inicio o invócalo con "Oye Siri, registrar gasto". El campo `category` acepta match parcial ("comida", "Comida", "comi" → 🌮 Comida).

Atajo **"¿Qué pago esta semana?"** → Obtener contenido de URL (GET `/api/shortcuts/upcoming` con el mismo header) → Obtener `message` → Leer en voz alta. Responde algo como: *"Esta semana pagas: BBVA $3,200 el jueves, Auto $5,400 el sábado. Total: $8,600."*

Otro atajo útil: **"¿Cómo voy?"** → Obtener contenido de URL (GET `/api/shortcuts/summary` con el mismo header) → Obtener `message` → Leer en voz alta.

## Estructura

```
lana/
├── Dockerfile            # build de frontend + backend en una imagen
├── backend/
│   └── app/
│       ├── main.py       # FastAPI, sirve el API y el build de React
│       ├── models.py     # categorías, movimientos, presupuestos, deudas, tarjetas, préstamos, metas
│       ├── credit.py     # fechas de corte/pago, MSI, calendario de préstamos, próximos pagos
│       ├── routers/      # un router por recurso (+ /api/shortcuts)
│       └── ...
└── frontend/             # React + Vite, PWA (manifest + service worker)
    └── src/
        ├── pages/        # Inicio, Movimientos, Presupuestos, Deudas (Próximos · Tarjetas · Préstamos · Plan), Ahorro
        └── components/   # captura rápida, gráficas SVG, modales
```

Documentación interactiva del API: `https://TU-DOMINIO/api/docs`

## Detalles que vale la pena saber

- **Simulador de deudas:** simula mes a mes con interés mensual (`tasa anual / 12`), paga mínimos en todas y dirige el extra (más los mínimos liberados) a la deuda objetivo. Compara *bola de nieve* (menor saldo primero) vs *avalancha* (mayor tasa primero) y te dice cuánto ahorras en intereses.
- **Pagos de deuda:** al registrar un abono se descuenta del saldo; si llega a cero, la deuda se archiva sola. 🎉
- **Tarjetas de crédito:** el corte se guarda como día del mes (si el mes es más corto, cae en su último día: corte 31 → 28/29 de febrero) y la fecha límite como *días después del corte* (default 20), que es como la define el banco y no se descuadra con meses cortos. Cuando capturas el estado de cuenta, su fecha límite real y sus montos (mínimo / para no generar intereses) mandan; sin él, el periodo se estima con las mensualidades MSI.
- **MSI:** mensualidad = total / meses (la última absorbe los centavos); la primera se carga en el primer corte después de la compra.
- **Préstamos:** quincenal = días 15 y último del mes. Una mensualidad baja el saldo menos el interés del periodo; un *abono a capital* baja el saldo completo y no cuenta como mensualidad. Los pagos que faltan salen del plazo o del saldo (fórmula de amortización), lo que dé menos.
- **Pagos y flujo del mes:** un pago a tarjeta o préstamo puede crear también un gasto. En tarjetas viene apagado: si ya registraste las compras, el pago es solo mover dinero y se duplicaría.
- **Simulador:** incluye deudas, tarjetas (las MSI como deuda al 0%) y préstamos. Si una tarjeta la tenías como deuda suelta, archívala al darla de alta como tarjeta.
- **Montos:** las tablas nuevas usan `Numeric(12,2)` (centavos exactos); las anteriores siguen en `Float`.
- **Presupuestos:** se guardan al salir del campo; hay botón para copiar los del mes anterior.
- El service worker no cachea `/api`, solo el shell de la app.
