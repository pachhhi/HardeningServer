 # Objetivo: 
 Construir y asegurar una máquina virtual Ubuntu Server orientada a un entorno de servidor real. El laboratorio contempla la implementación de acceso remoto seguro mediante SSH, la publicación controlada de una aplicación interna a través de Nginx como reverse proxy, el filtrado de tráfico mediante firewall, la revisión de servicios activos, la gestión de logs y la validación de la superficie de ataque expuesta.

# Arquitectura  
  
El flujo del sistema se compone de la siguiente manera:  
  
Cliente → Nginx (80/443) → Gunicorn (127.0.0.1:8000) → Aplicación Flask  
  
- Nginx actúa como punto de entrada y proxy inverso  
- Gunicorn ejecuta la aplicación  
- Flask contiene la lógica de negocio  
- systemd gestiona la persistencia del servicio
# Implementacion

#### 1. Creación y fortalecimiento de usuarios

En esta etapa se refuerza la seguridad de acceso local mediante el uso de credenciales robustas. Se establece una contraseña segura para el usuario `root`, utilizando un gestor de contraseñas como 1Password para generar credenciales de alta entropía. 

![1](./Images/1.png)

Posteriormente, se configura el usuario administrativo `pachhh` y se lo incorpora al grupo con privilegios de administración (`sudo`), con el objetivo de evitar el uso directo de la cuenta `root` para tareas operativas cotidianas. Esta práctica mejora la trazabilidad de acciones administrativas y reduce la exposición de cuentas privilegiadas.

![2](./Images/2.png)

#### 2. Instalación y configuración de SSH

A continuación, se instala y habilita el servicio OpenSSH Server para permitir el acceso remoto al sistema de forma controlada.

![3](./Images/3.png)

Una vez instalado el servicio, se verifica su correcto funcionamiento para confirmar que el servidor se encuentre activo y disponible. Esta configuración constituye la base para el acceso remoto seguro y será posteriormente complementada con medidas adicionales de hardening, como la deshabilitación del acceso directo de `root`, el uso de autenticación más segura y la limitación de superficie expuesta.

#### 3. Hardening al servicio SSH

Como parte del proceso de endurecimiento del servicio SSH, se modifica el puerto de escucha predeterminado. Por defecto, SSH opera sobre el puerto `22`; en este laboratorio se reasigna al puerto `300` con el objetivo de reducir la exposición frente a intentos automatizados de enumeración y ataques de fuerza bruta dirigidos a la configuración estándar.

La configuración del servicio se encuentra en el archivo:

```bash
/etc/ssh/sshd_config
```

Dentro de dicho archivo, se descomenta y modifica la directiva:

```bash
#Port 22
```

Adicionalmente, se aplican configuraciones orientadas a reforzar la seguridad del acceso remoto.

Se establece la directiva `MaxAuthTries` en `3`, limitando la cantidad de intentos de autenticación fallidos permitidos por conexión. Esta medida contribuye a reducir la efectividad de ataques de fuerza bruta y mejora el control sobre intentos de acceso no autorizados.

A continuación, se restringe el acceso remoto directo de la cuenta `root` mediante la directiva:

```bash
PermitRootLogin no
```
Esta configuración fuerza el uso de cuentas nominales para la administración del sistema, mejorando la trazabilidad de las acciones realizadas y reduciendo la exposición de una cuenta privilegiada ampliamente conocida.

Se recomienda ajustar el tiempo permitido para completar el proceso de autenticación mediante:

```bash
LoginGraceTime 30
```

Esta directiva define el tiempo máximo que una conexión puede permanecer abierta sin autenticarse correctamente. Reducir este valor ayuda a minimizar sesiones incompletas o conexiones mantenidas innecesariamente.

Se pueden definir parámetros de control de sesión para detectar conexiones inactivas y finalizar sesiones huérfanas

```bash
ClientAliveInterval 300  
ClientAliveCountMax 2
```
De forma complementaria, se impide el uso de credenciales vacías:

```bash
PermitEmptyPasswords no
```

Adicionalmente, puede restringirse qué usuarios tienen permitido conectarse por SSH utilizando la directiva:

```
AllowUsers pachhh
```

Con esta medida, se limita el acceso remoto únicamente a las cuentas explícitamente autorizadas, reduciendo la superficie de ataque y evitando intentos de autenticación sobre usuarios no destinados a administración remota.

