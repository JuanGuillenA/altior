# Corrección de la ruta de compilación macOS

La revisión anterior tenía una ruta de raíz incorrecta en el archivo `.spec`.
Se corrigió para que `SPECPATH` (la carpeta `packaging/`) suba un solo nivel a la raíz del proyecto.
PyInstaller debe encontrar `app.py` en la raíz del proyecto, no dentro de `packaging/`.

Corrección:
`ROOT = Path(SPECPATH).resolve().parent`

La suite automatizada debe volver a ejecutarse durante la compilación. Esta corrección de ruta no garantiza por sí sola que la aplicación final compile o que todas las funciones estén validadas. La firma comercial, notarización y pruebas de instalación en equipos limpios siguen pendientes.
