# Multi Tienda Flet

Aplicación Android de gestión comercial y punto de venta en Guaraníes, construida con Python y Flet. Incluye navegación lineal y controles con etiquetas/ayudas accesibles, operaciones comerciales locales y workflow de GitHub Actions para obtener un APK.

## Funciones

- Panel de inicio con ventas del día, clientes, promociones, alertas de stock y ranking de puntos.
- Ajustes del negocio, teléfono, código de país, equivalencia de puntos, color y tamaño de impresora.
- Productos con precios minorista/mayorista, costo, código, unidad, stock y texto de catálogo para copiar.
- Compras que aumentan existencias, actualizan costo y se registran también en gastos.
- Carrito con comprobación de existencias, cliente opcional, lista de precios, método de pago, puntos y ticket.
- Historial de ventas, clientes, gastos, promociones e informe de rentabilidad por rango de fechas.
- Persistencia JSON en el directorio privado definido por `FLET_APP_STORAGE_DATA`, con respaldo al directorio de ejecución.

## Datos y copias de seguridad

La app crea `datos_tienda.json` dentro del almacenamiento que Flet exponga mediante `FLET_APP_STORAGE_DATA`. En entornos donde esa variable no esté disponible, usa el directorio actual. Los datos son locales a la instalación del dispositivo: al borrar datos de la aplicación, desinstalarla o cambiar de teléfono, pueden perderse. Hacé copias de seguridad antes de reinstalar.

## Firebase

**Firebase todavía no está conectado en esta versión.** El workflow de GitHub Actions solamente compila y publica el APK como artefacto; no pide permisos de Firebase ni configura sincronización. Para conectar Firebase de forma correcta hay que crear/seleccionar un proyecto y decidir si se usará Firebase Authentication, Cloud Firestore, Realtime Database u otro servicio. No pongas credenciales, claves privadas ni archivos de cuenta de servicio dentro del repositorio público. El APK de prueba no cifra ni sincroniza los datos locales.

## Compilar en GitHub Actions

1. Creá o usá un repositorio GitHub vacío. El workflow se encuentra en `.github/workflows/build-apk.yml`.
2. Subí el contenido de la carpeta `multi-tienda-flet` a la raíz del repositorio, incluyendo la carpeta oculta `.github`.
3. Usá la rama `main` o `master`. Un push inicia la compilación automáticamente. También podés abrir **Actions**, elegir **Compilar APK Android** y ejecutar **Run workflow**.
4. Al terminar en verde, descargá el artefacto `multi-tienda-flet-apk` desde la página de la ejecución; ahí estará el APK.

El workflow usa Python 3.12, instala Flet y ejecuta `flet build apk --yes --verbose` en un runner Ubuntu de GitHub. La primera compilación puede tardar porque Flet instala Flutter y las herramientas Android necesarias.

## Ejecución local

Requiere Python 3.12 y Flet. La compilación Android requiere Java 17 y Android SDK, que la CLI de Flet puede instalar en su primera ejecución.

```bash
python -m pip install -r requirements.txt
python main.py
```

## Comprobaciones antes de uso comercial

El APK de Actions es una compilación de prueba, no una publicación verificada para producción. Probá la navegación con TalkBack, las altas, las ventas, la resta de stock, los puntos, la generación del ticket, las compras, el informe y la retención de datos al cerrar/abrir. Las impresoras Bluetooth y la emisión fiscal no están implementadas. Las ventas a crédito se registran como método de pago, pero no existe un módulo de cobro de saldos pendientes.
