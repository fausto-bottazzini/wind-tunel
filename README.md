# Aerodinámica y Transformación de Joukowski

Este proyecto implementa la **transformación conforme de Joukowski** en Python para modelar el flujo de aire alrededor de perfiles alares. A partir de la solución analítica del flujo potencial alrededor de un cilindro, se aplica el mapeo para obtener el comportamiento del flujo en geometrías aerodinámicas. Primero se puede moldear el perfil alar que se desea en el codigo que sirve a su vez de visualización de la transformación conforme. Luego en el tunel de viento se calculan las lineas de corriente y se grafican tanto para el plano físico como para el complejo. Se puede visualizar tanto de manera estática como dinámica.

## Componentes del Proyecto
- **Mapeo Conforme:** Transformación de un círculo en el plano complejo $z$ a un perfil alar en el plano $\zeta$.
- **Solución de Flujo Potencial:** Implementación del potencial complejo para un flujo uniforme con circulación alrededor de un cilindro.
- **Visualización de Líneas de Corriente:** Representación de las líneas de flujo antes y después de la transformación.
