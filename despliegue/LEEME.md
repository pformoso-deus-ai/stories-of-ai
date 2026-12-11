# Despliegue de historias.pabloformoso.com

Cómo se sirve la app: como ficheros estáticos, desde un servidor propio, sin abrir puertos de entrada. Lo que llega de internet entra por un túnel saliente de Cloudflare.

```
lector ──https──▶ Cloudflare ──túnel saliente──▶ cloudflared ──▶ nginx 127.0.0.1:8080 ──▶ /srv/historias/actual
```

- **Túnel:** lo abre el servidor hacia Cloudflare. En el router no se abre nada.
- **TLS:** el certificado lo pone Cloudflare.
- **nginx:** solo escucha en `127.0.0.1:8080`. Los puertos 80 y 443 siguen con un servidor por defecto que lo cierra todo.
- **Qué se sirve:** solo la carpeta estática publicada. El dataset, la carpeta de trabajo y los scripts no van nunca dentro de `/srv/historias`.

En la copia de Pablo, los pasos exactos de su servidor están en `despliegue/servidor.local.md`, que no va al repositorio.

## Qué hay aquí

| Fichero | Para qué |
|---|---|
| `nginx/historias.conf` | Bloque de nginx. Solo GET y HEAD, sin listado de directorios ni versión en las cabeceras. Lleva límite de peticiones, cabeceras de seguridad, CSP sin terceros y registro con la IP recortada. |
| `cloudflared/config.yml` | Configuración del túnel. Solo `historias.pabloformoso.com` llega a nginx; cualquier otro nombre recibe un 404. |
| `provisional/` | Página provisional en español (`/`) y en inglés (`/en/`), más un 404. Sirve para probar la cadena entera y para que el menú del blog no lleve a una dirección muerta mientras no esté la app. |
| `../scripts/comprobar_publicacion.py` | Comprueba desde fuera (o en el propio servidor) que todo responde como debe. |

## Montarlo desde cero

Se hace en el servidor, salvo los pasos que digan otra cosa. Está pensado para Debian o Ubuntu.

### 1. Comprobar nginx

```bash
nginx -v                                         # 1.11.8 o posterior
nginx -V 2>&1 | grep -o with-http_realip_module  # tiene que salir
```

### 2. Carpeta web y página provisional

```bash
sudo mkdir -p /srv/historias/releases
sudo chown -R "$USER": /srv/historias
```

Desde el PC, en la carpeta del proyecto, copia la página provisional y los tres ficheros que hacen falta en el servidor. Sustituye `<servidor>` por el nombre con el que entras por SSH:

```powershell
scp -r despliegue/provisional <servidor>:/srv/historias/releases/
```

```powershell
scp despliegue/nginx/historias.conf despliegue/cloudflared/config.yml scripts/comprobar_publicacion.py <servidor>:~/
```

En el servidor, apúntale el enlace `actual`:

```bash
ln -sfn /srv/historias/releases/provisional /srv/historias/actual
```

### 3. Activar el bloque de nginx

```bash
sudo cp historias.conf /etc/nginx/conf.d/historias.conf
sudo nginx -t && sudo systemctl reload nginx
```

Si tu nginx usa `sites-available/` y `sites-enabled/`, copia ahí el fichero y crea el enlace.

Prueba en local, antes de tocar Cloudflare:

```bash
curl -sI -H 'Host: historias.pabloformoso.com' http://127.0.0.1:8080/
python3 comprobar_publicacion.py --origen http://127.0.0.1:8080
```

- El `curl` tiene que dar `200` con las cabeceras de seguridad.
- El script no debe dar ningún FALLO. Sí saldrá algún aviso propio de no ir por Cloudflare.

### 4. Instalar cloudflared

Desde el repositorio oficial de Cloudflare. Si estos comandos han cambiado, manda su página: <https://pkg.cloudflare.com/>.

```bash
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' | sudo tee /etc/apt/sources.list.d/cloudflared.list
sudo apt-get update && sudo apt-get install cloudflared
```

### 5. Crear el túnel

```bash
cloudflared tunnel login                 # abre un enlace; elige el dominio
cloudflared tunnel create historias      # apunta el ID que imprime
```

