# Aerodinámica y transformación de Joukowski

Este proyecto visualiza cómo la transformación conforme de Joukowski convierte el flujo potencial alrededor de un cilindro en el flujo alrededor de un perfil alar. El círculo se define en el plano auxiliar $\zeta$ y se transforma al plano físico $z$ mediante

$$
z(\zeta)=\zeta+\frac{a^2}{\zeta}.
$$

<p align="center">
  <img src="assets/joukowski.png" alt="Transformación de Joukowski" width="760">
</p>

En el modo de perfil, el círculo pasa por $\zeta=a$, punto donde la transformación genera el borde de fuga. La circulación $\Gamma$ se determina con la condición de Kutta, de modo que la velocidad permanezca finita allí. El potencial complejo utilizado es

$$
W(\zeta)=U_0\left[e^{-i\alpha}(\zeta-\zeta_0)+e^{i\alpha}\frac{R^2}{\zeta-\zeta_0}\right]
-\frac{i\Gamma}{2\pi}\log(\zeta-\zeta_0),
$$

donde $U_0$ es la velocidad del flujo libre, $\alpha$ el ángulo de ataque, $R$ el radio y $\zeta_0$ el centro del círculo. La sustentación por unidad de longitud se obtiene con Kutta–Joukowski:

$$
L'=-\rho U_0\Gamma.
$$

## Uso

`joukowski.py` permite desplazar el centro del círculo con las flechas. El radio se ajusta automáticamente para conservar el borde de fuga. La tecla `X` activa el modo general de la transformación: elimina esa restricción, habilita `A/S` para modificar el radio y muestra una advertencia porque la condición de Kutta deja de ser aplicable. `Enter` guarda el estado en `state.json`.

`wind_tunnel/main.py` muestra las líneas de corriente en el plano del cilindro y en el plano físico. La barra espaciadora alterna entre la vista estática y la animación.

<p align="center">
  <img src="assets/wind_tunnel.png" alt="Tubo de viento de Joukowski" width="650">
</p>
