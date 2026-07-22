# 💵 Lana — tus finanzas, claras

App personal de finanzas: captura rápida de gastos, presupuestos por categoría, plan de pago de deudas (bola de nieve vs avalancha) y metas de ahorro. Pensada para usarse desde el celular, en pesos y en español.

**Stack:** FastAPI + SQLAlchemy · React + Vite · SQLite (o Postgres) · un solo servicio en Railway.

---

## Correr en local

Backend (puerto 8000):

```bash
cd backend
pip install -r requirements.txt
APP_PASSWORD=miclave API_TOKEN=mitoken uvicorn app.main:app --reload
```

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

Genera valores seguros con: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`

## Deploy en Railway

1. Sube el repo a GitHub y crea un servicio nuevo en Railway desde ese repo. Railway detecta el `Dockerfile` solo.
2. En **Variables**, define `APP_PASSWORD`, `SECRET_KEY` y `API_TOKEN`.
3. **Para que el SQLite persista entre deploys:** agrega un volumen al servicio con mount path `/app/data`. Sin volumen, cada deploy borra los datos.
   - Alternativa: crea un Postgres en Railway y referencia `DATABASE_URL=${{Postgres.DATABASE_URL}}` en las variables del servicio; no necesitas volumen.
4. Genera el dominio público en **Settings → Networking**.

## 📱 Instalarla como app (PWA)

En el iPhone: abre tu dominio en **Safari** → botón **Compartir** → **Agregar a pantalla de inicio**. Queda con su ícono, pantalla completa y sin barra del navegador. La sesión dura 30 días.

## ⚡ Atajo de iOS (registrar gastos sin abrir la app)

La app expone endpoints especiales para Atajos autenticados con el header `X-Api-Token` (tu `API_TOKEN`):

| Endpoint | Método | Para qué |
|---|---|---|
| `/api/shortcuts/transaction` | POST | Registrar gasto/ingreso |
| `/api/shortcuts/summary` | GET | Resumen del día y del mes |
| `/api/shortcuts/categories` | GET | Nombres de categorías (para armar menús) |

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

Otro atajo útil: **"¿Cómo voy?"** → Obtener contenido de URL (GET `/api/shortcuts/summary` con el mismo header) → Obtener `message` → Leer en voz alta.

## Estructura

```
lana/
├── Dockerfile            # build de frontend + backend en una imagen
├── backend/
│   └── app/
│       ├── main.py       # FastAPI, sirve el API y el build de React
│       ├── models.py     # categorías, movimientos, presupuestos, deudas, metas
│       ├── routers/      # un router por recurso (+ /api/shortcuts)
│       └── ...
└── frontend/             # React + Vite, PWA (manifest + service worker)
    └── src/
        ├── pages/        # Inicio, Movimientos, Presupuestos, Deudas, Ahorro
        └── components/   # captura rápida, gráficas SVG, modales
```

Documentación interactiva del API: `https://TU-DOMINIO/api/docs`

## Detalles que vale la pena saber

- **Simulador de deudas:** simula mes a mes con interés mensual (`tasa anual / 12`), paga mínimos en todas y dirige el extra (más los mínimos liberados) a la deuda objetivo. Compara *bola de nieve* (menor saldo primero) vs *avalancha* (mayor tasa primero) y te dice cuánto ahorras en intereses.
- **Pagos de deuda:** al registrar un abono se descuenta del saldo; si llega a cero, la deuda se archiva sola. 🎉
- **Presupuestos:** se guardan al salir del campo; hay botón para copiar los del mes anterior.
- El service worker no cachea `/api`, solo el shell de la app.
