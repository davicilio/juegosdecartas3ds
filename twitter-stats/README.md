# Estadísticas de seguidores en X (Twitter)

Abre `index.html` en el navegador (doble clic) y carga tus datos. Todo se calcula en local.

Pestañas:

- **Sigo y no me siguen**: cuentas que sigues y no te siguen de vuelta.
- **Mutuos**: os seguís los dos.
- **Me siguen y no sigo**: te siguen y tú no a ellas.
- **Coincidencias**: las cuentas que sigues ordenadas por cuántas de tus otras cuentas seguidas
  también las siguen (el «lo siguen 80 personas que conoces» de X). Pulsa una fila para ver quiénes.
- **Sugerencias**: cuentas que no sigues pero que siguen muchas de tus cuentas seguidas.

Cada lista se puede filtrar y exportar a CSV.

## Datos

1. **Exportación de X (gratis)**: Configuración → Tu cuenta → Descargar un archivo de tus datos.
   Carga `data/following.js` y `data/follower.js`. Sirve para las tres primeras pestañas
   (las cuentas aparecen por id, con enlace a su perfil).
2. **API de X (de pago)**, necesaria para Coincidencias y Sugerencias:

   ```sh
   export X_BEARER_TOKEN="tu_token"
   python3 descargar_x.py tu_usuario
   # para ahorrar peticiones, tus listas desde la exportación:
   python3 descargar_x.py tu_usuario --archivo ruta/a/data
   # para probar con pocas cuentas:
   python3 descargar_x.py tu_usuario --max-cuentas 20
   ```

   Genera `datos.json`; cárgalo en `index.html`. El script respeta los límites de la API
   (espera cuando toca) y guarda lo descargado en `cache/`, así que se puede cortar y relanzar.