Con el objetivo de fortalecer el acceso remoto al servidor, se implementa autenticación basada en claves criptográficas. Este mecanismo reemplaza el uso de contraseñas para el inicio de sesión por SSH y reduce significativamente la exposición frente a ataques de fuerza bruta, reutilización de credenciales y filtraciones de contraseñas.

En primer lugar, se genera un par de claves en el equipo cliente desde el cual se administrará el servidor. 

![4](./Images/4.png)

Posteriormente, se establece una conexión desde el host hacia el servidor SSH previamente configurado y se incorpora la clave pública generada al archivo `~/.ssh/authorized_keys` del usuario autorizado.

![5](./Images/5.png)

Una vez validado el funcionamiento de la autenticación por clave pública, se actualiza la configuración del servicio SSH para permitir este mecanismo y deshabilitar la autenticación mediante contraseña:

```bash
PubkeyAuthentication yes
PasswordAuthentication no
AuthorizedKeysFile .ssh/authorized_keys
```

Como medida de resguardo, la directiva `PasswordAuthentication no` se aplica únicamente después de verificar que la autenticación por clave pública funciona correctamente. De este modo, se evita la pérdida de acceso remoto ante una configuración incorrecta o una clave no autorizada.

#### 4. Despliegue inicial de la aplicación

Con el objetivo de contar con un servicio real sobre el cual aplicar controles de seguridad y validaciones posteriores, se despliega una aplicación web mínima desarrollada en Flask. Esta instancia no tiene como finalidad representar un entorno productivo completo, sino servir como base funcional para la publicación controlada del servicio a través de un reverse proxy y la posterior incorporación de medidas de hardening.

En primer lugar, se instala el framework necesario para la ejecución de la aplicación:

`sudo apt install python3-flask`

A continuación, se crea en el directorio personal del usuario un archivo `app.py` con una aplicación básica, suficiente para validar conectividad, exposición del servicio y funcionamiento de la lógica de proxy reverso en etapas posteriores.

![6](./Images/6.png)

Una vez definida la aplicación, se procede a su ejecución manual mediante `python3 app.py`

![7](./Images/7.png)

Esta primera ejecución permite comprobar que la aplicación se inicia correctamente y queda en estado operativo dentro del servidor. Dado que el entorno utilizado no dispone de interfaz gráfica, la validación del acceso a la aplicación se realiza desde el host mediante port forwarding, mecanismo previamente configurado para redirigir el tráfico hacia el servicio interno expuesto por Flask.

![8](./Images/8.png)

Esta etapa establece una base funcional mínima sobre la cual posteriormente se incorporará Nginx como reverse proxy, con el objetivo de desacoplar la exposición externa del servicio de aplicación y centralizar controles adicionales de seguridad, logging y publicación.

#### 5. Configuracion de Nginx como Proxy

Con el objetivo de desacoplar la exposición externa del servicio de aplicación y centralizar controles de seguridad, se implementa **Nginx como reverse proxy**. Este componente actúa como punto de entrada único para el tráfico HTTP, permitiendo aplicar políticas de filtrado, limitación y registro antes de reenviar las solicitudes hacia la aplicación interna.

`sudo apt install nginx`

Una vez instalado, se define un archivo de configuración específico para la aplicación dentro del directorio:

`/etc/nginx/sites-available/myapp`

En este archivo se establece la configuración del servidor, donde Nginx escucha en el puerto 80 y redirige las solicitudes hacia la aplicación Flask, la cual posteriormente será servida mediante Gunicorn en un puerto interno no expuesto.

La configuración aplicada es la siguiente:

![9](./Images/9.png)

Esta configuración permite:

- Centralizar el acceso al servicio en Nginx
- Evitar la exposición directa de la aplicación Flask
- Incorporar controles básicos de seguridad a nivel HTTP
- Registrar y auditar las solicitudes entrantes

Adicionalmente, se define una política de limitación de solicitudes a nivel global, agregando la siguiente directiva dentro del bloque `http` en el archivo `/etc/nginx/nginx.conf`:

`limit_req_zone $binary_remote_addr zone=api:10m rate=5r/s;`

Esta configuración permite limitar la cantidad de solicitudes por dirección IP, reduciendo el impacto de ataques automatizados o intentos de abuso del servicio.

Una vez aplicada la configuración, se valida la sintaxis:

![10](./Images/10.png)

Se recarga el servicio para aplicar los cambios

`sudo systemctl reload nginx`

Finalmente, se habilita el sitio mediante la creación de un enlace simbólico y se elimina la configuracion por default:

`sudo ln -s /etc/nginx/sites-available/myapp /etc/nginx/sites-enabled/ & rm /etc/nginx/sites-enabled/default`