`create` deja las credenciales en `~/.cloudflared/<ID>.json`. Muévelas a su sitio y coloca la configuración, después de cambiar `<ID-DEL-TUNEL>` por el ID:

```bash
sudo mkdir -p /etc/cloudflared
sudo mv ~/.cloudflared/<ID>.json /etc/cloudflared/
sudo chmod 600 /etc/cloudflared/<ID>.json
sudo cp config.yml /etc/cloudflared/config.yml
sudo cloudflared tunnel --config /etc/cloudflared/config.yml ingress validate
sudo cloudflared tunnel --config /etc/cloudflared/config.yml ingress rule https://historias.pabloformoso.com/
```

La última línea tiene que decir que esa dirección va a `http://127.0.0.1:8080`.

### 6. Registro DNS

```bash
cloudflared tunnel route dns historias historias.pabloformoso.com
```

Crea un CNAME de `historias` hacia el túnel, con el proxy de Cloudflare activo. Un registro concreto tiene prioridad sobre un comodín (`*.dominio`), así que no hace falta tocar el comodín si existe.

### 7. Arrancar el túnel como servicio

```bash
sudo cloudflared service install
systemctl status cloudflared
```

Después, borra el certificado de la cuenta:

```bash
rm ~/.cloudflared/cert.pem
```

Solo hace falta para crear o borrar túneles y registros, y quien entre en el servidor no debería poder hacerlo. Si algún día lo necesitas, se vuelve a sacar con `cloudflared tunnel login`.

### 8. Ajustes en el panel de Cloudflare

- **Que `http://` lleve a `https://`.** Activa *SSL/TLS → Edge Certificates → Always Use HTTPS*, que vale para todo el dominio, o crea una regla de redirección solo para `historias`.
- **Que Cloudflare no meta nada en la página.** Crea una *Configuration Rule* para `historias.pabloformoso.com`:
  - apaga Rocket Loader y Email Obfuscation;
  - si usas Web Analytics con inserción automática, quítala para este nombre.

  Todo eso añade scripts, a veces de terceros, que rompen la CSP y la regla de no cargar nada de fuera.

### 9. Comprobar desde fuera

Desde el PC, mejor desde una red distinta de la del servidor:

```powershell
python scripts/comprobar_publicacion.py
```

No debe salir ningún FALLO. Los AVISOS hay que leerlos uno a uno. Para que el script busque también nombres internos (servidores, clientes, proyectos), pásaselos en la variable de entorno `HISTORIAS_PROHIBIDAS`, separados por comas. No se escriben en ningún fichero del repositorio.

### 10. Solo entonces, el blog

El enlace del menú del blog se publica al final, cuando la app ya responde. Si no, lleva a una dirección muerta.

## Versiones nuevas

1. **Preparar la copia.** `scripts/preparar_publicacion.py SALIDA` saca una copia de `app/` y pone una huella en el nombre de lo que va en `/assets/`, que se cachea un año. Detalle en `app/LEEME.md`, «Cómo se publica».
2. **Subirla.** Cada versión va en su carpeta (`releases/2026-12-20`, por ejemplo) y se cambia de golpe, sin un instante a medias:

   ```bash
   ln -s /srv/historias/releases/2026-12-20 /srv/historias/actual.nuevo && mv -T /srv/historias/actual.nuevo /srv/historias/actual
   ```

3. **Volver atrás.** Se apunta `actual` a la carpeta anterior del mismo modo.

## Apagar o quitar

- **Apagar al momento:** `sudo systemctl stop cloudflared`. La app deja de verse y no queda nada abierto.
- **Quitarlo del todo:**
  1. Para el servicio.
  2. Ejecuta `cloudflared tunnel delete historias`. Necesita volver a hacer `login`.
  3. Borra el CNAME de `historias` en el panel de DNS.

## Lo que no se hace nunca

- Abrir puertos en el router o publicar el 80 y el 443 del servidor.
- Copiar a `/srv/historias` el dataset, la carpeta de trabajo, los scripts o un `.git`.
- Dejar las credenciales del túnel o `cert.pem` en el repositorio o en una carpeta sincronizada.
- Poner el nombre interno del servidor en el dominio, las cabeceras o el código que se sirve.