Contexto:
- La aplicación no se expone directamente al exterior, sino únicamente a través de Nginx
- El backend (Flask/Gunicorn) se ejecutará sobre `127.0.0.1`, evitando accesos externos directos
- Esta arquitectura replica un entorno real donde el proxy actúa como primera línea de defensa

*RECURSOS*: (https://medium.com/guayoyo/hardening-asegurando-nginx-e295f4850562)

#### 6. Configuracion Gunicorn

Con el objetivo de ejecutar la aplicación Flask en un entorno más cercano a producción, se incorpora **Gunicorn** como servidor WSGI. A diferencia del servidor de desarrollo integrado de Flask, Gunicorn permite manejar múltiples solicitudes concurrentes y ofrece mayor estabilidad para entornos reales.

En primer lugar, se instala el paquete correspondiente:

`sudo apt install gunicorn`

Una vez instalado, se procede a ejecutar la aplicación especificando el archivo y la instancia de la aplicación Flask. En este caso, se utiliza el archivo `app.py`, el cual contiene una instancia llamada `app`.

`gunicorn --bind 127.0.0.1:8000 app:app`

Esta configuración indica que:

- Gunicorn escuchará en la interfaz local (`127.0.0.1`)
- El servicio estará disponible en el puerto `8000`
- Se utilizará la aplicación definida en `app.py` bajo la variable `app`

El uso de la dirección `127.0.0.1` es intencional, ya que restringe el acceso al servicio únicamente al propio servidor, evitando su exposición directa a la red. De esta forma, todas las solicitudes externas deben pasar obligatoriamente por Nginx, que actúa como intermediario.

Para validar el correcto funcionamiento de Gunicorn, se puede ejecutar:

`curl http://127.0.0.1:8000`

Esto debería devolver la respuesta generada por la aplicación Flask.

Posteriormente, se valida la integración con Nginx:

`curl http://localhost`

En este caso, la respuesta es servida por Nginx, el cual redirige la solicitud hacia Gunicorn mediante la directiva `proxy_pass`. Este comportamiento confirma que el flujo completo del servicio se encuentra operativo.

Contexto:

- Gunicorn actúa como servidor de aplicación (backend)
- Nginx funciona como proxy inverso (frontend)
- La aplicación Flask no se expone directamente al exterior
- Se establece una separación clara entre la capa de acceso y la lógica de aplicación
#### 7. Levantar app con Systemd

Para empezar vamos a crear un archivo llamado `myapp` con la extension `service` dentro del directorio `/etc/systemd/system/`, este archivo va a ser nuestro launcher automatico de la aplicacion, para no tener que levantar manualmente, dentro de dicho archivo aplicamos la siguiente configuracion

![11](./Images/11.png)

Posteriormente agregamos la configuracion de `gunicorn.conf.py` dentro del mismo directorio

![12](./Images/12.png)

Por motivos de seguridad vamos a mover la aplicacion a `/var/www/myapp` y vamos a asignarle los permisos necesarios a `www-data`  

`sudo chown -R pachhh:www-data /var/www/myapp`
`sudo chmod -R 750 /var/www/myapp`

Vamos a ejecutar de nuevo el administrador del sistema para poder aplicar cambios

![13](./Images/13.png)

Consultamos el estado de la app una vez levantado

![14](./Images/14.png)

RECURSOS: (https://documentation.suse.com/smart/systems-management/html/systemd-setting-up-service/index.html)

#### 8. Estado Actual

Al finalizar esta etapa, el entorno presenta una arquitectura funcional y controlada, alineada con prácticas básicas de hardening en servidores Linux.

Se ha implementado acceso remoto seguro mediante SSH con autenticación por clave pública y restricciones de acceso. La aplicación se ejecuta con Gunicorn sobre la interfaz local, evitando su exposición directa, mientras que Nginx actúa como reverse proxy, centralizando el acceso y filtrando el tráfico.

El servicio es gestionado mediante systemd, garantizando su persistencia y control operativo.

En conjunto, estas configuraciones permiten reducir la superficie de ataque y establecer una base sólida para futuras mejoras.

#### 9. Próximos pasos

- Implementar firewall con UFW para controlar el tráfico entrante y saliente
- Integrar Fail2Ban para mitigar intentos de acceso no autorizados
- Configurar HTTPS con Let's Encrypt
- Mejorar logging y monitoreo del sistema

Estas mejoras permitirán continuar fortaleciendo el entorno y acercarlo a un escenario más cercano a producción.
